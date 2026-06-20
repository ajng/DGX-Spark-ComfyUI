# OpenClaw Trading Architecture

## Purpose

Design a small, controlled OpenClaw-based trading system whose first real goal is modest:

- Generate enough net value to cover the cost of the machine it runs on.

This is not designed as a "fully autonomous hedge fund." It is designed as a cautious decision-support and execution system with strict boundaries, measurable performance, and an easy path to stop.

## Operating Principles

- OpenClaw is the orchestration layer, not the source of truth.
- The model may suggest trades, but deterministic code must enforce all risk and execution rules.
- Paper trading comes first.
- Human approval is required before any live order during initial rollout.
- All live trading must be bounded by broker-side limits and a kill switch outside the model.
- The system should prefer missing an opportunity over taking an uncontrolled loss.

## Non-Goals

- High-frequency trading
- Latency-sensitive market making
- Unbounded autonomous trading
- Margin or options in the first version
- Trading based purely on LLM intuition

## Success Criteria

### Primary

- Positive net return after fees, slippage, and infrastructure cost over a defined evaluation window
- Enough realized or strongly validated paper-trading expectancy to cover machine cost over time

### Secondary

- Low operational burden
- Clean audit trail for every decision
- Fast disable path when behavior degrades

## Recommended Scope: Version 1

Start with one broker, one account, one asset class, and one simple strategy family.

Recommended initial scope:

- Broker: Alpaca paper trading first, then Alpaca live if the paper results are credible
- Asset class: US equities only
- Instruments: highly liquid large-cap stocks and ETFs
- Session: regular market hours only
- Order types: marketable limit orders or plain market orders only if slippage controls are acceptable
- Positioning: long-only
- Frequency: low turnover, a handful of trades per day at most

This sharply reduces the failure surface.

### Preferred V1 Operating Mode

For Albert's current setup, prefer:

- analysis and order-sheet generation by the system
- manual execution in Robinhood
- no live broker automation in V1

Why:

- avoids immediate broker migration
- avoids API automation risk
- works with the existing play portfolio
- preserves human discretion at execution time
- lets the system prove signal quality before account plumbing changes

Important:

- manual execution in Robinhood is still live trading, not paper trading
- it should be treated as a controlled live-execution mode with human approval on every trade

## System Goals

The system should do four things well:

1. Gather market and account context
2. Produce structured trade proposals
3. Apply deterministic risk checks
4. Execute only valid, authorized orders

## High-Level Architecture

### 1. Data Ingestion Layer

Purpose:

- Pull market data, account state, positions, orders, and optional news

Inputs:

- Broker market data API
- Broker account API
- Optional external news or event feed
- Local strategy configuration

Outputs:

- Normalized snapshots:
  - quotes
  - bars
  - positions
  - buying power
  - open orders
  - recent fills
  - trading calendar status

Rules:

- Normalize all symbols and timestamps
- Mark data freshness
- Reject stale snapshots for live decisions
- Adjust for or explicitly account for corporate actions such as splits, dividends, and ticker changes
- Keep all internal timestamps in UTC and translate to market-local time only for session checks and human-facing reports
- Treat Daylight Saving Time transitions as a specific test case for market-hours logic and stale-data checks

### 2. Strategy Engine

Purpose:

- Convert normalized state into candidate trade ideas

Recommended design:

- Use deterministic strategy code for signal generation
- Optionally use OpenClaw to summarize context, news, or anomalies
- Require structured output rather than freeform prose

Example signal sources:

- Trend following on daily and intraday bars
- Mean reversion on liquid ETFs
- Earnings/news avoidance filters
- Volatility regime filters

Important:

- The LLM should not directly decide size, limit price, and order semantics without code validation.

### 3. Proposal Generator

Purpose:

- Turn candidate signals into machine-checkable trade proposals

Required output schema:

