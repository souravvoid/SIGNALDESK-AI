# Implementation Plan: SignalDesk AI MVP

**Branch**: `001-signaldesk-mvp` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-signaldesk-mvp/spec.md`;
PRD at `/docs/PRD.md`; Constitution v1.0.0 at
`/.specify/memory/constitution.md`.

**Note**: This plan is for user approval at the architecture gate. No
application code is written until approval. Companion decisions:
[research.md](research.md), [data-model.md](data-model.md), contracts in
`/docs/API_CONTRACTS.md`, validation steps in [quickstart.md](quickstart.md),
plus `/docs/ARCHITECTURE.md`, `/docs/THREAT_MODEL.md`, `/docs/TEST_PLAN.md`.

## Summary

Add a SignalDesk feature to the existing full-stack template: select a
NIFTY 50 stock → retrieve a balanced evidence bundle (public market/
financial/news data + deterministic statistics, filing links) → run
Bull/Bear agents concurrently (hard cap 2), then Risk and Judge agents,
each with schema-validated structured output and code-side citation/
probability validators → verdict with 30-trading-day scenarios → optional
preset Market Shocks with a deterministic anti-flip guard for fake/poisoned
payloads → gated paper portfolio (₹10,00,000, ≤5 positions, ≤25%/stock).
Frontend: one public `/signaldesk` route in the Clay token design with the
report, debate cards, evidence panel, shock buttons, and portfolio panel.
Local-first on SQLite; labelled mock mode when no model key is present.

## Technical Context

**Language/Version**: Python 3.14 (template constraint `>=3.14,<4.0`;
uv-managed 3.14 on this machine — dependency compatibility with 3.14 MUST
be smoke-verified as the first build task, see research D8); TypeScript
(frontend, existing toolchain).

**Primary Dependencies**: Existing FastAPI/SQLModel/Pydantic template;
ADD `pydantic-ai-slim[openai]` (provides `OpenRouterModel`; verify exact
extra/API against the installed version at build start — docs show both an
`openai` and an `openrouter` extra) and `yfinance`; frontend ADD `recharts`
only. Nothing removed in the MVP (see Complexity Tracking).

**Storage**: SQLite locally via a generalised `DATABASE_URL`
(`sqlite:///./signaldesk.db` default for local demo; Postgres remains
possible later). New SignalDesk tables via one Alembic migration with
dialect-portable types. In-process short-lived evidence cache (bounded,
15 min) in front of the market-data source.

**Testing**: Existing pytest + TestClient backend suites; NEW self-contained
SignalDesk tests with temp-SQLite fixtures (overriding the template's
session `db` fixture locally — see TEST_PLAN); agent tests with a
deterministic test-double model (no network, no key); Playwright smoke for
the `/signaldesk` route. Frontend unit tests are not in the template and
are NOT added in the MVP (backend contracts + smoke cover the demo path).

**Target Platform**: Fedora Linux, developer machine (8 GB RAM), browsers
on localhost. Public deployment is a post-gate stretch only.

**Project Type**: Web application (existing template layout).

**Performance Goals**: SC-001 — featured-stock report demo-ready in < 2 min
end-to-end including model calls; backend non-model endpoints fast on
localhost; report pipeline stages observable (evidence → debate → verdict).

**Constraints**: ≤ ~1.5 GB combined app-service memory; 1 uvicorn worker;
≤2 concurrent model calls via a shared limiter; no local LLMs; no Docker
in the MVP run path; secrets server-side only; yfinance is synchronous —
all calls run via `asyncio.to_thread` with timeouts and never on the
event loop.

**Scale/Scope**: Single local user; 50-symbol universe (featured shortlist
≈15); one report pipeline at a time in the demo (concurrency cap still
enforced); preset fixtures only for shocks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Pre-design | Post-design | Evidence in this plan |
|---|---|---|---|
| I. Evidence Before Confidence | PASS (design obligation accepted) | PASS | Evidence IDs assigned at retrieval; code-side citation validator rejects uncited claims; insufficient-evidence path (FR-014) |
| II. Deterministic Risk, Honest Probability | PASS | PASS | Stats + portfolio limits are pure functions/tests; Judge output validated for bounds and 100% weight sum; no price targets (FR-007) |
| III. Untrusted Content Is Data | PASS | PASS | Shock/news payloads enter only as lowest-trust evidence; deterministic no-sole-source-flip guard; injection flag surfaced (FR-009) |
| IV. Structured Contracts, Separated Agents | PASS | PASS | Five agents, five schemas (`docs/API_CONTRACTS.md` §3); bounded retries then labelled failure |
| V. Resource-Honest Simplicity | PASS with justified deviations below | PASS with justified deviations | SQLite, 1 worker, limiter=2, hosted-only inference; dormant template deps retained (Complexity Tracking) |

