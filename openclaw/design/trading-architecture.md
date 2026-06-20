---
type: Playbook
title: OpenClaw Trading Architecture
description: Controlled OpenClaw trading system with deterministic risk checks and human approval gates.
tags:
  - openclaw
  - trading
  - risk
  - architecture
timestamp: 2026-06-18T00:12:50Z
---

# Purpose

Design a small, controlled OpenClaw-based trading system whose first real goal is modest: generate enough net value to cover the cost of the machine it runs on.

This is not a fully autonomous hedge fund. It is a cautious decision-support and execution system with strict boundaries, measurable performance, and an easy path to stop.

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

## Recommended Scope: Version 1

Start with one broker, one account, one asset class, and one simple strategy family.

Recommended initial scope:

- Broker: Alpaca paper trading first, then Alpaca live if paper results are credible
- Asset class: US equities only
- Instruments: highly liquid large-cap stocks and ETFs
- Session: regular market hours only
- Order types: marketable limit orders or plain market orders only if slippage controls are acceptable
- Positioning: long-only
- Frequency: low turnover, a handful of trades per day at most

## System Goals

The system should do four things well:

1. Gather market and account context
2. Produce structured trade proposals
3. Apply deterministic risk checks
4. Execute only valid, authorized orders

## Risk Engine

The risk layer must be fully deterministic.

Checks should include:

- Symbol allowlist
- Market-hours check
- Max position size by symbol
- Max gross exposure
- Max daily new risk
- Max daily loss
- No duplicate active order for the same thesis
- Cooldown after stop-out or failed order
- No trading on stale data
- No trading during system degradation
- No trading when connectivity or broker status is uncertain

If any check fails, the result must be rejected with explicit reasons.

## Approval Gate

Keep analysis separate from money movement.

- Analysis produces a proposal.
- Risk control approves or rejects.
- Human review authorizes live execution.
- Execution does only the minimum required work.

## Citations

[1] [OpenClaw Workspace Organization](../notes/workspace-organization.md)
