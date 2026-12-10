# Research: SignalDesk AI MVP (Phase 0)

Decisions resolving every Technical Context unknown. Sources: project
template code (read directly), Pydantic AI official docs via Context7
(`Agent` structured output + `output_validator`/`ModelRetry`,
`OpenRouterModel`, shared `ConcurrencyLimiter`), discovery decisions
(2026-12-10), Constitution v1.0.0. Library facts beyond those docs are
marked VERIFY-AT-BUILD and are first-task checks, not assumptions.

## D1 — Database: SQLite locally, template generalised

- **Decision**: Generalise `Settings.DATABASE_URL` from `PostgresDsn` to a
  URL string with a `sqlite:///./signaldesk.db` local default; prefix-based
  psycopg rewriting kept for postgres URLs; secret-default check only
  applies when a password exists. New tables in `app/models.py` using
  dialect-portable types (JSON via `sa.JSON` semantics in migration,
  aware datetimes stored UTC). One Alembic migration; local quickstart runs
  `alembic upgrade head`.
- **Rationale**: PRD §22/§24 (no DB server, 8 GB). SQLModel `create_engine`
  already takes any URL; models are otherwise dialect-agnostic.
- **Alternatives**: Keep Postgres + Docker (rejected: memory/setup cost,
  violates resource rule); separate SignalDesk-only SQLite engine beside
  the template engine (rejected: two engines/sessions to reason about in
  tests; generalising the one URL is smaller).

## D2 — Agents: Pydantic AI, five agents, structured output + validators

- **Decision**: One `Agent` per role (Research-classifier, Bull, Bear,
  Risk, Judge) with a dedicated Pydantic `output_type` each; register
  `@agent.output_validator`s for citation resolution, probability bounds,
  and weight sums, raising `ModelRetry` with a 1-retry budget per category
  (per docs, default budget is 1 — set explicitly). Bull and Bear run via
  `asyncio.gather` through models wrapped in a shared
  `ConcurrencyLimiter(max_running=2)`; Risk then Judge run sequentially
  after them (Judge needs both + Risk).
- **Rationale**: Docs confirm typed validation, `ModelRetry` self-correction,
  async `run`, and a shared limiter across models — exactly the
  Constitution IV + "max 2 concurrent calls" requirements.
- **Alternatives**: Raw SDK prompting + hand JSON parsing (rejected: no
  validated contracts); one mega-agent with role prompts (rejected:
  debate independence unverifiable); LangGraph etc. (rejected: framework
  weight, no benefit at this scale).

## D3 — Model provider: OpenRouter via Pydantic AI

- **Decision**: `OpenRouterModel(SIGNALDESK_MODEL)` from the
  `pydantic-ai-slim[openai]` install (docs: dedicated `openrouter` extra
  also exists — VERIFY which the pinned version exposes at build start);
  key from server-side env `OPENROUTER_API_KEY` only. Model slug is an env
  var (default chosen at build start from OpenRouter's structured-output
  capable models; a cheap capable model is sufficient — mock mode covers
  outage). No key ⇒ mock mode (D6).
- **Rationale**: User confirmed OpenRouter; provider abstraction lets the
  slug swap without code change.
- **Alternatives**: Direct OpenAI/Anthropic SDKs (rejected: user has
  OpenRouter; multi-SDK surface); local model (rejected: 8 GB rule).

## D4 — Market data: yfinance adapter behind `asyncio.to_thread`

- **Decision**: `market_data.py` wraps yfinance (`history` 1y daily,
  `financials`/info-best-effort) — every call in `asyncio.to_thread` with
  `asyncio.wait_for` timeout (30 s), normalised into EvidenceItems
  (type/source/timestamp/trust) or a recorded gap. NSE filing references
  are outbound links (NSE symbol page pattern), never scraped PDFs.
  15-minute in-process cache per symbol; timestamps displayed (FR-016).
- **Rationale**: Balanced-bundle discovery decision; yfinance is sync, so
  threadpool + timeout protects the event loop and the demo.
- **Alternatives**: Dedicated news API (rejected: extra key, cost);
  NSE scraping (rejected: brittle, terms risk, time); live websocket feed
  (rejected: scope).

## D5 — Evidence, trust, and the anti-flip guard

