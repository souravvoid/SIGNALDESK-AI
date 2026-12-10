import pytest

from app.signaldesk import agents as agents_mod
from app.signaldesk.agents import AgentOutputs
from app.signaldesk.evidence import assemble_bundle
from app.signaldesk.pipeline import create_report
from app.signaldesk.schemas import (
    BearOutput,
    BullOutput,
    Claim,
    JudgeOutput,
    RiskOutput,
    ScenarioWeights,
)
from tests.signaldesk.market_fixtures import fake_market


def _outputs(bundle, bad_citation=False):
    accepted = agents_mod._mock_research(bundle)
    acc = set(accepted.accepted_ids)
    cite = sorted(acc)[:1]
    bad = ["E999"] if bad_citation else cite
    return AgentOutputs(
        research=accepted,
        bull=BullOutput(
            stance_summary="up", claims=[Claim(text="c", evidence_ids=bad)]
        ),
        bear=BearOutput(
            stance_summary="down", claims=[Claim(text="c", evidence_ids=cite)]
        ),
        risk=RiskOutput(),
        judge=JudgeOutput(
            p_up_30d=0.6,
            scenarios=ScenarioWeights(bull=0.3, base=0.4, bear=0.3),
            reasons=[Claim(text="r", evidence_ids=cite)],
            risks=[Claim(text="r", evidence_ids=cite)],
        ),
    )


@pytest.mark.asyncio
async def test_valid_fake_runner_ready(db):
    bundle = assemble_bundle("RELIANCE", fake_market())

    async def runner(b):
        return _outputs(b)

    report = await create_report(db, "RELIANCE", bundle=bundle, runner=runner)
    assert report.status == "ready"
    s = report.verdict["scenarios"]
    assert abs(s["bull"] + s["base"] + s["bear"] - 1.0) < 1e-9
    assert report.verdict["direction"] == "positive"


@pytest.mark.asyncio
async def test_bad_citation_retries_then_succeeds(db):
    bundle = assemble_bundle("RELIANCE", fake_market())
    calls = {"n": 0}

    async def runner(b):
        calls["n"] += 1
        return _outputs(b, bad_citation=calls["n"] == 1)

    report = await create_report(db, "RELIANCE", bundle=bundle, runner=runner)
    assert report.status == "ready"
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_persistent_bad_citation_fails_labelled(db):
    bundle = assemble_bundle("RELIANCE", fake_market())

    async def runner(b):
        return _outputs(b, bad_citation=True)

    report = await create_report(db, "RELIANCE", bundle=bundle, runner=runner)
    assert report.status == "failed"


@pytest.mark.asyncio
async def test_insufficient_evidence_no_verdict(db):
    bundle = assemble_bundle(
        "RELIANCE",
        {"closes": [], "financials": None, "news": [], "gaps": ["no price data"]},
    )

    async def runner(b):
        return _outputs(b) if b.items else agents_mod._mock_outputs(b)

    # filing_link item exists but no core evidence -> insufficient
    report = await create_report(db, "RELIANCE", bundle=bundle, runner=runner)
    assert report.status == "insufficient_evidence"
    assert report.verdict is None
    assert report.gaps


def test_concurrency_limiter_is_two():
    limiter = agents_mod._get_limiter()
    assert getattr(limiter, "max_running", None) == 2


@pytest.mark.asyncio
async def test_mock_judge_genuine_shock_moves_p_down(db):
    bundle = assemble_bundle("RELIANCE", fake_market())
    base = await create_report(db, "RELIANCE", bundle=bundle)
    assert base.status == "ready"
    p_before = base.verdict["p_up_30d"]

    shocked, outcome = await agents_mod.run_all(bundle), None  # placeholder guard
    assert shocked is not None
    from app.signaldesk.pipeline import apply_shock

    updated, outcome = await apply_shock(db, base, "genuine")
    assert outcome["kind"] == "genuine"
    assert updated.verdict["p_up_30d"] < p_before