```json
{
  "proposal_id": "uuid",
  "timestamp": "ISO-8601",
  "symbol": "SPY",
  "side": "buy",
  "thesis": "short reason",
  "strategy_name": "v1_trend_pullback",
  "entry_type": "market",
  "quantity": 5,
  "notional_usd": 2500,
  "expected_holding_period": "swing_1d_5d",
  "confidence": 0.62,
  "data_snapshot_id": "snapshot-123",
  "risks": [
    "broad market reversal",
    "news gap risk"
  ]
}
```

The proposal may be influenced by OpenClaw, but the schema must be validated in code.

### 4. Risk Engine

Purpose:

- Decide whether a proposal is allowed

This layer must be fully deterministic.

Checks should include:

- Symbol allowlist
- Market-hours check
- Max position size by symbol
- Max gross exposure
- Max daily new risk
- Max daily loss
- No duplicate active order for same thesis
- Cooldown after stop-out or failed order
- No trading on stale data
- No trading during system degradation
- No trading when connectivity or broker status is uncertain

Output:

```json
{
  "proposal_id": "uuid",
  "decision": "approved",
  "reasons": [],
  "limits_applied": {
    "max_notional_usd": 2500,
    "max_qty": 5
  }
}
```

If any check fails, the result must be `rejected` with explicit reasons.

### 5. Approval Gate

Purpose:

- Separate analysis from money movement

Modes:

- `research_only`: no orders, just ideas and metrics
- `paper_auto`: paper orders allowed automatically after risk approval
- `live_manual`: live orders require human approval
- `live_guarded_auto`: only consider after long successful operation, and only with tight caps

Recommended initial mode progression:

- `research_only` -> `paper_auto` -> `live_manual`

Human approval message should include:

- symbol
- side
- size
- strategy
- reason
- stop/cancel conditions
- current daily PnL and exposure

### 6. Execution Engine

Purpose:

- Send approved orders to the broker safely

Requirements:

- Idempotency key per proposal
- Confirm market is open
- Confirm account is tradable
- Recheck buying power
- Submit order
- Confirm broker acknowledgement
- Record order id and timestamps

Safety controls:

- Never retry blindly after timeout
- Reconcile before resubmitting
- If broker state is ambiguous, halt and alert
- Trip a circuit breaker after repeated timeouts, 5xx responses, or ambiguous broker state
- Require manual reset after a circuit breaker event before automated flows resume

### 7. Reconciliation and Monitoring

Purpose:

- Track what actually happened

Responsibilities:

- Poll open orders and fills
- Update realized and unrealized PnL
- Detect stuck, rejected, partial, or duplicated orders
- Compare intended state vs actual account state
- Produce daily summary

Alerts:

- Order rejected
- Duplicate exposure risk
- Daily loss threshold hit
- Broker/API outage
- Stale data
- Strategy drift or abnormal trade frequency
- Circuit breaker tripped
- Database lock or storage degradation

Alert routing:

- Keep critical system alerts separate from routine market summaries and trade proposals
- Use a dedicated high-signal alert path for trading halts, broker failures, and risk-system failures

### 8. Audit Log and Storage

Store every step in append-only logs or database tables.

Minimum records:

- market snapshot id
- signal inputs
- proposal payload
- risk decision
- approval event
- broker request
- broker response
- fill events
- reconciliation result
- daily metrics

Recommended storage:

- SQLite or Postgres

Recommended first version:

- SQLite is enough if the system is single-host and low frequency

SQLite operating notes:

- Enable WAL mode immediately
- Keep write transactions short
- Expect eventual migration to Postgres if overlapping jobs or write volume grow materially

## OpenClaw’s Role

OpenClaw should be used for:

- Orchestrating scheduled workflows
- Summarizing news and context
- Explaining why a deterministic strategy fired
- Sending approval requests and daily reports
- Investigating anomalies

OpenClaw should not be trusted to:

- Enforce final risk boundaries
- Maintain the canonical account state
- Freestyle broker calls without a narrow tool contract
- Invent order parameters outside an approved schema

## Suggested Component Layout

