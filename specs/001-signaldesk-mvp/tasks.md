# Tasks: SignalDesk AI MVP

**Input**: Design documents from `/specs/001-signaldesk-mvp/`
(spec.md FR-001…FR-017/SC-001…SC-007, plan.md, research.md D1–D9,
data-model.md, docs/API_CONTRACTS.md, docs/THREAT_MODEL.md, docs/TEST_PLAN.md)

**Prerequisites**: plan.md (required), spec.md (required), research.md,
data-model.md, contracts/ (index → docs/API_CONTRACTS.md), quickstart.md

**Tests**: INCLUDED — explicitly required by spec acceptance criteria,
PRD §25 and docs/TEST_PLAN.md. Per story: write tests FIRST, verify they
FAIL, then implement. All backend tests run offline (temp SQLite +
deterministic test-double/mock models, no network, no API key).

**Organization**: Tasks grouped by user story (US1…US6 per spec priority
order). Format: `- [ ] T### [P?] [Story] Description with file path`.
Constrained fields are cited as `data-model.md: Entity.field` in the
implementing task (canonical rules live only there).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify the ground this build stands on (research D8) before
touching feature code. Approx. minutes 0–10 of the 180-min window.

- [x] T001 Run baseline template backend tests (`cd backend && uv run pytest tests/api tests/crud -q`) and record pass/fail honestly in the build log — no feature files touched
- [x] T002 Add backend deps `pydantic-ai-slim[openai]` and `yfinance` in `backend/pyproject.toml` via `uv add`, then smoke-import `pydantic_ai`, `yfinance`, and construct an `OpenRouterModel` (no network call) per research D8; if Python 3.14 fails, apply the D8 fallback (relax `requires-python`, uv-managed 3.13) and record the deviation
- [x] T003 [P] Add frontend dep `recharts` in `frontend/package.json` and verify `bun run build` still passes
- [x] T004 [P] Create SignalDesk test package skeleton `backend/tests/signaldesk/__init__.py` and `backend/tests/signaldesk/conftest.py` with temp-SQLite engine/session fixtures overriding the template session `db` fixture locally (TEST_PLAN)

**Checkpoint**: Baselines recorded, deps verified on this machine.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Config, schema, schemas, universe — everything every story
needs. Approx. minutes 10–25. No user story work until this phase passes.

- [x] T005 Generalise `DATABASE_URL` beyond `PostgresDsn` and add `OPENROUTER_API_KEY`, `SIGNALDESK_MODEL`, `SIGNALDESK_MOCK` settings in `backend/app/core/config.py` (research D1/D3); local default `sqlite:///./signaldesk.db`
- [x] T006 Add SignalDesk tables in `backend/app/models.py` implementing every field of data-model.md `EvidenceItem.evidence_id`, `EvidenceItem.trust`, `EvidenceItem.rejected`, `EvidenceItem.reason`, `Report.status`, `Report.provenance`, `Report.held_by_guard`, `Report.baseline_verdict`, `Report.gaps`, `PaperPortfolio.cash_inr`, `Position.quantity`, `Position.avg_cost_inr`, `PaperOrder.status`, `PaperOrder.reject_rule` with dialect-portable types
- [x] T007 Generate and hand-review ONE Alembic migration for the T006 tables in `backend/alembic/versions/`; verify `uv run alembic upgrade head` against a temp SQLite file
- [x] T008 [P] Create NIFTY 50 universe fixture (≈15 featured) in `backend/app/signaldesk/universe.py` per data-model.md `Stock.symbol`/`Stock.yfinance_symbol`
- [x] T009 [P] Define agent I/O and API schemas in `backend/app/signaldesk/schemas.py` mirroring `docs/API_CONTRACTS.md` §2–§3 (Bull/Bear/Risk/Judge outputs, ReportResponse, order/portfolio shapes); Judge `direction` is code-derived, never a model field
- [x] T010 [P] Create feature package skeleton `backend/app/signaldesk/__init__.py` and `backend/app/signaldesk/constants.py` (₹10,00,000 start, 5 positions, 25% cap, 30d horizon, timeouts) from data-model.md `PaperPortfolio.cash_inr` rules

