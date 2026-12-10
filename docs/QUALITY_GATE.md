# SignalDesk AI MVP — Quality Gate Report

Date: 2026-12-10 · Spec: `specs/001-signaldesk-mvp/` · Constitution v1.0.0.
Labels are literal: IMPLEMENTED / TESTED / PARTIALLY IMPLEMENTED /
NOT IMPLEMENTED / NOT VERIFIED. Nothing below upgrades a label without
the named evidence.

## Test results (measured this session)

| Suite | Command | Result |
|---|---|---|
| SignalDesk backend (unit + agents + API + security) | `cd backend && uv run pytest tests/signaldesk/ -q` | **76 passed**, 0 failed (offline: temp SQLite, mock/test-double models) |
| Lint (new backend code) | `uv run ruff check app/signaldesk app/api/routes/signaldesk.py app/models.py app/core/{config,db}.py tests/signaldesk` | **All checks passed** |
| Frontend build | `cd frontend && bun run build` | **Passed** (tsc + Vite; `signaldesk` chunk emitted) |
| Playwright UI smoke | dedicated minimal config `frontend/playwright.signaldesk.config.ts` (template auth-setup project bypassed), live servers | **1 passed** — picker → verdict → poisoned-shock flag → genuine shock → portfolio rejection by name |
| Live API smoke (real yfinance, mock agents) | curl sequence vs uvicorn :8011 | Snapshot RELIANCE: 247 sessions, ₹1,278.80 @ 2026-12-10, 0 gaps. Report ready (mock). Fake→`unverified` held neutral; poisoned→`injection` held neutral (p≠0.99); genuine→p 0.50→0.32 negative. Buy filled; oversized buy rejected `insufficient_cash` |
| Live LLM report (OpenRouter) | live POST vs uvicorn :8012 with user-supplied backup key (env only, never committed) | **ATTEMPTED — BLOCKED BY KEY LIMIT, NOT CODE**: health correctly reported live mode; OpenRouter returned `403 Key limit exceeded (total limit) — $0.00 of $0.00 used; Per-API key limit`; app correctly returned labelled 502. Live path remains **NOT VERIFIED** until the per-key limit is raised/removed in OpenRouter workspace key settings (or an unlimited key is used) |
| Template regression vs SQLite | `DATABASE_URL=sqlite… pytest tests/api tests/crud` (create_all) | **20 passed, 38 failed** — template suites assume Postgres dialect; under their designed Postgres they were not run (no DB server in scope). Label: **NOT VERIFIED** for Postgres, **PARTIALLY IMPLEMENTED** under SQLite. SignalDesk suites are independent of this |
| Baseline (pre-change) template test | sqlite import attempt | Failed at `PostgresDsn` validation — the failure T005 fixes; recorded before changes |

## Feature status vs PRD §27

| Requirement | Status | Evidence |
|---|---|---|
| Research | TESTED | U-STAT/U-EVID/I-01 + live RELIANCE snapshot (1 symbol live) |
| Multi-agent debate | PARTIALLY IMPLEMENTED | Mock/test-double path TESTED (A-01…A-05); live OpenRouter path NOT VERIFIED (no key) |
| Probabilistic forecasts | PARTIALLY IMPLEMENTED | Structure TESTED (weights/direction/bounds); calibration NOT VERIFIED, no accuracy claim made |
| Verifiable citations | TESTED | Citation validators + API audit assertions (SEC-03, I-01) |
| Manipulation resistance | TESTED (mock + live-data smoke) | SEC-01/02/03/05, guard unit tests; live-model behaviour NOT VERIFIED |
| Risk-managed paper portfolios | TESTED | U-PORT-01, I-06, boundary 25% pass / 25.01% fail |
| Explainability | TESTED | Evidence endpoint + panel, rejected-item visibility (T040–T042) |
| Financial guardrails | TESTED | No price targets anywhere; disclaimer in payload+UI; mock badge; freshness timestamps; secret-scan SEC-04 |

## Known bugs & limitations (honest list)

