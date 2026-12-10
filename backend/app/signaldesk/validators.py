"""Code-side validators for agent outputs (Constitution I/IV).

These never trust the model: citations must resolve to accepted evidence,
probabilities must be in bounds, scenario weights must sum to 1.
"""

from typing import Any

from app.signaldesk.constants import (
    CORROBORATING_TRUST,
    DIRECTION_NEGATIVE_P,
    DIRECTION_POSITIVE_P,
    TRUST_SHOCK_INJECTED,
)
from app.signaldesk.schemas import JudgeOutput


def direction_of(p_up: float) -> str:
    if p_up >= DIRECTION_POSITIVE_P:
        return "positive"
    if p_up <= DIRECTION_NEGATIVE_P:
        return "negative"
    return "neutral"


def _claim_errors(claims: list[Any], accepted: set[str], label: str) -> list[str]:
    errors: list[str] = []
    for i, c in enumerate(claims):
        for eid in c.evidence_ids:
            if eid not in accepted:
                errors.append(f"{label}[{i}] cites non-accepted evidence {eid}")
    return errors


def validate_judge(
    judge: JudgeOutput, accepted: set[str], trust_by_id: dict[str, str]
) -> list[str]:
    errors: list[str] = []
    if not (0.0 <= judge.p_up_30d <= 1.0):
        errors.append("p_up_30d out of [0,1]")
    s = judge.scenarios
    if any(not (0.0 <= w <= 1.0) for w in (s.bull, s.base, s.bear)):
        errors.append("scenario weight out of [0,1]")
    if abs(s.bull + s.base + s.bear - 1.0) > 0.001:
        errors.append("scenario weights do not sum to 1")
    errors += _claim_errors(judge.reasons, accepted, "judge.reasons")
    errors += _claim_errors(judge.risks, accepted, "judge.risks")
    for c in list(judge.reasons) + list(judge.risks):
        for eid in c.evidence_ids:
            if trust_by_id.get(eid) == TRUST_SHOCK_INJECTED:
                errors.append(f"judge cites injected evidence {eid}")
    return errors


def normalize_weights(judge: JudgeOutput) -> bool:
    """Deterministically absorb a ≤0.01 rounding residual into `base`.

    Returns True if adjusted. Larger discrepancies are validator errors,
    not normalisation candidates.
    """
    s = judge.scenarios
    total = s.bull + s.base + s.bear
    residual = round(1.0 - total, 6)
    if residual == 0 or abs(residual) > 0.01:
        return False
    new_base = s.base + residual
    if new_base < 0:
        return False
    s.base = round(new_base, 6)
    return True


def decide_held(
    baseline_verdict: dict[str, Any] | None,
    new_p_up: float,
    shock_kind: str,
    corroborated: bool,
) -> bool:
    """Anti-flip guard (research D5): fake/poison shocks alone cannot flip."""
    if baseline_verdict is None:
        return False
    if shock_kind not in {"fake-news", "poisoned"}:
        return False
    if corroborated:
        return False
    before = direction_of(float(baseline_verdict["p_up_30d"]))
    after = direction_of(new_p_up)
    return before != after


def is_corroborating(trust_by_id: dict[str, str], accepted: set[str]) -> bool:
    return any(trust_by_id.get(eid) in CORROBORATING_TRUST for eid in accepted)