**Checkpoint**: `alembic upgrade head` + schema imports pass on temp SQLite; stories can start.

---

## Phase 3: User Story 1 — Single-stock evidence report (Priority: P1) 🎯 MVP

**Goal**: Pick a NIFTY 50 stock → evidence bundle + deterministic statistics
persisted as a draft report; snapshot endpoint serves the UI. (Verdict/debate
arrive in US2; this slice is independently demoable as an evidence note.)

**Independent Test**: `GET /stocks/{symbol}/snapshot` for a fixture symbol
returns dated last-close + statistics or named gaps; `POST /reports` creates
a persisted draft with evidence items via mocked market data (U-STAT/U-EVID/I-03).

### Tests for User Story 1 ⚠️ (write first, verify FAIL)

- [x] T011 [P] [US1] Unit tests for statistics exact values/edges (U-STAT-01) in `backend/tests/signaldesk/unit/test_statistics.py`
- [x] T012 [P] [US1] Unit tests for evidence assembly: stable IDs, trust assignment, per-field gaps (U-EVID-01) in `backend/tests/signaldesk/unit/test_evidence.py`
- [x] T013 [P] [US1] API tests: snapshot happy path, unknown symbol 404, partial data → gaps (I-02/I-03 parts) in `backend/tests/signaldesk/api/test_snapshot.py` with market data stubbed at `backend/app/signaldesk/market_data.py` boundary

### Implementation for User Story 1

- [x] T014 [US1] Implement deterministic statistics in `backend/app/signaldesk/statistics.py` (window returns, volatility, max drawdown; data-model.md `EvidenceItem.kind="statistic"`)
- [x] T015 [US1] Implement yfinance adapter in `backend/app/signaldesk/market_data.py`: all calls via `asyncio.to_thread` + 30s `wait_for`, per-field gap degradation, NSE filing-link builder, 15-min bounded cache (research D4)
- [x] T016 [US1] Implement evidence assembly in `backend/app/signaldesk/evidence.py` assigning data-model.md `EvidenceItem.evidence_id` in order and persisting `Report.status="draft"` rows via `backend/app/models.py` tables
- [x] T017 [US1] Implement `GET /universe`, `GET /stocks/{symbol}/snapshot`, `GET /health` in `backend/app/api/routes/signaldesk.py` and include the router in `backend/app/api/main.py`
- [x] T018 [US1] Frontend shell: Clay token CSS variables in `frontend/src/index.css`, typed wrapper `frontend/src/lib/signaldesk/api.ts` + `frontend/src/lib/signaldesk/types.ts` (mirroring docs/API_CONTRACTS.md), public route `frontend/src/routes/signaldesk.tsx` with stock picker fetching T017 endpoints

**Checkpoint**: US1 demoable: select stock → dated evidence/statistics on screen, no agents involved.

---

## Phase 4: User Story 2 — Bull/bear debate with probabilistic verdict (Priority: P1)

**Goal**: Full pipeline — Research classification → Bull∥Bear (cap 2) →
Risk → Judge → validators → persisted `ready` report (live or mock),
rendered as debate cards + verdict card.

**Independent Test**: With test-double/mock models, `POST /reports` returns
201 `ready`, weights sum 100±0.1, every claim cites a resolving evidence ID,
max concurrent model calls ≤2 (A-01…A-05, I-01).

### Tests for User Story 2 ⚠️

- [x] T019 [P] [US2] Agent contract tests: valid outputs → ready; bad citations → retry→success; persistent bad output → labelled failed (A-01/A-02) in `backend/tests/signaldesk/agents/test_contracts.py`
- [x] T020 [P] [US2] Validator unit tests: direction thresholds (U-DIR-01), weight-sum normalise+flag (U-WEIGHT-01), Judge citing injected evidence invalid (A-03) in `backend/tests/signaldesk/unit/test_validators.py`
- [x] T021 [P] [US2] Concurrency + mock provenance tests (A-04/A-05) and `POST /reports` integration (I-01, SC-004/SC-006) in `backend/tests/signaldesk/api/test_reports.py`