```text
openclaw-trader/
  config/
    base.yaml
    symbols.yaml
    risk.yaml
  data/
    trader.db
  services/
    market_data.py
    broker_api.py
    strategy_engine.py
    proposal_engine.py
    risk_engine.py
    execution_engine.py
    reconciliation.py
    reporting.py
  schemas/
    proposal.schema.json
    risk_decision.schema.json
  prompts/
    summarize_market.md
    explain_trade.md
  openclaw/
    agent_workflows.md
    cron_jobs.md
  tests/
```

## Workflow Design

### Research Loop

Schedule:

- Every 5 to 15 minutes during market hours

Flow:

1. Pull market/account snapshot
2. Run deterministic strategies
3. Generate structured proposals
4. Score and filter proposals
5. Save proposals
6. Send summary to OpenClaw

### Manual Execution Loop

This is the default controlled live-execution loop.

Flow:

1. Select eligible proposal
2. Run risk engine
3. Convert approved proposal into a human-readable order sheet
4. Send the sheet for manual execution in Robinhood
5. Record whether the trade was accepted, modified, or skipped
6. Record actual fill details entered by the human
7. Reconcile proposed trade vs actual result

Recommended order-sheet fields:

- timestamp
- symbol
- side
- size in dollars by default
- optional share quantity
- preferred order type
- limit guidance if relevant
- thesis
- valid-until time
- do-not-take-if conditions
- exit or review guidance
- priority or confidence

For Robinhood compatibility:

- prefer dollar-based sizing while fractional shares still exist
- avoid instructions that require exact share counts unless the position is already whole-share only

### Paper Execution Loop

Flow:

1. Select eligible proposal
2. Run risk engine
3. Submit paper order
4. Reconcile fills
5. Track PnL and error rates

### Live Approval Loop

Flow:

1. Select eligible proposal
2. Run risk engine
3. Send approval request
4. Wait for explicit human approval
5. Revalidate state immediately before submission
6. Submit live order
7. Reconcile

## Risk Controls

These should exist outside the model prompt.

### Account-Level Controls

- Max daily loss in dollars
- Max daily loss as percent of account
- Max gross exposure
- Max concurrent positions
- Max orders per day
- Trading hours restrictions

### Position-Level Controls

- Max notional per trade
- Max percent of ADV proxy if relevant
- Max position percent of account
- Allowed symbols only
- No penny stocks
- No earnings-day entries in V1

### System-Level Controls

- Kill switch file or flag
- Broker health check
- Data freshness threshold
- Mandatory reconciliation before restart recovery
- Disable trading after repeated API errors
- Circuit breaker for repeated broker or data-provider failures
- Manual reset requirement after a circuit-breaker trip
- UTC-only internal clock handling

Kill switch implementation:

- Use a literal filesystem sentinel such as `HALT`
- Check for the sentinel at the very start of every script, cron pulse, and execution path before any market-data pull, broker call, or order generation
- If present, exit immediately and emit a high-signal alert that the system is halted
- Prefer this simple file-based stop mechanism over infrastructure teardown for emergency stops

## Strategy Design Guidance

The first strategy should be boring.

Recommended properties:

- Explainable
- Sparse trades
- Liquid instruments
- Low parameter count
- Easy to backtest honestly

Good first candidates:

- Daily trend filter plus intraday pullback entry on SPY/QQQ/IWM
- Mean reversion on broad ETFs with strict volatility filter
- End-of-day rebalance on a tiny universe

Avoid at first:

- Options
- Microcaps
- Overnight news gambling
- Multi-leg orders
- Cross-broker arbitrage
- Anything requiring sub-second timing

## Cost and ROI Framing

Since the target is "pay for the computer," define this explicitly.

Example:

- Machine cost: $2,000
- Target recovery window: 12 months
- Monthly target net profit: about $167

For Albert's current planning target, use:

- Machine cost: $3,000
- Target basis: after tax, after fees, after slippage, after infra costs
- Stretch recovery window: 12 months
- More forgiving recovery window: 24 to 36 months

This is a useful framing because it forces realism:

- The strategy must outperform fees and slippage
- The account must be large enough for the target to be plausible
- Position sizing must still stay conservative

