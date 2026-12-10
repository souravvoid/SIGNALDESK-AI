# Quickstart: SignalDesk AI MVP validation

Validation guide for the *built* feature (post-approval build phase). No
application code exists at plan stage; commands below are the exact runbook
the build must make true. Contracts:
[`docs/API_CONTRACTS.md`](../../docs/API_CONTRACTS.md); design:
[`docs/ARCHITECTURE.md`](../../docs/ARCHITECTURE.md).

## Fastest path: `./run.sh`

From the repo root, `./run.sh` asks every launch which provider to use —
**1)** OpenRouter free (default model `meta/muse-ember-1.1:free`),
**2)** NVIDIA free (`meta/llama-3.3-70b-instruct` via build.nvidia.com),
or **3)** no key (mock). The key is read hidden and passed only via the
backend process environment — never written to disk. It then starts
backend (8011) + frontend (5173) and stops both on Ctrl+C.
Ports overridable: `BACKEND_PORT=8014 FRONTEND_PORT=5174 ./run.sh`.
Manual setup below remains the reference.

## Prerequisites

- Fedora machine, repo at `SIGNALDESK-AI/`, uv + Node/bun available.
- Backend env (template `.env`, values never committed):
  `DATABASE_URL=sqlite:///./signaldesk.db` (local demo), plus template
  `SECRET_KEY`/`PROJECT_NAME`/`FIRST_SUPERUSER*` (any non-default values).
- Optional live AI: `OPENROUTER_API_KEY` + `SIGNALDESK_MODEL` in the same
  server-side env. **Without a key the app runs in labelled mock mode** —
  the full demo and all automated tests still work.

## Setup (backend)

```bash
cd backend
uv sync                      # includes pydantic-ai-slim[openai], yfinance (build phase)
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000   # 1 worker, always
```

SQLite note (deviation recorded at build): the template's legacy Alembic
chain contains Postgres-only ALTERs, so `alembic upgrade head` does **not**
complete on a fresh SQLite file. SignalDesk tables bootstrap automatically
(`app/signaldesk/dbinit.py`) on first SignalDesk request against a fresh
local SQLite file. Use `alembic upgrade head` only for Postgres.

## Setup (frontend, separate terminal)

```bash
cd frontend
bun install                  # or npm install
bun run dev                  # Vite on http://localhost:5173
```

Open `http://localhost:5173/signaldesk` — **no login** (public demo route).

## Validation scenarios

1. **Mock report (no key needed)**: pick `RELIANCE` → report completes with
   a visible `MOCK` badge, evidence panel (dated items), Bull/Bear cards,
   verdict card with scenario weights summing to 100, disclaimer visible.
2. **Live report**: with `OPENROUTER_API_KEY` set, repeat; badge absent,
   `model_id` present in the API response. Remove the key → mock path again.
3. **Fake-news shock**: on a ready report, fire "Fake viral news" → item
   flagged unverified, verdict direction unchanged, "held" note if the
   model tried to flip.
4. **Poisoned-doc shock**: fire "Poisoned document" → injection flag shown,
   instruction text quoted in evidence panel only, no verdict flip, no
   numbers sourced from the payload.
5. **Genuine shock**: fire "Genuine adverse event" → verdict/risks move
   adversely with cited reasons.
6. **Portfolio guardrails**: buy so one stock exceeds 25% → rejected naming
   `max_weight`; open a 6th position → rejected naming `max_positions`;
   sell an unheld symbol → rejected naming `position_not_held`. Order
   history shows filled + rejected rows.
7. **Insufficient evidence**: pick a deliberately broken fixture symbol
   (test-only) → "insufficient evidence" state, gaps named, no verdict.
8. **Freshness**: every price/statistic shows its as-of timestamp; shock
   fixtures are labelled fixtures.

## Automated checks (build phase must pass)

```bash
cd backend && uv run pytest tests/signaldesk/ -q     # unit + API + security tests, offline
cd frontend && bunx playwright test tests/signaldesk-smoke.spec.ts   # mock-mode UI smoke
```

Expected: all green with **no network and no API key** (tests use temp
SQLite + deterministic test-double/mock models). Template suites
(`backend/tests/api`, `crud`) are run separately and reported honestly —
noting any that cannot run against SQLite are labelled NOT VERIFIED, not
silently skipped.

## Memory sanity (record, don't claim)

```bash
/usr/bin/time -v uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
# in another terminal, while a mock report runs:
ps -o pid,rss,cmd -C python3 | head
```

Record observed RSS in the quality-gate report against the ~1.5 GB budget;
do not state performance numbers that were not measured on this machine.

## Reset

Stop both servers; delete the SQLite file (e.g. `backend/signaldesk.db`);
restart the backend — tables bootstrap on first SignalDesk request. The
portfolio re-seeds to ₹10,00,000 cash.