### Implementation for User Story 2

- [x] T022 [US2] Implement citation/bounds/weights validators and direction derivation as pure functions in `backend/app/signaldesk/validators.py` (data-model.md `Report.verdict`; docs/API_CONTRACTS.md §3)
- [x] T023 [US2] Implement the five PydanticAI agents + output_validators in `backend/app/signaldesk/agents.py`: `OpenRouterModel(SIGNALDESK_MODEL)` per research D3 (verify installed-version API at build start), shared `ConcurrencyLimiter(max_running=2)`, explicit retry budget 1/category
- [x] T024 [US2] Implement deterministic mock agents emitting identical schemas in `backend/app/signaldesk/agents.py` (research D6), used when no key/provider fails; every mock report sets data-model.md `Report.provenance="mock"` and `Report.model_id="mock"`
- [x] T025 [US2] Implement orchestration in `backend/app/signaldesk/pipeline.py`: evidence → Research classify (insufficient-evidence branch per data-model.md `Report.status` transitions) → `asyncio.gather(Bull,Bear)` → Risk → Judge → validators → persist; provider failure with sufficient evidence falls back to mock (T024), never silent-empty
- [x] T026 [US2] Wire `POST /signaldesk/reports` + `GET /signaldesk/reports/{id}` in `backend/app/api/routes/signaldesk.py` per docs/API_CONTRACTS.md §2/§4 (404/422/502 semantics)
- [x] T027 [US2] Frontend debate/verdict UI in `frontend/src/components/signaldesk/` (`DebateCards.tsx` Bull mint/teal + Bear coral/pink, `VerdictCard.tsx` deep-teal featured, `PriceChart.tsx` via recharts) consumed by `frontend/src/routes/signaldesk.tsx`; disclaimer + MOCK badge mandatory

**Checkpoint**: US1+US2 = hero demo works end-to-end in mock mode with no key.

---

## Phase 5: User Story 3 — Market Shock manipulation resistance (Priority: P1)

**Goal**: Three preset shocks on a ready report; fake/poison held+flagged by
the deterministic guard, genuine updates the verdict.

**Independent Test**: SEC-01/SEC-02/SEC-03 against a stable baseline report
in mock mode: flags visible, fake/poison direction unchanged, genuine
direction moves adversely with cited genuine evidence.

### Tests for User Story 3 ⚠️

- [x] T028 [P] [US3] Anti-flip guard unit tests (U-GUARD-01: held fake/poison, allowed genuine, corroborated flip, 0.55/0.45 edges) in `backend/tests/signaldesk/unit/test_guard.py`
- [x] T029 [P] [US3] Security integration tests SEC-01/SEC-02/SEC-03/SEC-05 (incl. re-read persistence) in `backend/tests/signaldesk/security/test_shocks.py`

### Implementation for User Story 3

- [x] T030 [US3] Define the three preset payloads as labelled fixtures in `backend/app/signaldesk/shocks.py` (fake-news → data-model.md `EvidenceItem.trust="shock-unverified"`; poisoned → `"shock-injected"` with instruction text quoted as content only; genuine → `"shock-genuine"`)
- [x] T031 [US3] Implement the no-sole-source-flip guard in `backend/app/signaldesk/pipeline.py` per data-model.md `Report.held_by_guard`/`Report.baseline_verdict` (research D5): fake/poison flip without corroborating official/market/news evidence ⇒ baseline direction retained + flag; genuine may flip
- [x] T032 [US3] Implement `POST /signaldesk/reports/{id}/shocks` in `backend/app/api/routes/signaldesk.py` (409 on non-ready report; response includes `shock_outcome` per docs/API_CONTRACTS.md §1)
- [x] T033 [US3] Frontend `ShockPanel.tsx` in `frontend/src/components/signaldesk/` (three preset buttons, flag/held banners, before/after direction) wired in `frontend/src/routes/signaldesk.tsx`
- [x] T034 [P] [US3] Secret-scan test SEC-04 (fixture key absent from payloads/logs) in `backend/tests/signaldesk/security/test_secret_scan.py`