Important constraint:

- If the account is too small, expected edge may not be enough to overcome friction.

### Payback Scenarios

These scenarios assume the target is a true net $3,000 after tax and all costs.

Approximate time to recover $3,000:

| Starting Capital | 5% Net/Year | 7.5% Net/Year | 10% Net/Year |
| --- | --- | --- | --- |
| $10,000 | 6.0 years | 4.0 years | 3.0 years |
| $25,000 | 2.4 years | 1.6 years | 1.2 years |
| $40,000 | 1.5 years | 1.0 year | 0.75 years |
| $60,000 | 1.0 year | 0.67 years | 0.5 years |

Interpretation:

- Below $10,000, this is mostly a learning and validation account, not a serious payback vehicle.
- Around $25,000, a 12-month payback requires unusually strong net performance.
- Around $40,000, a 12-month payback becomes plausible if the system can truly deliver about 7.5% net after tax and friction.
- Around $60,000, the target is more forgiving, but the strategy still needs to be real.

Why the capital number feels high:

- The target is after tax, not pre-tax.
- Small accounts suffer more from friction and under-diversification.
- Conservative risk limits cap how hard the system can press an edge.
- The early months are likely to be paper trading or tiny live sizing, which delays the payback clock.

Practical takeaway:

- If the goal is to recover $3,000 within about a year, plan around something like $40,000 plus a strategy that proves itself.
- If the starting capital is much smaller, the goal should shift from "pay back the computer quickly" to "prove positive expectancy safely."

### ROI Accounting Rule

Use the "better" definition of success:

- success is based on cumulative realized net trading profit
- unrealized gains do not count
- profit should be measured after estimated taxes, fees, slippage, and infra costs

Operational rule:

- when cumulative realized net profit exceeds $3,000, the machine is economically paid back
- withdrawing the cash is optional and is not required for this project definition

## Recommended Rollout Plan

### Phase 0: Offline Research

- Choose one strategy
- Backtest with realistic slippage assumptions
- Define risk limits
- Define success and stop conditions

Deliverables:

- strategy spec
- backtest report
- risk config

### Phase 1: Research-Only Agent

- OpenClaw monitors market state
- Produces proposals, order sheets, and daily summaries
- No order placement

Exit criteria:

- Stable operation for 2 to 4 weeks
- Proposal quality is coherent
- No major logging or state bugs

### Phase 2: Paper Trading

- Auto-submit to paper broker
- Reconcile all fills
- Measure expectancy and operational failures

Exit criteria:

- At least 50 to 100 paper trades, depending on frequency
- Positive expectancy after modeled costs
- No unresolved order-state ambiguity

### Phase 3: Tiny Live Trading with Manual Execution

- Human manually enters approved trades in Robinhood or another live broker
- Very small notional
- Every trade is explicitly reviewed
- Daily hard stop and kill switch enabled
- Proposal vs actual fill differences are logged

Exit criteria:

- Clean ops for at least 1 to 3 months
- Strategy behaves similarly to paper results
- Emotional and operational burden remains acceptable

### Phase 4: Tiny Live Trading with API Approval Gate

- Very small notional
- Human approves every order
- Daily hard stop and kill switch enabled

Exit criteria:

- Clean ops for at least 1 to 3 months
- Strategy behaves similarly to paper results
- Emotional and operational burden remains acceptable

### Phase 5: Conditional Guarded Automation

- Only if earlier phases are genuinely successful
- Keep very tight account and risk caps
- Continue daily review

### Fractional Share Exit and Alpaca Migration Path

If the long-term goal is to move to Alpaca, plan to phase out fractional shares before migration.

Recommended path:

1. Stop opening new fractional positions once the workflow is established.
2. Prefer whole-share sizing for any new positions that are intended to become part of the future automated universe.
3. Let existing fractional positions naturally reduce through exits or rebalance them deliberately over time.
4. Keep the manual order-sheet workflow in Robinhood while the portfolio transitions toward mostly whole-share holdings.
5. When the trade universe and account structure are clean enough, open Alpaca separately.
6. Start with paper trading in Alpaca before any live funding.
7. If moving assets later, transfer only the positions that make sense and expect fractional leftovers to require cleanup.