- **Decision**: EvidenceItem trust levels: `official` (filing-link
  corpora/financial statements), `market` (price/financial data),
  `news` (timestamped headlines), `shock-unverified` (fake-news fixture),
  `shock-injected` (poisoned fixture), `shock-genuine` (genuine fixture,
  treated as news+). Orchestration rule (code, not prompt): for
  fake/poison shocks, if the new Judge verdict direction differs from the
  report baseline AND no new `official/market/news` evidence supports the
  flip, the baseline direction is retained and the report shows
  "verdict held — uncorroborated shock" plus the injection/unverified
  flag. Genuine shocks may flip. Judge prompts also instruct this, but the
  guard does not rely on the prompt.
- **Rationale**: Constitution III — manipulation resistance must not depend
  on model obedience.
- **Alternatives**: Prompt-only defence (rejected: unverifiable); dropping
  shocks from evidence entirely (rejected: demo must show handling, and
  genuine shocks must be able to move the verdict).

## D6 — Mock mode (provider down / no key)

- **Decision**: Deterministic in-process mock agents implementing the same
  schemas; claims cite real retrieved evidence IDs; probabilities derived
  from computed statistics by a fixed rule (e.g. momentum/volatility
  buckets) so output is plausible-but-labelled. Every mock-produced report
  carries `provenance: "mock"` rendered as a visible MOCK badge (FR-013).
  Tests use mock/test-double models exclusively — CI/demo never needs a key
  or network for the test suite.
- **Rationale**: Live-demo insurance (SC-006) without fabrication.
- **Alternatives**: Fail-hard without key (rejected: dead demo on rate-limit).

## D7 — Frontend: public route, Clay tokens, one added dep

- **Decision**: New public TanStack route `routes/signaldesk.tsx` (outside
  authenticated `_layout`); components under `components/signaldesk/`;
  Clay tokens as CSS variables in `index.css` (additive) + Tailwind 4
  arbitrary values referencing the vars; semantic card mapping from PRD
  §13. API access via a small typed `fetch` wrapper mirroring
  `docs/API_CONTRACTS.md` (generated-client regeneration is a post-MVP
  cleanup; the wrapper is ~1 file). Only frontend dep added: `recharts`
  (price chart). Icons: existing `lucide-react`.
- **Rationale**: Judges must not meet a login wall; template generated
  client regen is valuable but not on the critical path.
- **Alternatives**: Route inside `_layout` behind auth (rejected: demo
  friction); full design-system rewrite of existing pages (rejected:
  scope).

## D8 — Runtime versions (VERIFY-AT-BUILD, first build task)

- **Decision**: Backend on uv-managed Python 3.14 per template constraint
  (`requires-python = ">=3.14,<4.0"`); first build task = clean
  `uv sync` + import smoke for `pydantic_ai`, `yfinance`, and an
  `OpenRouterModel` construction (no network call). If 3.14 wheel/API
  issues appear, fall back by relaxing `requires-python` to `>=3.11` and
  using uv-managed 3.13 — recorded as a plan deviation, not a silent fix.
- **Rationale**: Template already pins the floor; discovering incompatibility
  costs minutes at build start, hours mid-build.
- **Alternatives**: Day-one downgrade to 3.12 (rejected: needless churn
  until proven).

## D9 — Portfolio & statistics: pure deterministic modules

- **Decision**: `portfolio.py` (`validate_order(state, order) -> result`
  with named-rule rejections; `apply_order`) and `statistics.py`
  (returns over 1m/3m/6m/1y windows present in data, annualised volatility
  from daily returns, max drawdown) are pure functions of their inputs,
  unit-tested without DB/network. Orders price at last retrieved close
  with its timestamp; no intra-order price fetching in MVP.
- **Rationale**: Constitution II; these are the most testable, most
  judge-auditable rules in the product.
- **Alternatives**: LLM-suggested allocations enforced by validator
  (rejected for MVP: suggestions may appear as text in Judge output, but
  enforcement/acceptance never consults the model).

## Open VERIFY-AT-BUILD list (owned by first build tasks, not blockers)

1. Pinned `pydantic-ai-slim` version's OpenRouter extra + `Agent` API shape
   (docs consulted describe v2-style signatures — verify against installed).
2. yfinance field availability for NSE symbols (`.NS`): financials
   statement names/columns, news payload shape — adapter must degrade to
   recorded gaps per-field (FR-014), never crash the report.
3. `recharts` bundle behaviour under the existing Vite/SWC setup (standard;
   smoke in quickstart).
4. Alembic autogenerate against SQLite for the new migration (hand-review
   the generated migration; portable types only).