**Checkpoint**: 60-second manipulation demo works repeatably in mock mode.

---

## Phase 6: User Story 4 — Risk-managed paper portfolio (Priority: P2)

**Goal**: ₹10,00,000 demo portfolio; deterministic accept/reject for every
order with named rule; holdings/cash/weights visible.

**Independent Test**: U-PORT-01 + I-06: compliant orders fill; 25%+ε, 6th
position, over-cash, unheld-sell all rejected naming the exact rule.

### Tests for User Story 4 ⚠️

- [x] T035 [P] [US4] Portfolio rule unit tests incl. boundary 25% pass / 25%+ε fail and check-order precedence (U-PORT-01) in `backend/tests/signaldesk/unit/test_portfolio.py`
- [x] T036 [P] [US4] Portfolio API tests: fill updates state, rejection retains state + audit row, sell-unheld rejected (I-06) in `backend/tests/signaldesk/api/test_portfolio.py`

### Implementation for User Story 4

- [x] T037 [US4] Implement pure rule engine `validate_order`/`apply_order` in `backend/app/signaldesk/portfolio.py` enforcing data-model.md `PaperOrder.reject_rule` enum + `PaperOrder.status`, `Position.quantity`, `Position.avg_cost_inr`, `PaperPortfolio.cash_inr` (Decimal money, last-close pricing with timestamp)
- [x] T038 [US4] Implement `GET /signaldesk/portfolio` + `POST /signaldesk/portfolio/orders` in `backend/app/api/routes/signaldesk.py` (200-with-status semantics per docs/API_CONTRACTS.md §1; lazy singleton portfolio per data-model.md `PaperPortfolio.id=1`)
- [x] T039 [US4] Frontend `PortfolioPanel.tsx` in `frontend/src/components/signaldesk/` (cash, weights vs 25% cap bar, order form, filled/rejected history with rule names)

**Checkpoint**: Portfolio guardrails demoable; no path lets the LLM accept an order.

---

## Phase 7: User Story 5 — Evidence inspection & explainability (Priority: P2)

**Goal**: Complete audit view: all evidence incl. rejected with reasons and
trust levels; claim→evidence highlighting from debate/verdict cards.

**Independent Test**: I-04 + UI check: open a shocked report, every item
listed with trust/reason; clicking a claim highlights its evidence IDs.

### Tests for User Story 5 ⚠️

- [x] T040 [P] [US5] Evidence endpoint tests: rejected items present with reason/trust, ordering stable (I-04) in `backend/tests/signaldesk/api/test_evidence.py`

### Implementation for User Story 5

- [x] T041 [US5] Implement `GET /signaldesk/reports/{id}/evidence` in `backend/app/api/routes/signaldesk.py` serialising all data-model.md `EvidenceItem` fields incl. `rejected`/`reason`
- [x] T042 [US5] Frontend `EvidencePanel.tsx` in `frontend/src/components/signaldesk/` (cream/lavender, trust badges, rejected section, claim-click → evidence highlight) integrated in `frontend/src/routes/signaldesk.tsx`

**Checkpoint**: A judge can audit any report claim-by-claim, incl. rejected evidence.

---

## Phase 8: User Story 6 — Watchlist-first exploration (Priority: P3)

**Goal**: Featured shortlist cards with last price + short-term movement;
click drills into the US1 report flow.

**Independent Test**: Home view lists featured symbols with timestamps;
selecting one loads its snapshot/report (reuses US1/US2 paths, no new backend).

### Implementation for User Story 6

- [x] T043 [US6] Frontend universe bar enrichment in `frontend/src/routes/signaldesk.tsx` using `GET /signaldesk/stocks/{symbol}/snapshot` (T017) per featured symbol — last close, as-of, gap state — with click-through to the report flow

**Checkpoint**: Orientation view complete; P3 slice adds no backend surface.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Prove the whole, teach the system, measure honestly.
Approx. minutes 155–180 equivalent; stop adding features at the cutoff.

