# Data Model: SignalDesk AI MVP

Dialect-portable SQLModel tables (SQLite local, Postgres later). All JSON
payloads stored as JSON text columns with Pydantic validation at the
boundary — never trusted on read without re-validating verdict/agent shapes
at API serialisation. IDs: UUID server-side; evidence IDs are
report-scoped (`E1`, `E2`, …) assigned at bundle assembly for stable
citation in UI and agent output.

## Stock

Static universe fixture (code, `universe.py`), not a table in MVP:
`symbol` (NSE code, e.g. `RELIANCE`), `yfinance_symbol` (`RELIANCE.NS`),
`company_name`, `featured: bool`. 50 entries (NIFTY 50), ~15 featured.

## EvidenceItem (table `evidenceitem`)

| Field | Type | Rules |
|---|---|---|
| id | UUID PK | |
| report_id | FK report.id, CASCADE | item belongs to exactly one report |
| evidence_id | str (e.g. `E7`) | unique per report; assigned in assembly order |
| kind | enum: `price` \| `financial` \| `news` \| `filing_link` \| `statistic` \| `shock` | |
| source | str | e.g. `yfinance`, `NSE filings (link)`, `preset:fake-news` |
| source_url | str \| null | filing links and news where available |
| trust | enum: `official` \| `market` \| `news` \| `shock-unverified` \| `shock-injected` \| `shock-genuine` | see research D5 |
| title | str | headline/summary line |
| content | JSON | normalised payload (figures, excerpt, computed values) |
| observed_at | datetime (UTC) | source timestamp; NULL only for computed stats (then `computed_at` set) |
| computed_at | datetime \| null | for `statistic` items |
| rejected | bool + `reason` str \| null | stale/unverified/injection/gap — set by Research stage or shock fixtures |
| created_at | datetime | row creation |

Validation: a `price` item requires ≥1 dated close; `shock` items require
`fixture_kind` in content (`fake-news` \| `poisoned` \| `genuine`).
Uniqueness: `(report_id, evidence_id)`.

## Report (table `report`)

| Field | Type | Rules |
|---|---|---|
| id | UUID PK | |
| symbol | str | must exist in universe fixture |
| status | enum: `draft` \| `ready` \| `insufficient_evidence` \| `failed` | transitions below |
| provenance | enum: `live` \| `mock` | mock ⇒ labelled in every serialisation (FR-013) |
| data_as_of | datetime \| null | max observed_at across non-shock bundle |
| statistics | JSON | output of `statistics.py`: window returns, volatility, max drawdown, last close + its date |
| bull | JSON \| null | validated BullOutput (claims cite evidence_ids) |
| bear | JSON \| null | validated BearOutput |
| risk | JSON \| null | validated RiskOutput |
| verdict | JSON \| null | validated JudgeOutput; absent unless status=`ready` |
| gaps | JSON (list[str]) | named missing evidence (FR-014) |
| held_by_guard | bool | anti-flip guard fired on latest shock application |
| baseline_verdict | JSON \| null | verdict snapshot before most recent shock (for guard + UI diff) |
| model_id | str \| null | OpenRouter slug used, or `"mock"` |
| created_at / updated_at | datetime | |

State transitions: `draft → ready` (JudgeOutput valid + citations resolve);
`draft → insufficient_evidence` (gaps non-empty and no citable price+
financial evidence — Research stage decides deterministically, agent only
advisory); `draft → failed` (agent retries exhausted or provider error —
error surfaced, evidence retained); `ready → ready` on shock application
(verdict replaced after validators + guard; `baseline_verdict` updated).
No transition deletes evidence rows.

## PaperPortfolio (table `paperportfolio`, singleton)

| Field | Type | Rules |
|---|---|---|
| id | int PK = 1 | exactly one row, created lazily with starting cash |
| cash_inr | Decimal | starts 1_000_000.00; never negative (validated on every order) |
| created_at | datetime | |

## Position (table `position`)

| Field | Type | Rules |
|---|---|---|
| portfolio_id | FK = 1 | |
| symbol | str | unique per portfolio |
| quantity | int | > 0 while row exists; 0 ⇒ row deleted |
| avg_cost_inr | Decimal | weighted average on buys |
| updated_at | datetime | |

Derived (not stored): weight % = qty × last_close(symbol) / portfolio_value,
where portfolio_value = cash + Σ qty × last_close. Last close comes from the
latest report's statistics for that symbol (0 if none — then weight shown
as `—`, and buys still validate against cost using that same price rule;
documented limitation L6 in PRD terms).

## PaperOrder (table `paperorder`, append-only audit)

| Field | Type | Rules |
|---|---|---|
| id | UUID PK | |
| portfolio_id | FK = 1 | |
| symbol, side (`buy`\|`sell`), quantity | | quantity > 0 |
| price_inr | Decimal | last retrieved close at application time |
| status | enum: `filled` \| `rejected` | rejected rows retained for UI/audit |
| reject_rule | enum \| null | `max_positions` \| `max_weight` \| `insufficient_cash` \| `position_not_held` \| `insufficient_shares` |
| created_at | datetime | |

Order rules (deterministic, `portfolio.py`): buy rejected if it would open
a 6th position (`max_positions`), if post-trade weight for that symbol
> 25% (`max_weight`), or cost > cash (`insufficient_cash`); sell rejected
if symbol not held (`position_not_held`) or qty > held (`insufficient_shares`).
Check order: held/shares → cash → positions → weight (first failure named).

## Relationships

Report 1—N EvidenceItem. PaperPortfolio 1—N Position, 1—N PaperOrder.
Stock is a code fixture referenced by symbol string (no FK) — if a symbol
leaves NIFTY 50 later, historical reports remain readable.

## Deletion/retention

Demo-local: no retention policy in MVP; reports accumulate in the SQLite
file. A `reset` is deleting the db file (documented in quickstart).
