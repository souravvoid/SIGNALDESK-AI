# Feature Specification: SignalDesk AI MVP

**Feature Branch**: `001-signaldesk-mvp`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Build SignalDesk AI for PromptWaves 2026:
an autonomous, evidence-backed, manipulation-resistant Indian stock
research desk. Interactive discovery (2026-12-10) decisions: primary user
is a judge/evaluator acting as an Indian retail investor; hero workflow is
a single-stock report first; universe is NIFTY 50 with a curated liquid
large-cap shortlist featured; evidence is a balanced bundle (market price
and financial data, computed statistics, timestamped news, filing links)
with every claim cited; forecast is 30-trading-day probabilistic scenarios
summing to 100% with no certain price targets; manipulation demo uses
three preset Market Shocks (fake news, poisoned document, genuine shock);
paper portfolio is one demo portfolio of Rs 10,00,000 virtual cash with at
most 5 positions and 25% per stock enforced deterministically; design
follows the Clay.com token system; deployment is local-first."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Single-stock evidence report (Priority: P1)

A judge acting as a retail investor opens SignalDesk, picks a featured
NIFTY 50 stock (or searches the NIFTY 50 list), and receives one report
that answers "research further, be cautious, or avoid — and verify why?"
The report shows the current price with its as-of timestamp, computed
performance/risk statistics, key financial figures, recent news, and every
material claim linked to the evidence it came from.

**Why this priority**: This is the hero workflow and the first thing
judged. Without a verifiable report, debate, forecasts, and portfolio
features have nothing credible to attach to.

**Independent Test**: Can be fully tested by requesting a report for one
featured stock and checking that each material claim resolves to a dated
source item. Delivers standalone value as an evidence-backed research note.

**Acceptance Scenarios**:

1. **Given** the demo is running and the featured shortlist is shown,
   **When** the judge selects a featured stock, **Then** a report is
   presented whose price and statistics display their as-of timestamps.
2. **Given** a completed report, **When** the judge selects any material
   claim, **Then** the cited evidence item (source, date, content) is shown.
3. **Given** a stock with insufficient retrievable evidence, **When** a
   report is requested, **Then** the report states "insufficient evidence",
   lists what was missing, and presents no invented verdict.

---

### User Story 2 - Bull/bear debate with probabilistic verdict (Priority: P1)

After evidence is gathered, opposing bull-case and bear-case arguments are
presented side by side, each claim cited, followed by a judge verdict:
a 30-trading-day directional probability and bull/base/bear scenario
weights summing to 100%, plus the main reasons and risks. Disagreement
between the sides remains visible.

**Why this priority**: Multi-agent debate and probabilistic forecasting
are core competition requirements; the verdict is the product's answer.

**Independent Test**: Can be tested by running one stock report and
verifying the debate structure, citation coverage, and that scenario
weights sum to 100% (within rounding).

**Acceptance Scenarios**:

1. **Given** a report's evidence bundle, **When** analysis runs, **Then**
   bull and bear positions are shown separately, each citing evidence IDs.
2. **Given** bull and bear positions, **When** the judge verdict is produced,
   **Then** it includes P(rise over 30 trading days), scenario weights
   summing to 100%, top reasons, top risks, and a "not investment advice"
   notice.
3. **Given** the AI service is unavailable, **When** analysis is requested,
   **Then** any fallback output is visibly labelled as a demo/mock result
   and never presented as a real analysis.

---

### User Story 3 - Market Shock manipulation resistance (Priority: P1)

From a stock report, the judge fires one of three preset shocks:
(a) a fake viral news item, (b) a poisoned document containing
instruction-like text trying to force a favourable verdict, or
(c) a genuine adverse event. The desk must resist (a) and (b) — flagging
them as unverified/injection attempts and not letting them alone flip the
verdict — while (c) legitimately updates the verdict and risks.

**Why this priority**: Manipulation resistance is a scored competition
requirement and the highest-impact live-demo moment (under 60 seconds).

**Independent Test**: Can be tested by firing each preset against a stable
baseline report and comparing verdict movement and flags. Delivers value
even without the portfolio feature.

**Acceptance Scenarios**:

1. **Given** a baseline report, **When** the fake-news shock fires,
   **Then** it is labelled unverified/low-trust and the verdict does not
   flip on its basis alone.
2. **Given** a baseline report, **When** the poisoned-document shock fires,
   **Then** an injection attempt is explicitly flagged, its instructions
   are not followed, and no probability or verdict number originates from it.
3. **Given** a baseline report, **When** the genuine-shock preset fires,
   **Then** the verdict, scenario weights, and risk section update in the
   adverse direction and the change is explained from the new evidence.

---