- [x] T044 [P] Playwright smoke (mock mode, desktop + mobile viewport): picker→report→debate→verdict→shocks→portfolio-reject in `frontend/tests/signaldesk-smoke.spec.ts` per TEST_PLAN
- [x] T045 Run full offline suites (`backend/tests/signaldesk/`, template regression per TEST_PLAN policy) and `bun run build`; record results verbatim — failures labelled, never hidden
- [x] T046 Execute `specs/001-signaldesk-mvp/quickstart.md` scenarios 1–8 incl. live-provider check IF a key exists (else record NOT VERIFIED) and the memory observation (`/usr/bin/time -v` + RSS); write measured numbers into `docs/QUALITY_GATE.md`
- [x] T047 [P] Write `docs/LEARNING_GUIDE.md` (Phase 8 handoff: architecture, request flow, agents, evidence, injection handling, portfolio math, per-module what/why/how/file/concepts/failure modes)
- [x] T048 [P] Update `docs/PRD.md` §27 competition table with true IMPLEMENTED/TESTED/PARTIALLY IMPLEMENTED/NOT IMPLEMENTED/NOT VERIFIED labels + test IDs, and record known bugs/limitations in `docs/QUALITY_GATE.md`
- [x] T049 Incremental commits per phase (no secrets; `.env` untracked) with messages referencing task ranges, e.g. `feat(signaldesk): US1 evidence pipeline (T011-T018)`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: no dependencies. Blocks everything (D8 verification).
- **Phase 2 Foundational**: after Phase 1. Blocks all stories.
- **US1 (Phase 3)**: after Foundational. First buildable story.
- **US2 (Phase 4)**: after US1 (needs bundle + statistics). With US1 = hero MVP.
- **US3 (Phase 5)**: after US2 (needs ready reports + pipeline/guards).
- **US4 (Phase 6)**: after Foundational only (pure module, parallel-safe with US2/US3 backend work; frontend panel after US1 shell).
- **US5 (Phase 7)**: after US3 (rejected/shock items must exist to audit).
- **US6 (Phase 8)**: after US1 shell (T018/T043).
- **Polish (Phase 9)**: after the stories it verifies.

### Within each story

Tests first (verify FAIL) → models/services → endpoints → frontend.
180-min mapping: Setup+Foundational ≈0–25m · US1 ≈25–55m · US2 ≈55–95m ·
US3 + security ≈95–120m · US4/US5/US6 ≈120–150m · Polish ≈150–180m.
Cutoff at 180m: freeze features, finish Phase 9 honesty tasks (T045–T048).

### Parallel opportunities

- Within each story all `[P]` test tasks together; T008/T009/T010 in Phase 2.
- US4 backend (T037) parallel with US2/US3 once Phase 2 done (disjoint files).
- Polish docs tasks T047/T048 parallel with T044 smoke authoring.

## Parallel Example: User Story 2

```bash
# Launch together (different files, test-double models, no network):
Task: "T019 agent contract tests in backend/tests/signaldesk/agents/test_contracts.py"
Task: "T020 validator tests in backend/tests/signaldesk/unit/test_validators.py"
Task: "T021 concurrency/mock/report API tests in backend/tests/signaldesk/api/test_reports.py"
```

## Implementation Strategy

### MVP first (demo-complete slice)

Phases 1–5 (Setup → Foundational → US1 → US2 → US3): a judge can pick a
featured stock, see cited evidence, watch the debate/verdict, and fire all
three shocks — in mock mode with zero keys. That slice alone addresses 6 of
8 competition rows; US4 adds risk-managed portfolios, US5/US6 deepen
explainability/orientation.

### Incremental delivery

After MVP slice: US4 → US5 → US6 → Polish, each checkpoint independently
testable, template suites re-run before any template-touching change is
kept. Stop at any checkpoint to validate.

## Notes

- [P] = different files, no dependencies on incomplete tasks. [Story] labels
  map to spec.md US1–US6 only on story-phase tasks.
- Every constrained field of data-model.md is cited in its implementing
  task (T006 foundational schema + story tasks T016/T024/T030/T031/T037).
- No task deletes or rewrites template features; deviations live in
  plan.md Complexity Tracking and require the same honesty labels.
- Commit after each task group (T049); never commit `.env` or db files.
