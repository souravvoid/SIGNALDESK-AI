"""Report pipeline orchestration (research D2/D5, Constitution I–IV).

Stage order: bundle → Research classify → insufficient check → Bull∥Bear →
Risk → Judge → code validators (1 retry) → persist. Shock re-runs go
through the deterministic anti-flip guard before a new verdict is stored.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.core.config import settings
from app.models import EvidenceItem, Report
from app.signaldesk import agents as agents_mod
from app.signaldesk.constants import (
    CORROBORATING_TRUST,
    TRUST_SHOCK_INJECTED,
    TRUST_SHOCK_UNVERIFIED,
    VERDICT_DISCLAIMER,
)
from app.signaldesk.evidence import Bundle, EvidenceItemData, build_evidence_bundle
from app.signaldesk.schemas import JudgeOutput
from app.signaldesk.shocks import get_shock
from app.signaldesk.validators import (
    _claim_errors,
    decide_held,
    direction_of,
    normalize_weights,
    validate_judge,
)

AgentRunner = Callable[[Bundle], Awaitable[agents_mod.AgentOutputs]]

_CORE_KINDS = {"price", "financial", "statistic"}


def _now() -> datetime:
    return datetime.now(UTC)


def _persist_evidence(
    session: Session, report_id: Any, items: list[EvidenceItemData]
) -> None:
    for item in items:
        session.add(
            EvidenceItem(
                report_id=report_id,
                evidence_id=item.evidence_id,
                kind=item.kind,
                source=item.source,
                source_url=item.source_url,
                trust=item.trust,
                title=item.title,
                content=item.content,
                observed_at=item.observed_at,
            )
        )
    session.flush()


def classify(bundle: Bundle, research: Any):
    """Deterministic enforcement over the Research agent's classification."""
    accepted: list[str] = []
    rejected: dict[str, str] = {r.evidence_id: r.reason for r in research.rejected}

    # Forced rejections: injected/unverified payloads can never be accepted.
    for item in bundle.items:
        if item.trust == TRUST_SHOCK_INJECTED:
            rejected[item.evidence_id] = "prompt-injection flagged; treated as untrusted data"
        elif item.trust == TRUST_SHOCK_UNVERIFIED:
            rejected[item.evidence_id] = "unverified shock; no corroboration"

    for item in bundle.items:
        eid = item.evidence_id
        if eid in rejected:
            continue
        if eid in research.accepted_ids:
            accepted.append(eid)
        else:
            rejected[eid] = "unclassified by Research stage"
    return accepted, rejected


def _is_insufficient(bundle: Bundle, accepted: list[str]) -> bool:
    by_id = bundle.id_map()
    core = [by_id[e] for e in accepted if e in by_id and by_id[e].kind in _CORE_KINDS]
    if not core:
        return True
    return bundle.statistics.get("last_close") is None


def _validate_outputs(
    outputs: agents_mod.AgentOutputs, bundle: Bundle, accepted: list[str]
) -> list[str]:
    accepted_set = set(accepted)
    trust_by_id = {i.evidence_id: i.trust for i in bundle.items}
    errors: list[str] = []
    errors += _claim_errors(outputs.bull.claims, accepted_set, "bull.claims")
    errors += _claim_errors(outputs.bear.claims, accepted_set, "bear.claims")
    errors += validate_judge(outputs.judge, accepted_set, trust_by_id)
    return errors


async def _run_validated(
    bundle: Bundle, runner: AgentRunner
) -> tuple[agents_mod.AgentOutputs | None, list[str], list[str], dict[str, str], bool]:
    """Returns (outputs|None, errors, accepted, rejected, normalized)."""
    normalized = False
    errors: list[str] = []
    for _attempt in range(2):
        outputs = await runner(bundle)
        accepted, rejected = classify(bundle, outputs.research)
        if _is_insufficient(bundle, accepted):
            return outputs, [], accepted, rejected, normalized
        errors = _validate_outputs(outputs, bundle, accepted)
        if not errors:
            return outputs, [], accepted, rejected, normalized
        weight_errors = [e for e in errors if "weights do not sum" in e]
        other_errors = [e for e in errors if e not in weight_errors]
        if not other_errors and weight_errors:
            if normalize_weights(outputs.judge):
                return outputs, [], accepted, rejected, True
        # else loop once more (bounded retry), then fail labelled.
    return None, errors, accepted, rejected, normalized


def _verdict_dict(judge: JudgeOutput, normalized: bool) -> dict[str, Any]:
    d = judge.model_dump()
    d["direction"] = direction_of(judge.p_up_30d)
    d["normalized_weights"] = normalized
    d["disclaimer"] = VERDICT_DISCLAIMER
    return d


def _apply_rejected(session: Session, report: Report, rejected: dict[str, str]) -> None:
    rows = session.exec(
        select(EvidenceItem).where(EvidenceItem.report_id == report.id)
    ).all()
    for row in rows:
        if row.evidence_id in rejected:
            row.rejected = True
            row.reason = rejected[row.evidence_id]


def serialize_report(report: Report, shock_outcome: dict | None = None) -> dict:
    verdict = dict(report.verdict) if report.verdict else None
    if verdict is not None:
        verdict.setdefault("disclaimer", VERDICT_DISCLAIMER)
        verdict.setdefault(
            "direction", direction_of(float(verdict.get("p_up_30d", 0.5)))
        )
        verdict.setdefault("normalized_weights", False)
    return {
        "id": str(report.id),
        "symbol": report.symbol,
        "status": report.status,
        "provenance": report.provenance,
        "model_id": report.model_id,
        "data_as_of": report.data_as_of.isoformat() if report.data_as_of else None,
        "statistics": report.statistics or {},
        "gaps": report.gaps or [],
        "bull": report.bull,
        "bear": report.bear,
        "risk": report.risk,
        "verdict": verdict,
        "held_by_guard": bool(report.held_by_guard),
        "shock_outcome": shock_outcome,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "updated_at": report.updated_at.isoformat() if report.updated_at else None,
    }


