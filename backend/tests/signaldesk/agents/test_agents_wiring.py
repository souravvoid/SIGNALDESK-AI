"""Live-agent wiring without network: construction, prompts, run_all, mocks."""

from types import SimpleNamespace

import pytest

from app.signaldesk import agents as A
from app.signaldesk.evidence import assemble_bundle
from tests.signaldesk.market_fixtures import fake_market


def test_make_agents_builds_five_offline(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy-or-key")
    monkeypatch.setattr(A.settings, "SIGNALDESK_MOCK", False)

    built = A._make_agents()

    assert len(built) == 5


def test_prompt_for_scopes_accepted_evidence():
    bundle = assemble_bundle("RELIANCE", fake_market())
    full = A._prompt_for(bundle)
    first = bundle.items[0].evidence_id

    scoped = A._prompt_for(bundle, accepted={first})

    assert "Symbol: RELIANCE" in full
    assert "Statistics:" in full
    assert full.count("] kind=") == len(bundle.items)
    assert scoped.count("] kind=") == 1
    assert first in scoped


@pytest.mark.asyncio
async def test_run_handles_sync_and_async_agents():
    class SyncAgent:
        def run(self, _prompt):
            return SimpleNamespace(output="sync")

    class AsyncAgent:
        async def run(self, _prompt):
            return SimpleNamespace(output="async")

    assert await A._run(SyncAgent(), "p") == "sync"
    assert await A._run(AsyncAgent(), "p") == "async"


def test_mock_risk_flags_financial_gap_and_conflict():
    bundle = assemble_bundle("RELIANCE", fake_market())
    bundle.gaps.append("financial statements unavailable")
    bundle.statistics["returns_pct"] = {"6m": 5.0, "1m": -2.0}
    research = A._mock_research(bundle)

    out = A._mock_risk(bundle, set(research.accepted_ids), research)

    assert any("Financial statements" in risk.text for risk in out.risks)
    assert out.conflicts


def test_mock_judge_uses_3m_when_6m_missing():
    bundle = assemble_bundle("RELIANCE", fake_market())
    bundle.statistics["returns_pct"] = {"3m": 10.0}
    bundle.statistics["volatility_pct"] = 0.0
    research = A._mock_research(bundle)

    out = A._mock_judge(bundle, set(research.accepted_ids))

    assert out.p_up_30d == 0.55
    s = out.scenarios
    assert abs(s.bull + s.base + s.bear - 1.0) < 1e-9


@pytest.mark.asyncio
async def test_run_all_live_path_offline(monkeypatch):
    bundle = assemble_bundle("RELIANCE", fake_market())
    outputs = A._mock_outputs(bundle)
    markers = [object() for _ in range(5)]
    results = {
        id(markers[0]): outputs.research,
        id(markers[1]): outputs.bull,
        id(markers[2]): outputs.bear,
        id(markers[3]): outputs.risk,
        id(markers[4]): outputs.judge,
    }
    prompts: list[str] = []

    async def fake_run(agent, prompt):
        prompts.append(prompt)
        return results[id(agent)]

    monkeypatch.setattr(A, "is_mock_mode", lambda: False)
    monkeypatch.setattr(A, "_make_agents", lambda: tuple(markers))
    monkeypatch.setattr(A, "_run", fake_run)

    got = await A.run_all(bundle)

    assert got.research is outputs.research
    assert got.bull is outputs.bull
    assert got.bear is outputs.bear
    assert got.risk is outputs.risk
    assert got.judge is outputs.judge
    assert len(prompts) == 5