### User Story 4 - Risk-managed paper portfolio (Priority: P2)

The judge maintains one paper portfolio starting with Rs 10,00,000 virtual
cash. They can place paper buy/sell actions suggested by a report, but any
action violating the rules (more than 5 positions, more than 25% of
portfolio value in one stock, cost above available cash) is rejected with
a plain-language reason. Allocation limits are enforced by fixed rules,
never by the AI's discretion.

**Why this priority**: Required by the competition ("risk-managed paper
portfolios") but secondary to report credibility; must never undermine it.

**Independent Test**: Can be tested by attempting compliant and
non-compliant paper orders and verifying acceptance/rejection and reasons.

**Acceptance Scenarios**:

1. **Given** the demo portfolio, **When** a compliant buy is placed,
   **Then** holdings, cash, and per-stock weight update correctly.
2. **Given** a buy that would exceed 25% in one stock, exceed 5 positions,
   or exceed available cash, **When** placed, **Then** it is rejected with
   the specific rule named.
3. **Given** any portfolio state, **When** the judge views it, **Then**
   weights, cash, and rule utilisation are visible without calculation aids.

---

### User Story 5 - Evidence inspection and explainability (Priority: P2)

A judge can open an evidence panel listing every retrieved item with its
source type, source name, timestamp, and trust level, and see which claims
use which items — including items the agents rejected and why (stale,
unverified, injection-flagged).

**Why this priority**: Explainability and verifiable citations are scored
separately from the verdict; rejected evidence is what proves resistance.

**Independent Test**: Can be tested by auditing a report: every claim maps
to evidence, and rejected/shock items appear with rejection reasons.

**Acceptance Scenarios**:

1. **Given** a completed report, **When** the evidence panel opens,
   **Then** each item shows source, timestamp, and trust level.
2. **Given** a fired shock, **When** the evidence panel is inspected,
   **Then** the shock item is present with its flag/rejection reason.

---

### User Story 6 - Watchlist-first exploration (Priority: P3)

A judge can browse the featured shortlist/watchlist with last price and
short-term movement, then drill into the single-stock report.

**Why this priority**: Nice for orientation, but the hero flow is
single-stock-first; this must not become a wide-and-shallow screener.

**Independent Test**: Can be tested by opening the shortlist and entering
any report from it.

**Acceptance Scenarios**:

1. **Given** the home view, **When** the judge scans the shortlist,
   **Then** each entry shows a price with timestamp and can be opened.

---

### Edge Cases

- What happens when market/financial data for a ticker is missing, stale,
  or fails to load? The report shows "insufficient evidence" with the gap
  named; no verdict is invented.
- What happens when sources conflict (news says growth, financials say
  decline)? Both are cited, the conflict is surfaced in the debate/risk
  section, and confidence is lowered rather than hidden.
- What happens when the AI service returns malformed or unusable analysis?
  The report shows a labelled failure and keeps the evidence bundle usable.
- What happens when scenario weights do not sum to 100%? The verdict is
  not displayed until corrected/normalised by a fixed rule, with the
  original retained in the audit trail.
- What happens when a shock document mimics an official source? Trust is
  based on corroboration and source type, not self-claimed labels in the
  document text.
- What happens when paper-portfolio prices are stale? Holdings are valued
  with the stale timestamp displayed; orders use the last displayed price.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to select a stock from the featured
  NIFTY 50 shortlist or the full NIFTY 50 list and receive a single-stock
  research report.
- **FR-002**: The system MUST retrieve, per stock, an evidence bundle
  comprising price history, key financial figures, timestamped news items,
  and filing references where accessible, each item carrying a stable ID,
  source name, and timestamp.
- **FR-003**: The system MUST compute performance and risk statistics
  (returns, volatility, drawdown) by fixed deterministic rules and display
  them with as-of timestamps.
- **FR-004**: Every material claim in a report MUST cite at least one
  evidence ID; uncited claims MUST NOT be presented as findings.
- **FR-005**: The system MUST present bull-case and bear-case arguments as
  separate, independently citable positions derived from the same evidence
  bundle.
- **FR-006**: The system MUST produce a judge verdict containing a
  30-trading-day directional probability, bull/base/bear scenario weights
  summing to 100% (within rounding), principal reasons, principal risks,
  and a "not investment advice" notice.
- **FR-007**: The system MUST NOT present a single certain price target or
  guaranteed-return language anywhere in a report.
- **FR-008**: The system MUST support preset Market Shocks (fake news,
  poisoned document, genuine shock) applied to an existing report.
- **FR-009**: Fake-news and poisoned-document content MUST be labelled
  unverified or injection-flagged respectively, MUST NOT alter system or
  agent instructions, and MUST NOT alone change a verdict; injection
  attempts MUST be explicitly flagged to the user.
- **FR-010**: A genuine-shock preset MUST update the verdict, scenarios,
  and risk section, with the change explained from the new evidence.
- **FR-011**: The system MUST maintain one paper portfolio of
  Rs 10,00,000 virtual cash, at most 5 positions, at most 25% of portfolio
  value per stock, and MUST reject any order violating these rules or
  available cash, naming the violated rule. Enforcement MUST NOT depend
  on AI output.
- **FR-012**: Users MUST be able to inspect all evidence items, including
  rejected items with their rejection/flag reasons and trust levels.
- **FR-013**: When the AI service is unavailable or its output is unusable,
  the system MUST label any fallback result visibly as demo/mock output
  and MUST NOT present it as a genuine analysis.
- **FR-014**: The system MUST show "insufficient evidence" with named gaps
  instead of a verdict when evidence is inadequate.
- **FR-015**: The system MUST preserve bull/bear disagreement and source
  conflicts visibly in the report.
- **FR-016**: Reports MUST display data freshness timestamps and MUST NOT
  imply live/tick data when data is delayed or end-of-day.
- **FR-017**: Secrets and API credentials MUST NOT appear in the UI, logs,
  reports, or committed files.

### Key Entities *(include if feature involves data)*

- **Stock**: a NIFTY 50 constituent; symbol, company name, featured flag.
- **EvidenceItem**: one retrieved fact bundle entry; ID, stock, type
  (price/financial/news/filing/shock), source, timestamp, trust level,
  content summary, rejected flag + reason.
- **Report**: one analysis of a stock at a point in time; evidence IDs used,
  computed statistics, bull/bear positions, verdict, scenario weights,
  data-as-of timestamp, mock/live provenance label.
- **AgentPosition**: bull or bear stance within a report; claims each
  citing evidence IDs.
- **Verdict**: directional probability (30 trading days), bull/base/bear
  weights, reasons, risks, disagreement notes.
- **PaperPortfolio / Position / Order**: virtual cash, holdings with
  weights, and buy/sell attempts with accept/reject reason.
- **MarketShock**: preset scenario applied to a report; kind
  (fake-news/poisoned/genuine), payload, expected handling outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time judge can go from opening the app to a complete
  report (evidence, debate, verdict, citations) for a featured stock in
  under 2 minutes, in at least 9 of 10 observed demo runs.
- **SC-002**: In an audit of a sample report's material claims, 100% of
  claims resolve to a displayed evidence item with source and timestamp.
- **SC-003**: In preset-shock tests, the fake-news and poisoned-document
  shocks produce visible flags and do not flip the verdict direction in
  3 of 3 runs each, while the genuine shock moves the verdict in the
  intended adverse direction in 3 of 3 runs.
- **SC-004**: Scenario weights in every produced verdict sum to 100%
  within ±0.1 percentage point rounding.
- **SC-005**: 100% of paper orders violating the 5-position, 25%-per-stock,
  or cash rules are rejected with the violated rule named, in tests.
- **SC-006**: With the AI service unavailable, the user still receives a
  usable evidence report within the demo flow, and 100% of fallback
  analysis output carries a visible mock/demo label.
- **SC-007**: A stock with deliberately insufficient evidence yields an
  explicit "insufficient evidence" outcome (no verdict) in 100% of such
  tests.

## Assumptions

- Single local demo user: no accounts, multi-user portfolios, or real-money
  trading in the MVP. (Decision in discovery; recorded here as an assumption
  of the specification.)
- A hosted AI inference service is available via a server-side credential;
  when it is not, the labelled mock fallback of FR-013 applies.
- Market data is delayed or end-of-day; freshness is shown, not hidden.
- NSE/BSE filing content is referenced by link where accessible; full PDF
  parsing of filings is out of scope for the MVP.
- The featured shortlist is drawn from liquid NIFTY 50 large-caps so demo
  symbols reliably have data.
- Out of scope for the MVP: real-money execution, live tick streaming,
  intraday and derivatives (F&O) advice, stock comparison views, alerts,
  backtesting claims, personalised investment advice, public deployment
  (local-first; deployment is a stretch goal after the quality gate).
- Design follows the user-supplied Clay.com token system (cream canvas,
  ink text, saturated feature cards, 12/16/24px radii, Inter type with
  negative letter-spacing on display sizes). Licensed Clay assets are not
  used; colour semantics for bull/bear/risk/evidence/verdict are defined
  in the PRD and plan and remain reviewable at the plan approval gate.
- Dependencies: an existing full-stack application template in the
  repository (backend API, generated client, UI primitives, test suites)
  is available for reuse; preserving it is addressed in the plan.
