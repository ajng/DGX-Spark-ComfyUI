# Browser Watch V2 Plan

Purpose: evolve Shop Scout from page-level price checks into a stateful offer verification and workflow engine.

## Principles

- Treat commerce checks as stateful flows, not static pages.
- Separate discovery from verification.
- Treat blocked/challenged outcomes distinctly from no-deal outcomes.
- Save evidence for every alert-worthy conclusion.
- Phase the build to control usage and reduce dead-end effort.
- Prefer seeded first-party URLs over ad hoc discovery when a quick human manual check can confirm the exact live listing.
- Use Albert for low-cost manual validation steps when that is cheaper than speculative automation debugging.

## Core Entities

- SessionProfile: guest, member, employee, loyalty, card-linked, geo/store context.
- SearchContext: ZIP, store, dates, occupancy, delivery horizon, user intent constraints.
- FlowAdapter: site-specific workflow logic for a stateful commerce flow.
- OfferCandidate: normalized offer under evaluation.
- OfferComponent: base price, promo, coupon, rebate, cashback, shipping, tax, financing.
- AvailabilityState: ship-to-home, pickup, same-day, warehouse-only, in-store-only, waitlist, preorder.
- PolicySnapshot: returns, cancellation, warranty, restocking, membership requirement.
- EvidenceBundle: screenshot, HTML/state snapshot, extracted payloads, trace, structured proof.
- VerificationResult: verified, excluded, blocked, ambiguous.
- DeltaEvent: meaningful change between observations.

## Evaluation Pipeline

1. Intent capture
2. Acquisition strategy selection
3. Flow execution
4. Extraction
5. Normalization
6. Evaluation
7. Evidence capture
8. Alert/report output

## Phase Plan

### Phase 0: Spec and environment validation

Deliverables:
- Finalized architecture and storage layout
- Install strategy
- Display/debug strategy
- Phase boundaries and exit criteria

QA / smoke tests:
- Review the spec and confirm the phased scope still feels right
- Confirm preferred install path before any package changes

Exit criteria:
- We agree on the architecture and the first implementation slice

### Phase 1: Browser foundation

Deliverables:
- Playwright runtime baseline
- Browser launch wrapper
- Artifact capture baseline
- Headless run path
- Virtual-headed debug plan via xvfb

QA / smoke tests:
- Launch browser to a known public page
- Save screenshot and HTML snapshot
- Save one trace artifact

Exit criteria:
- A local scripted browser run works and artifacts are inspectable

### Phase 2: Narrow Best Buy prototype

Deliverables:
- One Best Buy flow adapter for one tracked SKU/URL
- Structured extraction of title, price, availability
- Explicit verified vs blocked vs ambiguous outcome
- Optional ZIP/store context if cheap enough in this slice
- Start from a manually verified direct Best Buy product URL when available, instead of searching inside the slice

QA / smoke tests:
- Run against the tracked SKU
- Inspect structured output and saved evidence
- Verify blocked is not mislabeled as no-deal

Exit criteria:
- One repeatable Best Buy verification run produces auditable output

### Phase 3: Engine generalization

Deliverables:
- Reusable adapter contract
- Normalized offer model
- Structured exclusions
- Delta detection baseline

QA / smoke tests:
- Re-run Best Buy through the generalized contract
- Confirm normalized output stays stable

Exit criteria:
- Best Buy still works after abstraction without major regressions

### Phase 4: Authenticated session proof

Deliverables:
- Persistent session/profile handling
- Manual login flow for one authenticated site
- Session reuse path
- Re-auth failure handling
- Explicit support for membership-gated warehouse clubs as authenticated flows

Candidates:
- SlickDeals
- Costco / Sam's Club membership flows

QA / smoke tests:
- Perform first authenticated login in debug mode
- Re-run using persisted session state
- Confirm expired or missing session produces explicit re-auth outcome

Exit criteria:
- One authenticated site can run without manual login on every check

### Phase 5: Apple migration and dual-run validation

Deliverables:
- Browser-based Apple adapter
- Temporary dual-run comparison against current deterministic checker
- Consolidation decision

QA / smoke tests:
- Compare old and new Apple outputs on the same run
- Inspect mismatches and evidence

Exit criteria:
- We decide whether to retire the old Apple path

## Cost Control Rules

- Stop after each phase unless explicitly continuing.
- End each phase with:
  - progress report
  - actual time spent
  - usage snapshot
  - smoke tests for Albert to run
  - recommendation: continue / pause / rescope
- Prefer the smallest slice that proves the architecture.