1. **Template Alembic chain ≠ SQLite.** Legacy migrations contain
   Postgres-only ALTERs; local SQLite tables come from the `dbinit`
   bootstrap instead. `alembic upgrade head` on a fresh SQLite file
   fails partway (verified). Postgres path keeps the migration.
2. **Template test suites under SQLite: 20/58 pass.** Postgres-dialect
   assumptions in template code/tests. SignalDesk does not depend on them.
3. **Live LLM path untested end-to-end** (no OpenRouter key this session).
   Wrong model slug/quota behaviour will surface as labelled `failed`/
   mock fallback, but that behaviour is NOT VERIFIED live.
4. **Probabilities are uncalibrated.** Mock formula is published in code;
   live judge estimates are anchored to evidence, never backtested.
5. **yfinance fragility:** unofficial source; financials/news may gap per
   symbol (handled as named gaps; verified live for RELIANCE only —
   other featured symbols NOT VERIFIED live).
6. **CORS is localhost-only** (template `FRONTEND_HOST`): opening the UI
   via `127.0.0.1:5173` blocks API calls in-browser (observed, worked
   around with `localhost`). Public deployment must revisit origins.
7. **Fresh-route build order:** `tsc` fails on a brand-new TanStack route
   until Vite generates `routeTree.gen.ts` once (observed; one
   `vite build` first fixes it).
8. **Template `.env` secrets are `changethis`** (warns in development).
   Must be replaced before any non-local deployment. Never commit a real
   `.env`.
9. Portfolio pricing uses last retrieved close per symbol (stale-price
   display included); symbols never reported fall back to avg cost for
   valuation with weight shown as `—` where no close exists.
10. No streaming: report POST is synchronous (mock: instant; live:
    bounded by provider latency + timeouts, budget SC-001 < 2 min).

## Security limitations

See `docs/THREAT_MODEL.md` residual risks. Headline: semantic injection
that cites real evidence misleadingly can colour reasoning text (citations
make it auditable, not impossible); no auth in MVP (local single-user);
dormant template auth/email routes must be disabled before any public
deployment.

## Memory observations (measured)

- Backend uvicorn (Python child): **209,336 KB RSS ≈ 0.20 GiB**
- Vite dev server: **347,816 KB RSS ≈ 0.34 GiB**
- Combined app services ≈ **0.58 GiB** vs ~1.5 GiB target ✅
- System available RAM during smoke: 3,353 MB (of 7,627 MB); zram swap
  present but NOT counted as RAM per constitution.
- Note: production static serving via FastAPI would remove the Vite
  process from the sum entirely.

## Deployment status

**Local-first, verified:** backend `DATABASE_URL=sqlite:////tmp/…db uv run
uvicorn app.main:app --port 8011`, frontend `bun run dev` on 5173
(`VITE_API_URL=http://127.0.0.1:8011`), UI at
`http://localhost:5173/signaldesk` (use `localhost`, not 127.0.0.1 — CORS).
Frontend also builds into the template's served `backend/app/frontend/`.
MySQL/Postgres/public deployment: NOT IMPLEMENTED (stretch, post-gate).

## Demo instructions (60 seconds)

1. Start both servers per `specs/001-signaldesk-mvp/quickstart.md`.
2. Open `/signaldesk`, pick **RELIANCE**, click **Run evidence-backed
   analysis** → verdict card (MOCK badge unless a key is set) + bull/bear.
3. Click an `E#` chip → evidence panel highlights the source.
4. **Fire poisoned document** → injection flag, verdict held.
5. **Fire genuine shock** → probability drops.
6. Portfolio: try buying 999999 shares → rejected by named rule.

## Recommended next improvements

1. Add OpenRouter key; run L-01 live report; record latency/cost; adjust
   `SIGNALDESK_MODEL` default if needed.
2. Calibration harness: replay historical snapshots, score 30-day
   outcomes before any accuracy language.
3. SSE stage streaming + generated API client (retire hand wrapper).
4. Filing-PDF evidence extraction behind existing link items.
5. Decide template fate: retire dormant auth/email/Postgres machinery in
   a dedicated, test-gated feature (deleting it blindly is how working
   code dies).
6. Featured-universe price fan-out caching already in place; consider
   server-side pre-warm on startup for instant first paint.
