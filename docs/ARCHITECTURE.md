# SignalDesk AI — Architecture (for approval)

Companions: [PRD](PRD.md) §14–§24 · [API contracts](API_CONTRACTS.md) ·
[Threat model](THREAT_MODEL.md) · [Test plan](TEST_PLAN.md) ·
`specs/001-signaldesk-mvp/plan.md` + `research.md` (decisions D1–D9).

## 1. System context

```mermaid
flowchart LR
    Judge["Judge / retail investor<br/>(browser, localhost)"]
    subgraph Machine["Fedora machine — 8 GB RAM, local-first"]
        FE["React + Vite frontend<br/>/signaldesk (public route)<br/>Clay tokens, Recharts"]
        BE["FastAPI (1 uvicorn worker)<br/>template app + signaldesk router"]
        DB[("SQLite<br/>reports, evidence,<br/>paper portfolio")]
        CACHE["In-process evidence<br/>cache (15 min, bounded)"]
        AG["Pydantic AI agents<br/>Research · Bull · Bear<br/>Risk · Judge (cap 2)"]
        MOCK["Mock agents<br/>(labelled fallback)"]
    end
    YF["yfinance<br/>(public NSE data)"]
    OR["OpenRouter<br/>(hosted models)"]
    NSE["NSE filing links<br/>(outbound only)"]

    Judge --> FE
    FE -->|"REST /api/v1/signaldesk"| BE
    BE --> DB
    BE --> CACHE
    BE -->|"to_thread + timeout"| YF
    BE --> AG
    AG --> OR
    BE -.->|"no key / provider down"| MOCK
    FE -->|"filing link"| NSE
```

Template parts reused untouched: FastAPI wiring/CORS, SQLModel engine,
generated-client tooling (regeneration post-MVP), `components/ui`,
theme provider, test harnesses. Dormant in MVP: auth/users/items/email/
Postgres-specific paths (see plan Complexity Tracking).

## 2. Report pipeline (sequence)

```mermaid
sequenceDiagram
    participant U as Judge UI
    participant API as FastAPI route
    participant MD as market_data (to_thread)
    participant R as Research agent
    participant BB as Bull ∥ Bear agents
    participant RK as Risk agent
    participant J as Judge agent
    participant V as Validators + guard (code)
    participant DB as SQLite

    U->>API: POST /reports {symbol}
    API->>MD: fetch price/financials/news (30s timeout ea.)
    MD-->>API: EvidenceItems + gaps
    API->>API: statistics.py (deterministic) → statistic items
    API->>R: classify bundle (trust, rejected, gaps)
    R-->>API: accepted/rejected/gaps (schema-validated)
    alt insufficient citable evidence
        API->>DB: persist status=insufficient_evidence
        API-->>U: 201 report, verdict=null, gaps named
    else sufficient
        API->>BB: gather(Bull, Bear) — shared limiter max_running=2
        BB-->>API: BullOutput, BearOutput (citation-validated)
        API->>RK: RiskOutput (risks, conflicts, flags)
        API->>J: JudgeOutput (p_up_30d, scenarios, reasons)
        API->>V: bounds, weights-sum, citation resolution
        V-->>API: valid verdict (+ direction derived in code)
        API->>DB: persist ready report (provenance live|mock)
        API-->>U: 201 ReportResponse
    end
```

Shock application re-enters at Research with the preset item appended;
Bull/Bear/Risk/Judge re-run; the deterministic anti-flip guard (D5) then
either accepts the new direction (genuine/corroborated) or holds the
baseline with `held_by_guard=true` and a visible flag.

## 3. Agent concurrency & failure model

- Shared `ConcurrencyLimiter(max_running=2)` wraps the model for ALL
  agents (queueing, never exceeding 2 in-flight provider calls).
- Bull and Bear are the only concurrent pair; Risk waits for both; Judge
  waits for Risk. Worst case latency ≈ 2 model generations deep.
- Each agent: structured output → output_validator → ≤1 `ModelRetry`
  (explicit budget) → pipeline failure path (`failed` report, evidence
  kept, labelled error). No silent coercion (Constitution IV).
- Provider unreachable/timeout ⇒ if evidence suffices, mock agents produce
  the report with `provenance:"mock"`; the UI badge is mandatory (FR-013).

## 4. Data & persistence

SQLite via generalised `DATABASE_URL` (research D1); entities and rules in
`specs/001-signaldesk-mvp/data-model.md`. Reports are immutable snapshots
except for shock-driven verdict replacement (baseline retained).
Evidence cache is process-local and expires — correctness never depends on
it; the DB copy per report is the audit record.

## 5. Frontend architecture

One public route `/signaldesk` (no auth layout). Sections reusing Clay
tokens: UniverseBar (featured/all) → PriceChart+Statistics → DebateCards
(Bull mint/teal, Bear coral/pink) → VerdictCard (deep-teal featured) →
EvidencePanel (cream/lavender; rejected items visible) → ShockPanel
(ochre risk accents) → PortfolioPanel. Real gain/loss colours remain the
semantic `#22c55e/#ef4444`, distinct from brand cards. All API shapes from
`lib/signaldesk/types.ts`, mirroring API_CONTRACTS.md.

## 6. Resource controls (design-enforced)

1 uvicorn worker · ≤2 concurrent model calls · no local models · SQLite ·
yfinance in a bounded threadpool with timeouts · 15-min bounded cache ·
Recharts only added frontend dep · lazy report rendering (evidence list
virtualisation only if needed post-MVP) · logs capped by template defaults
+ no payload logging of secrets/documents beyond IDs.

## 7. Deployment

MVP: `uvicorn app.main:app` (1 worker) + Vite dev server, both localhost;
recorded walkthrough as backup (PRD §23). Stretch: build frontend into the
template's served `frontend/` dir (single process) and/or a small VPS —
keys stay in server env. No Docker required for the MVP path.

## 8. Explicit non-designs (post-MVP)

SSE streaming of agent stages · generated-client regeneration · removing
dormant template deps · filing-PDF parsing · multi-user/auth · live ticks ·
backtesting. Each is a future spec, not silent scope creep.