No MUST violation. Deviations are recorded, time-boxed, and scheduled for
post-MVP cleanup — they do not weaken Principles I–IV.

## Project Structure

### Documentation (this feature)

```text
specs/001-signaldesk-mvp/
├── plan.md              # This file
├── research.md          # Phase 0 decisions D1–D9
├── data-model.md        # Entities, fields, validation, transitions
├── quickstart.md        # Demo/validation run guide (post-build)
├── contracts/
│   └── README.md        # Index → docs/API_CONTRACTS.md (single source)
└── checklists/
    └── requirements.md  # Spec quality checklist (complete)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── main.py                    # unchanged wiring (CORS, router, frontend mount)
│   ├── api/
│   │   ├── main.py                # + include signaldesk router (1 line)
│   │   └── routes/signaldesk.py   # NEW: HTTP endpoints only, thin handlers
│   ├── core/
│   │   ├── config.py              # MODIFIED: DATABASE_URL generalised; + OPENROUTER_API_KEY, SIGNALDESK_MODEL, SIGNALDESK_MOCK
│   │   └── db.py                  # unchanged (engine from DATABASE_URL)
│   ├── models.py                  # + SignalDesk tables (dialect-portable)
│   └── signaldesk/                # NEW feature package (additive)
│       ├── __init__.py
│       ├── universe.py            # NIFTY 50 list + featured shortlist (static fixture data)
│       ├── market_data.py         # yfinance adapter (to_thread), filing-link builder, cache
│       ├── statistics.py          # deterministic returns/volatility/drawdown
│       ├── evidence.py            # evidence bundle assembly, trust levels, shock fixtures
│       ├── shocks.py              # 3 preset payloads (fixtures, labelled)
│       ├── schemas.py             # agent IO + API Pydantic schemas
│       ├── agents.py              # 5 PydanticAI agents, mock-mode agents, validators
│       ├── pipeline.py            # orchestration: gather(Bull,Bear) cap=2 → Risk → Judge; anti-flip guard
│       ├── portfolio.py           # deterministic limit enforcement + order application
│       └── constants.py           # caps (₹10,00,000 / 5 / 25%), horizons, timeouts
├── alembic/versions/              # + 1 migration for new tables
└── tests/
    ├── signaldesk/                # NEW: unit/integration/security tests + own conftest (temp SQLite)
    └── (template suites unchanged)

frontend/
├── src/
│   ├── routes/signaldesk.tsx      # NEW: public route (outside authenticated _layout)
│   ├── components/signaldesk/     # NEW: ReportView, DebateCards, EvidencePanel,
│   │                              #      VerdictCard, ShockPanel, PortfolioPanel, PriceChart
│   ├── lib/signaldesk/            # NEW: types.ts (mirrors contracts), api.ts (fetch wrapper)
│   └── index.css                  # + Clay token CSS variables/utilities (additive)
└── tests/signaldesk-smoke.spec.ts # NEW: Playwright demo smoke (mock mode)
```

**Structure Decision**: Additive feature package inside the existing
template (`backend/app/signaldesk/` + one router include + new tables).
Template auth/users/items/email code and tests are preserved untouched and
dormant for the MVP demo; SignalDesk gets its own public frontend route so
judges never hit a login wall. This keeps the working template intact
(Constitution: preserve existing code) while meeting the SQLite/
single-user/no-login demo requirements.

## Complexity Tracking

| Violation / deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Template deps retained unused in MVP (`psycopg`, `sentry-sdk`, `emails`, auth stack) | Removing them touches template wiring/tests and risks breaking the preserved codebase inside the 180-min budget | Deleting now saves install size but endangers the working template; removal is a post-MVP cleanup task, gated by full template tests |
| `DATABASE_URL` generalised beyond template's `PostgresDsn` | MVP requirement is local SQLite with no DB server (PRD §22/§24) | Keeping Postgres-only forces Docker/a DB server onto an 8 GB machine for a single-user demo |
| Synchronous yfinance behind `asyncio.to_thread` + in-process cache | yfinance has no async API; blocking calls would stall the event loop | Hand-rolled scraping/extra news API adds keys and fragility; a worker queue adds a process + memory |
| Synchronous report POST (no SSE streaming) in MVP | Fits budget and SC-001; stage text in UI is approximate | SSE adds disconnect/replay complexity; listed as post-MVP improvement |
