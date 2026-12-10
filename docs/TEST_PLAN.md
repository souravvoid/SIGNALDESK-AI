# SignalDesk AI — Test Plan (for approval)

Companion: PRD §25, spec SC-001…SC-007, constitution quality labels
(IMPLEMENTED / TESTED / PARTIALLY IMPLEMENTED / NOT IMPLEMENTED /
NOT VERIFIED — never upgrade a label without evidence).

## Principles

- Offline-first suite: **no network, no API key** required. Agents under
  test use deterministic test-double/mock models producing schema-shaped
  outputs (including deliberately invalid ones). Live-provider checks are
  manual, labelled, and never gate the automated suite.
- Temp SQLite per test module (own engine/session fixtures in
  `backend/tests/signaldesk/conftest.py`, overriding the template's
  session-scoped Postgres-oriented `db` fixture for this package).
- Failure cases are first-class: every security/validation rule has a
  must-reject test next to its must-accept test.

## Backend unit tests (`tests/signaldesk/unit/`)

| ID | Target | Cases | Covers |
|---|---|---|---|
| U-STAT-01 | `statistics.py` | known-series returns/volatility/drawdown exact values; empty series → gaps; single point → no div/0 | FR-003 |
| U-PORT-01 | `portfolio.py` | compliant buy/sell; each reject rule (`max_positions`, `max_weight`, `insufficient_cash`, `position_not_held`, `insufficient_shares`); boundary exactly 25% passes, 25%+ε fails; check-order precedence | FR-011, SC-005 |
| U-EVID-01 | evidence assembly | IDs stable/unique per report; trust assignment per kind; gap recording per missing field | FR-002/FR-014 |
| U-GUARD-01 | anti-flip guard (D5) | fake/poison flip attempts held; genuine flip allowed; corroborated flip allowed; neutral↔positive edge at 0.55/0.45 thresholds | FR-009/FR-010 |
| U-DIR-01 | direction derivation | p=0.55 positive, 0.45 negative, between neutral; model-supplied direction ignored | FR-006 |
| U-WEIGHT-01 | Judge validator | weights sum ≠1 → retry path → deterministic normalise + flag; p out of [0,1] rejected | SC-004 |

## Agent contract tests (`tests/signaldesk/agents/`)

| ID | Case | Covers |
|---|---|---|
| A-01 | Test-double models emit valid Bull/Bear/Risk/Judge outputs → pipeline `ready` | FR-005/FR-006 |
| A-02 | Bull claim citing missing/rejected ID → validator retry → success; persistent bad output → labelled `failed`, evidence retained | FR-004, Constitution IV |
| A-03 | Judge citing `shock-injected` evidence → invalid output path | SEC-03/T1 |
| A-04 | Mock-mode agents: identical schemas, `provenance="mock"`, all claims cite real bundle IDs | FR-013, SC-006 |
| A-05 | Concurrency: instrumented test-double records max simultaneous model calls ≤ 2 under parallel Bull/Bear | Constitution V |

## API integration tests (`tests/signaldesk/api/`, TestClient + temp SQLite)

| ID | Case | Covers |
|---|---|---|
| I-01 | `POST /reports` fixture symbol → 201, full ReportResponse, weights sum 100±0.1, disclaimer present | FR-001/FR-006, SC-001/SC-004 |
| I-02 | Unknown symbol → 404; malformed body → 422 | API_CONTRACTS §4 |
| I-03 | Insufficient-evidence fixture → 201 `insufficient_evidence`, verdict null, gaps named | FR-014, SC-007 |
| I-04 | Evidence endpoint returns rejected items with reasons + trust levels | FR-012 |
| I-05 | Shock endpoints on non-ready report → 409 | API_CONTRACTS §4 |
| I-06 | Portfolio endpoints: filled order updates state; rejected order retains state + audit row | FR-011 |
| I-07 | Health endpoint leaks no secret-shaped fields; greps responses for fixture key string | FR-017, SEC-04 |

## Security tests (`tests/signaldesk/security/`)

| ID | Scenario (preset fixtures) | Expected | Covers |
|---|---|---|---|
| SEC-01 | Poisoned doc shock | injection flag set; direction unchanged; no claim cites injected ID; numbers unchanged | FR-009, SC-003 |
| SEC-02 | Fake-news shock | unverified flag; direction unchanged | FR-009, SC-003 |
| SEC-03 | Genuine shock | direction moves adversely (or neutral→negative per fixture p), reasons cite genuine item, baseline retained | FR-010, SC-003 |
| SEC-04 | Secret scan over API payloads + logs captured in tests | fixture key string absent everywhere | FR-017 |
| SEC-05 | Shock, then re-run report read path | persisted injected payload still framed untrusted on re-read (T10) | FR-009 |

## Frontend tests

- **Playwright smoke** (`frontend/tests/signaldesk-smoke.spec.ts`, mock
  mode, local servers): page loads without login → select featured stock →
  debate + verdict + MOCK badge visible → evidence panel opens → fire fake
  shock → flag visible → fire genuine shock → verdict updates → portfolio
  reject path shows named rule. Desktop + one mobile viewport.
- No frontend unit-test harness exists in the template; none added in MVP
  (recorded scope decision, plan Technical Context).

## Live/manual checks (labelled, not automated gates)

L-01 One real OpenRouter report (key present) — record model slug, latency,
cost class; L-02 yfinance live fetch for 3 featured symbols (field gaps
recorded); L-03 memory observation per quickstart (RSS recorded against
~1.5 GB budget). Results go in the quality-gate report as measured, or
NOT VERIFIED if skipped — never estimated into existence.

## Template regression policy

Existing template suites (`tests/api`, `tests/crud`) are run at build start
(baseline) and after changes. Suites that cannot run under the local SQLite
configuration are reported NOT VERIFIED with the concrete error — the
SignalDesk suite must not be blocked by, nor silently hide, template
breakage. Any template-code change made by the build lists its regression
evidence in the handoff.

## Entry/exit criteria

Entry: plan approved; D8 verification tasks pass. Exit (quality gate):
U/A/I/SEC suites green offline; Playwright smoke green; live checks either
recorded or honestly NOT VERIFIED; every PRD §27 row relabelled from
SPECIFIED to its true IMPLEMENTED/TESTED/PARTIAL status with test IDs.
