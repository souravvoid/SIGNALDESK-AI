# SignalDesk AI — Learning Guide

For a CS student heading into backend / distributed systems / AI
engineering. For every important module: **what it does · why it exists ·
how it works · which file · concepts to learn · failure cases to
understand.** Read top-to-bottom once; then read the code in the order of
§2 (request walkthrough).

## 1. The one-sentence architecture

One FastAPI process (template) gains a SignalDesk feature package; a
report request flows evidence-retrieval → deterministic classification →
concurrent Bull/Bear agents → Risk → Judge → **code-side validators** →
SQLite snapshot → React verdict UI. The LLM proposes; code disposes.

## 2. How a request travels (follow this in code)

1. `POST /api/v1/signaldesk/reports {symbol}` hits
   `backend/app/api/routes/signaldesk.py:create_report` — thin handler:
   404 unknown symbol, else delegate.
2. `pipeline.create_report` builds the evidence bundle
   (`evidence.build_evidence_bundle` → `market_data.fetch_market_data`,
   yfinance in a thread with timeout → `statistics.compute_statistics`).
3. Evidence rows persist immediately — even a failed analysis keeps its
   audit trail (`Report.status="failed"`).
4. Research classification (`agents` live or mock) is then *enforced* by
   `pipeline.classify`: injected/unverified items are force-rejected
   regardless of what any model says.
5. Insufficient core evidence ⇒ `insufficient_evidence`, no verdict.
6. Otherwise Bull ∥ Bear run concurrently, then Risk, then Judge
   (`agents.run_all`). Output validators in `validators.py` check every
   citation resolves, `p_up_30d ∈ [0,1]`, weights sum to 1.
7. Verdict stored with code-derived `direction`, served by
   `serialize_report`. Shocks (`apply_shock`) re-run stages 4–6 on the
   extended bundle, then the anti-flip guard decides if the new direction
   may replace the baseline.

Concepts: request-scoped persistence, stage pipelines, fail-closed
validation, provenance labelling. Failure cases: provider timeout
(→ mock or 502), malformed model output (retry once → `failed`),
partial market data (named gaps, not crashes).

## 3. Module guide

### `backend/app/core/config.py` (modified)

- **What/why:** single settings object; DATABASE_URL generalised from
  Postgres-only to any URL (SQLite local default), plus server-side
  `OPENROUTER_API_KEY` / `SIGNALDESK_MODEL` / `SIGNALDESK_MOCK`.
- **Concepts:** pydantic-settings source precedence (env > .env file),
  secret validators. **Failure case:** template `.env` still says
  `changethis` secrets — warns in development, must be changed before any
  deployment; our secret check now only inspects postgres URLs.

### `backend/app/models.py` + `backend/app/signaldesk/dbinit.py`

- **What/why:** Report/EvidenceItem/Portfolio/Position/PaperOrder tables;
  `dbinit` creates SignalDesk tables on local SQLite because the
  template's legacy Alembic chain contains Postgres-only ALTERs.
- **Concepts:** SQLModel table registration side effects, JSON columns,
  dialect portability, why migrations are environment contracts.
  **Failure case:** running template migrations on SQLite fails at the
  legacy `ALTER COLUMN … TYPE` step (verified) — know your migration
  history before promising a DB swap.

### `backend/app/signaldesk/market_data.py`

- **What/why:** yfinance adapter. Sync blocking library ⇒
  `asyncio.to_thread` + `asyncio.wait_for(30s)` + 15-min in-process cache.
- **Concepts:** event-loop blocking, threadpools, timeouts as policy,
  caching with TTL, graceful degradation to named gaps.
  **Failure cases:** rate limits, symbol delisting, schema drift — all
  become `gaps[]`, never tracebacks into the pipeline.

### `backend/app/signaldesk/statistics.py`

- **What/why:** pure returns/volatility/max-drawdown from closes.
- **Concepts:** logarithm-free simple returns, annualisation (×√252),
  running-peak drawdown, unit testing pure functions with hand-computed
  series. **Failure case:** short series ⇒ windows omitted, volatility
  `None` — absence is data, shown as such.

### `backend/app/signaldesk/evidence.py`

- **What/why:** assembles the bundle: assigns stable IDs (E1…), trust
  levels (official/market/news/shock-*), filing *links* (not scraped PDFs).
- **Concepts:** provenance metadata design, trust taxonomies, why IDs must
  be assigned by code (so model citations are checkable strings).
  **Failure case:** a "news" item with no timestamp — kept, but its
  observed_at is null and visible.

### `backend/app/signaldesk/schemas.py` + `validators.py`

- **What/why:** the five agent contracts and their code-side judges.
  Direction is derived in code (`direction_of`), never a model field.
