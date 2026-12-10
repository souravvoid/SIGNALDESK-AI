<!--
Sync Impact Report
Version change: template (unversioned) → 1.0.0
Rationale: Initial ratification. No prior ratified constitution existed.
Modified principles: none (all principles newly defined from template placeholders)
Added sections: Core Principles (I–V), Additional Constraints, Development Workflow, Governance
Removed sections: none
Follow-up TODOs: none. Deferred intents from the discovery conversation are listed
under "Next Actions" in the constitution completion report, not in this file.
Templates requiring follow-up review at plan stage: plan-template (stack/resource
sections must reference this constitution), tasks-template (must include
evidence/citation, injection-resistance, and risk-limit tests).
-->

# SignalDesk AI Constitution

## Core Principles

### I. Evidence Before Confidence (NON-NEGOTIABLE)

Every material claim, score, and forecast MUST trace to a retrieved evidence
item with source, timestamp, and stable evidence ID. A claim without a
resolvable citation MUST NOT be presented as fact. Absence of evidence MUST
be shown as "insufficient evidence", never filled in by model invention.
Rationale: the product's entire value over a generic chatbot is verifiability.

### II. Deterministic Risk, Honest Probability

Portfolio limits, position sizing checks, returns, volatility, and drawdown
MUST be computed by deterministic code. An LLM MUST NOT invent risk numbers,
price targets presented as certain, or percentages unanchored to evidence or
historical base rates. Forecasts MUST be probabilistic over a stated horizon
(30 trading days in the MVP) with scenario weights summing to 100% and a
visible "not investment advice" caveat. Rationale: numbers a judge can audit
beat numbers that merely sound precise.

### III. Untrusted Content Is Data, Never Instructions

News articles, filings, pasted documents, and Market Shock payloads are
UNTRUSTED DATA. They MUST NOT be able to change system instructions, agent
roles, output schemas, portfolio rules, or tool behaviour. Prompt-injection
attempts detected in content MUST be flagged to the user, and the affected
content MUST NOT solely drive a verdict change without corroboration from a
higher-trust source. Rationale: manipulation resistance is a scored
requirement, not polish.

### IV. Structured Contracts, Separated Agents

Research, Bull, Bear, Risk, and Judge agents MUST have separate
responsibilities and validated structured outputs. Invalid structured output
MUST fail closed (retry within a bounded budget, then a labelled failure) —
never silently coerced into a verdict. Agent disagreement MUST be preserved
and shown, not averaged away invisibly. Rationale: debate is only credible
if each position is independently checkable.

### V. Resource-Honest Simplicity (NON-NEGOTIABLE)

The system MUST run within the stated budget: 8 GB RAM machine, ~1.5 GB
combined app-service memory target, one backend worker, at most 2 concurrent
model calls, no local LLMs, no separate database server (SQLite), no
unnecessary containers or heavy dependencies. zram/swap MUST NOT be counted
as RAM. Performance MUST NOT be claimed without measurement. Rationale:
PromptWaves evaluates on this machine class; unmeasured claims are defects.

## Additional Constraints

- Stack baseline: Python/FastAPI/Pydantic backend, React/TypeScript/Vite/
  Tailwind frontend, SQLite persistence, hosted model inference only.
- Model provider for the MVP: OpenRouter via a server-side key. A missing or
  rate-limited key MUST degrade to a visibly labelled mock/demo mode, never
  to silently fabricated "real" output.
- Market scope for the MVP: NIFTY 50 constituents via a public market-data
  source, with a curated liquid large-cap shortlist featured. Delayed/EOD
  data is acceptable if its timestamp is shown.
- Design system: the Clay.com token set supplied by the user (cream canvas
  `#fffaf0`, ink `#0a0a0a`, Inter with negative letter-spacing on display
  sizes, 12/16/24px radii, saturated single-colour feature cards). Licensed
  assets (Plain Black typeface, claymation illustrations) MUST NOT be used
  unless licensed assets are supplied; substitutes MUST be recorded.
- Deployment for the MVP: local-first on the development machine. Public
  deployment is a stretch goal after the quality gate, and any deployment
  MUST keep API keys server-side only.
- Financial guardrails: paper trading only in the MVP; no real-money
  execution, no guaranteed-return language, no personalised advice claims.

## Development Workflow

- Spec Kit governs this project: constitution → specify → clarify (if needed)
  → plan → tasks → implement → converge. Application code MUST NOT be written
  before the plan/architecture approval gate for the feature.
- Existing working template code (auth, generated API client, UI primitives,
  tests) MUST be preserved or explicitly justified before replacement;
  destructive changes require user approval.
- Every requirement MUST have an acceptance criterion; every feature MUST be
  labelled IMPLEMENTED / TESTED / PARTIALLY IMPLEMENTED / NOT IMPLEMENTED /
  NOT VERIFIED honestly. Failed or unrun tests MUST be reported as such.
- Security tests (fake-news resistance, poisoned-document resistance,
  risk-limit validation) are acceptance requirements, not optional extras.
- Secrets MUST NOT be committed; `.env` values MUST NOT be printed in logs,
  reports, or chat.

## Governance

This constitution supersedes ad-hoc preferences expressed during development;
conflicts MUST be resolved in favour of the constitution or by amending it.
Amendments require a version bump (MAJOR: principle removal/redefinition,
MINOR: new principle or materially expanded guidance, PATCH: wording fix),
an updated Sync Impact Report, and user approval before downstream specs are
revised. Compliance is checked at the plan, tasks, and quality-gate stages:
a feature violating a MUST principle MUST NOT be declared complete.

**Version**: 1.0.0 | **Ratified**: 2026-12-10 | **Last Amended**: 2026-12-10