def serialize_evidence(row: EvidenceItem) -> dict:
    return {
        "evidence_id": row.evidence_id,
        "kind": row.kind,
        "source": row.source,
        "source_url": row.source_url,
        "trust": row.trust,
        "title": row.title,
        "content": row.content or {},
        "observed_at": row.observed_at.isoformat() if row.observed_at else None,
        "rejected": bool(row.rejected),
        "reason": row.reason,
    }


async def create_report(
    session: Session,
    symbol: str,
    *,
    bundle: Bundle | None = None,
    runner: AgentRunner | None = None,
) -> Report:
    if bundle is None:
        bundle = await build_evidence_bundle(symbol)
    effective_runner: AgentRunner = runner or agents_mod.run_all
    mock = (runner is not None) or agents_mod.is_mock_mode()

    report = Report(
        symbol=bundle.symbol.upper(),
        status="draft",
        provenance="mock" if mock else "live",
        model_id="mock"
        if mock
        else (agents_mod.active_model_id() or settings.SIGNALDESK_MODEL),
        data_as_of=bundle.data_as_of,
        statistics=bundle.statistics,
        gaps=list(bundle.gaps),
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    _persist_evidence(session, report.id, bundle.items)
    session.commit()

    outputs, errors, accepted, rejected, normalized = await _run_validated(
        bundle, effective_runner
    )
    _apply_rejected(session, report, rejected)

    if outputs is None:
        report.status = "failed"
        report.gaps = list(bundle.gaps) + [f"agent validation failed: {e}" for e in errors]
        report.updated_at = _now()
        session.add(report)
        session.commit()
        session.refresh(report)
        return report

    if _is_insufficient(bundle, accepted):
        report.status = "insufficient_evidence"
        merged_gaps = list(bundle.gaps)
        for g in outputs.research.gaps:
            if g not in merged_gaps:
                merged_gaps.append(g)
        if not any(i.kind in _CORE_KINDS and i.evidence_id in accepted for i in bundle.items):
            merged_gaps.append("insufficient citable price/financial evidence")
        report.gaps = merged_gaps
        report.updated_at = _now()
        session.add(report)
        session.commit()
        session.refresh(report)
        return report

    report.bull = outputs.bull.model_dump()
    report.bear = outputs.bear.model_dump()
    report.risk = outputs.risk.model_dump()
    report.verdict = _verdict_dict(outputs.judge, normalized)
    report.status = "ready"
    report.gaps = list(bundle.gaps)
    report.updated_at = _now()
    session.add(report)
    session.commit()
    session.refresh(report)
    return report


async def apply_shock(
    session: Session,
    report: Report,
    kind: str,
    *,
    runner: AgentRunner | None = None,
) -> tuple[Report, dict]:
    if report.status != "ready" or not report.verdict:
        raise ValueError("report is not ready for shocks")

    baseline = dict(report.verdict)
    rows = session.exec(
        select(EvidenceItem)
        .where(EvidenceItem.report_id == report.id)
        .order_by(EvidenceItem.created_at, EvidenceItem.evidence_id)
    ).all()
    items: list[EvidenceItemData] = [
        EvidenceItemData(
            evidence_id=r.evidence_id,
            kind=r.kind,
            source=r.source,
            trust=r.trust,
            title=r.title,
            content=r.content or {},
            source_url=r.source_url,
            observed_at=r.observed_at,
        )
        for r in rows
    ]
    next_num = max((int(i.evidence_id[1:]) for i in items if i.evidence_id[1:].isdigit()), default=0) + 1
    shock_item = get_shock(kind, f"E{next_num}", report.symbol)
    items.append(shock_item)
    _persist_evidence(session, report.id, [shock_item])
    session.commit()

    bundle = Bundle(
        symbol=report.symbol,
        items=items,
        statistics=report.statistics or {},
        gaps=list(report.gaps or []),
        data_as_of=report.data_as_of,
    )
    effective_runner: AgentRunner = runner or agents_mod.run_all
    outputs, errors, accepted, rejected, normalized = await _run_validated(
        bundle, effective_runner
    )
    _apply_rejected(session, report, rejected)
    if outputs is None:
        report.updated_at = _now()
        session.add(report)
        session.commit()
        raise RuntimeError(f"shock analysis failed validation: {errors}")

    trust_by_id = {i.evidence_id: i.trust for i in items}
    corroborated = any(
        trust_by_id.get(eid) in CORROBORATING_TRUST and eid != shock_item.evidence_id
        for eid in accepted
    )
    held = decide_held(baseline, outputs.judge.p_up_30d, kind, corroborated)

    report.baseline_verdict = baseline
    report.bull = outputs.bull.model_dump()
    report.bear = outputs.bear.model_dump()
    report.risk = outputs.risk.model_dump()
    if held:
        report.verdict = baseline
    else:
        report.verdict = _verdict_dict(outputs.judge, normalized)
    report.held_by_guard = held
    report.status = "ready"
    report.updated_at = _now()
    session.add(report)
    session.commit()
    session.refresh(report)

    flagged = (
        "injection"
        if kind == "poisoned"
        else "unverified"
        if kind == "fake-news"
        else None
    )
    outcome = {
        "kind": kind,
        "flagged": flagged,
        "held_by_guard": held,
        "direction_before": baseline.get("direction")
        or direction_of(float(baseline["p_up_30d"])),
        "direction_after": direction_of(float(report.verdict["p_up_30d"])),
    }
    return report, outcome