- **Concepts:** structured-output contracts, validator vs generator
  separation, bounded retries, deterministic normalisation with a flag.
  **Failure cases:** citation to a rejected/injected ID (invalid),
  weights summing to 0.8 (retry; ≤0.01 residual normalised + flagged).

### `backend/app/signaldesk/agents.py`

- **What/why:** five PydanticAI agents (live OpenRouter) + deterministic
  mock twins with identical schemas. Shared
  `ConcurrencyLimiter(max_running=2)` guarantees the two-call ceiling the
  docs implement natively.
- **Concepts:** agent = model + instructions + output schema + validators;
  `asyncio.gather` concurrency ceilings; test doubles as first-class
  citizens (the whole test suite runs on mocks).
  **Failure cases:** provider hangs (timeouts upstream), invalid JSON
  (framework retry budget → pipeline `failed`), key missing (mock mode,
  visibly badged — honesty as a feature).

### `backend/app/signaldesk/pipeline.py`

- **What/why:** orchestration + the anti-flip guard (fake/poison shocks
  cannot flip direction without corroborating higher-trust evidence).
- **Concepts:** defence-in-depth (prompt says it, validator checks it,
  guard enforces it — three independent layers), baseline snapshots for
  diffing, immutable-ish report records.
  **Failure case:** a *genuine* shock that arrives only as low-trust text
  cannot flip either — by design; corroboration is the price of belief.

### `backend/app/signaldesk/portfolio.py`

- **What/why:** pure Decimal rules: ≤5 positions, ≤25%/stock, cash,
  named-rule rejections in a fixed check order.
- **Concepts:** money as Decimal (never float), boundary testing
  (25.00% passes, 25.01% fails), audit-logged rejections.
  **Failure case:** pricing from stale closes — timestamp shown; weights
  use last retrieved close, documented limitation.

### `backend/app/api/routes/signaldesk.py`

- **What/why:** thin HTTP layer per `docs/API_CONTRACTS.md`: 404/409/422/
  502 semantics, portfolio persistence, evidence serialisation.
- **Concepts:** dependency injection (session), domain rejection as 200
  with explicit status vs transport errors, CORS origins (`localhost`
  only — the `127.0.0.1` smoke failure was a CORS lesson).

### Frontend (`frontend/src/routes/signaldesk.tsx`, `components/signaldesk/*`, `lib/signaldesk/*`)

- **What/why:** public route (no login wall), Clay tokens as CSS variables
  + `.sd-*` classes, typed fetch wrapper mirroring the API contract,
  Recharts price chart, citation chips that scroll-highlight evidence.
- **Concepts:** file-based routing + generated route trees (run Vite once
  before `tsc` on a fresh route), design-token theming semantic maps
  (brand colour ≠ P&L colour), optimistic-free simple state machines
  (idle → busy → report). **Failure case:** featured-strip prices fan out
  15 snapshot calls — fine with backend caching, wasteful without it.

### Template parts deliberately untouched

`app/api/routes/{login,users,items}.py`, auth/email/sentry stacks, and
their tests are preserved dormant. **Concept:** brownfield restraint —
replacing a working template to save lines trades demo risk for tidiness;
the cleanup is a separate, test-gated change.

## 4. How agents communicate

They don't chat. Each stage consumes a *structured bundle* and emits a
*schema-shaped document*; the pipeline is the only router. Bull and Bear
see the same accepted evidence (independence through role instructions and
separate calls, not secret information), Risk sees everything including
rejections, Judge sees accepted evidence plus both positions' claims
transitively through the bundle. Disagreement survives because schemas
have no field to average it away — `disagreement_notes` exists precisely
to keep it.

## 5. How to interpret the probabilities

`p_up_30d` is a judge-synthesis estimate anchored to cited evidence and
base-rate statistics — **not a calibrated probability**.
In mock mode it is literally a fixed formula over momentum/volatility.
Scenario weights are a normalised decomposition of belief, validated to
sum to 100%. The honest claims are structural (sums, citations,
direction rules), never predictive accuracy — no backtest was run and
none is implied.

## 6. Prompt injection, honestly

Defences, in order: (1) untrusted framing in every prompt, (2) schemas
that give injected text no field to write into except quoted claims,
(3) citation validators rejecting injected IDs, (4) Research classification
force-rejecting injected/unverified trust classes, (5) the deterministic
anti-flip guard. Residual: semantic manipulation of reasoning prose that
cites real evidence misleadingly — visible to a judge clicking through
citations, which is the designed mitigation.

## 7. Where to go deeper (next improvements)

Streaming agent stages (SSE) with per-stage provenance; generated API
client instead of the hand wrapper; filing-PDF extraction behind
the existing link items; calibration harness (historical reports vs
realised 30-day outcomes) before any accuracy language; Postgres
deployment with the dormant template retired; virtualised evidence list
for very large bundles. Each is a new Spec Kit feature, not a patch —
that's the workflow working as intended.