Practical rule:

- do not force a full broker migration just to start the project
- clean up the portfolio structure first, then move if the strategy proves worth it

## Failure Modes to Design For

- Hallucinated symbol or invalid ticker
- Wrong share quantity due to unit mismatch
- Duplicate orders after network retry
- Trading on stale or partial data
- Buying power changed between proposal and execution
- News event invalidated setup after proposal generation
- OpenClaw summary sounds convincing while underlying signal is weak
- Silent broker rejection
- Clock/timezone errors around market hours

Each of these needs a specific code-level control, not a prompt warning.

## Approval Message Template

```text
Trade proposal ready

Symbol: SPY
Side: BUY
Qty: 5
Estimated notional: $2,500
Strategy: v1_trend_pullback
Reason: Daily uptrend, intraday pullback to support, volatility within limit
Current exposure: $4,000 gross
Daily PnL: +$38
Risk checks: passed

Reply APPROVE to place live order.
Reply REJECT to skip.
```

## Suggested OpenClaw Jobs

### Cron 1: Market Research Pulse

- Runs every 5 to 15 minutes during market hours
- Pulls data
- Generates proposals
- Writes logs
- Sends summary only when there is a candidate or anomaly

### Cron 2: Reconciliation Pulse

- Runs every 1 to 5 minutes when there are open orders or positions
- Refreshes order state and fills
- Detects mismatches
- Must respect broker and data-provider rate limits with bounded polling and backoff

### Cron 3: End-of-Day Report

- Summarizes proposals, orders, fills, PnL, and failures

### Cron 4: Health Monitor

- Checks broker connectivity, data freshness, and kill-switch status
- Detects circuit-breaker state and storage-health issues

Scheduler recommendation:

- Use local or host-level scheduling for the primary trading loop so execution stays close to state, secrets, and the local database
- CI/CD schedulers can be useful for secondary jobs such as nightly reports, backtests, or config validation
- Do not use a cloud CI scheduler as the primary execution path for intraday trading logic

## Security and Compliance Notes

- Store API keys outside prompts and outside general logs
- Keep broker credentials scoped as narrowly as possible
- If the broker supports reduced-permission keys, use them
- Treat this as taxable activity with full recordkeeping
- Confirm whether any local legal or compliance constraints apply before going live

## Implementation Recommendation

Use a hybrid system:

- Python service for data, strategy logic, risk checks, execution, and persistence
- OpenClaw for orchestration, review, summaries, and approval messaging

This split is better than putting everything inside the agent because:

- deterministic code handles money movement
- testing is easier
- logs are clearer
- risk controls are auditable

## Minimum Viable Build

The smallest version worth building:

1. Pull broker account and market data
2. Run one simple strategy on 3 to 10 symbols
3. Save proposals to SQLite
4. Run risk validation
5. Submit paper trades automatically
6. Reconcile and report daily

Only after that works should live approval be added.

## Default Decisions

Unless later changed, use these defaults:

- Broker: Alpaca
- Environment: paper first
- Instruments: SPY, QQQ, IWM, a small liquid ETF/large-cap universe
- Trading: long-only
- Orders: simple only
- Approval: mandatory for live
- Storage: SQLite
- Language: Python
- Orchestration: OpenClaw cron + messaging

## Open Questions for Later Setup

- Which broker is preferred for the live account?
- What account size will be used?
- What machine cost should the ROI target cover?
- Which strategy family should be first?
- Is overnight holding allowed?
- Should the system trade only ETFs or also single names?

## Recommendation

If the target is "make back the cost of the computer," the right build is not an autonomous trading personality. It is a constrained trading appliance:

- deterministic strategy core
- deterministic risk engine
- OpenClaw as operator and analyst
- paper results before live money
- live trading only with explicit guardrails

That is the highest-probability path to something real instead of something flashy.
