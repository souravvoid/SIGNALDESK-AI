# SignalDesk AI

**Evidence-backed, manipulation-resistant research desk for Indian stocks.**
Built for **PromptWaves 2026**.

[![Test Backend](https://github.com/souravvoid/SIGNALDESK-AI/actions/workflows/test-backend.yml/badge.svg)](https://github.com/souravvoid/SIGNALDESK-AI/actions/workflows/test-backend.yml)
[![Test Docker Compose](https://github.com/souravvoid/SIGNALDESK-AI/actions/workflows/test-docker-compose.yml/badge.svg)](https://github.com/souravvoid/SIGNALDESK-AI/actions/workflows/test-docker-compose.yml)

SignalDesk AI turns one NSE symbol at a time into an auditable research
report: dated market/financial/news evidence with citations and trust
labels, a visible bull-vs-bear debate, a judge verdict with 30-trading-day
probabilistic scenarios (**no price targets**), a market-shock manipulation
demo, and a risk-capped paper portfolio. The demo route is public — no login.

> [!IMPORTANT]
> **Honest status — MVP, not a finished product.**
> - The deterministic core (evidence, citation validators, shock guard,
>   portfolio limits) and the mock agent path are tested offline.
> - The **live LLM path is NOT VERIFIED**. The available OpenRouter key had a
>   $0 per-key spending limit (`403 Key limit exceeded`), so every live
>   attempt was blocked by the provider, not by app code. Without a funded
>   key the app runs in clearly labelled **mock mode**.
> - Forecast probabilities are **uncalibrated**. Nothing here is an accuracy
>   claim or investment advice.
>
> Full measured evidence and limitations:
> [`docs/QUALITY_GATE.md`](docs/QUALITY_GATE.md).

## What it does

- **Evidence first** — yfinance price history, financials, and news are
  collected with timestamps, stable `E#` IDs, and trust levels
  (official / market / news). Missing data becomes a **named gap**, never an
  invented number.
- **Visible debate** — five PydanticAI agents (Research → Bull ∥ Bear → Risk
  → Judge) with typed outputs and a shared concurrency cap of 2. The mock
  path uses the same schemas and is always labelled `provenance="mock"`.
- **Manipulation resistance** — a poisoned document is flagged `injection`,
  unverified sources are held neutral, and the verdict's probability is
  bounded by deterministic validators. A genuine adverse shock moves the
  verdict instead.
- **Risk-capped paper portfolio** — 25% max position weight, max-position
  count, cash and share checks. Rejections name the rule that failed
  (`max_weight`, `max_positions`, `insufficient_cash`, …).
- **Explainable by construction** — every claim cites evidence IDs; the UI
  exposes evidence, rejected items, gaps, freshness, and a visible
  disclaimer. A `MOCK` badge appears whenever models are simulated.

## Screenshots

Mock-mode captures from the local demo (2026-12-10):

![SignalDesk dashboard](docs/screenshots/dashboard.png)

<details>
<summary>Full report and manipulation-guard screenshots</summary>

![Evidence-backed report](docs/screenshots/report.png)

![Poisoned document held by the guard](docs/screenshots/shock-guard.png)

</details>

## Stack

| Layer | Choice |
|---|---|
| Backend | FastAPI, SQLModel, SQLite (local), Pydantic |
| Agents | PydanticAI → OpenRouter free model or NVIDIA free API; deterministic mocks |
| Market data | `yfinance` (unofficial; failures degrade to gaps) |
| Frontend | React + Vite + TypeScript, TanStack Router, Tailwind CSS + shadcn/ui, Recharts |
| Runtime budget | 1 uvicorn worker, SQLite only, ≤2 concurrent model calls, ~0.6 GiB measured app RSS on an 8 GB machine |

## Quick start

Prerequisites: Linux/macOS with [`uv`](https://docs.astral.sh/uv/) and
`bun` (or Node/npm).

```bash
git clone git@github.com:souravvoid/SIGNALDESK-AI.git
cd SIGNALDESK-AI
./run.sh
```

`run.sh` asks which free provider to use on every launch:

1. **OpenRouter free** — default model `meta/muse-ember-1.1:free`
2. **NVIDIA free API** — default model `meta/llama-3.3-70b-instruct`
3. **No key — mock mode** — full demo, labelled `MOCK`, $0

The key is read hidden and passed only through the backend process
environment. It is never written to disk or committed. Then open:

**<http://localhost:5173/signaldesk>** — use `localhost`, not `127.0.0.1`
(CORS is localhost-only in the MVP).

### Manual start

```bash
# terminal 1 — backend
cd backend
uv sync
DATABASE_URL=sqlite:///./signaldesk.db uv run uvicorn app.main:app --port 8011

# terminal 2 — frontend
cd frontend
bun install
VITE_API_URL=http://127.0.0.1:8011 bun run dev
```

On SQLite, the SignalDesk tables bootstrap automatically
(`app/signaldesk/dbinit.py`) because the template's legacy Alembic chain
contains Postgres-only ALTERs. Postgres deployments use Alembic normally.
Ports can be overridden: `BACKEND_PORT=8014 FRONTEND_PORT=5174 ./run.sh`.

## 60-second demo

1. Pick **RELIANCE** → *Run evidence-backed analysis* → verdict card
   (scenario weights sum to 100, disclaimer visible).
2. Click an `E#` citation chip → the matching evidence panel item highlights.
3. **Fire poisoned document** → `injection` flag, instruction text stays
   quoted in evidence only, verdict direction held.
4. **Fire genuine shock** → probability moves adversely with cited reasons.
5. Try to buy `999999` shares → rejected by a named portfolio rule.

## Tests

The SignalDesk suite is offline: temp SQLite, no network, no API key.

```bash
cd backend
uv run pytest tests/signaldesk/ -q      # 76 passed
uv run ruff check tests/signaldesk/
```

CI runs the full backend suite with a **90% coverage gate**, plus Playwright
UI smoke, Docker Compose, Zizmor, and a conflict detector. The measured
report — including what is *not* verified — is
[`docs/QUALITY_GATE.md`](docs/QUALITY_GATE.md).

## Project layout

```text
backend/app/signaldesk/    evidence, agents, validators, shocks, portfolio, market data
backend/tests/signaldesk/  offline unit, API, agent-wiring, and security tests
frontend/src/              React app; public /signaldesk route
docs/                      PRD, architecture, API contracts, threat model, quality gate
specs/                     Spec Kit constitution, spec, plan, tasks, quickstart
prototypes/shock-guard/    throwaway spike — played and KILLED (56% balanced accuracy)
run.sh                     one-command launcher (mock / OpenRouter / NVIDIA)
```

## Documentation

- [Product requirements](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API contracts](docs/API_CONTRACTS.md)
- [Threat model](docs/THREAT_MODEL.md)
- [Test plan](docs/TEST_PLAN.md)
- [Quality gate — measured results](docs/QUALITY_GATE.md)
- [MVP quickstart / validation scenarios](specs/001-signaldesk-mvp/quickstart.md)
- [Shock-guard spike brief and kill decision](prototypes/shock-guard/BRIEF.md)

## Known limitations

- **Live LLM path not verified** (no funded key); mock fallback is labelled.
- **Probabilities are uncalibrated** — there is no backtest or accuracy claim.
- **yfinance is unofficial**; financials/news can gap per symbol. Only
  RELIANCE was verified live; gaps are surfaced by name.
- **CORS is localhost-only**; public deployment needs an origin review.
- Template auth/items/email routes are dormant and not hardened for public
  deployment.
- Deployment is not configured: the FastAPI Cloud workflow is manual-only
  (`workflow_dispatch`) until the necessary secrets/vars and database exist.
- No streaming: a report POST is synchronous (mock instant; live bounded by
  provider latency and timeouts).

## Disclaimer

This is an educational and research demo, **not investment advice** and not a
recommendation to buy or sell any security. It produces no price targets.
Market data may be delayed or incomplete, and scenario probabilities are
uncalibrated estimates. Investing involves risk; do your own research.

## License

MIT — see [`LICENSE`](LICENSE). Built on the Full Stack FastAPI Template.
