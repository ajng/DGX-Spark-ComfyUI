# OpenClaw Trader

Minimal deterministic tracker for the trading workflow.

Current scope:

- store the portfolio baseline
- store explicit risk rules
- generate a local portfolio state report
- flag micro-positions, oversized single names, and cash status
- generate a deterministic market-watch report for Stonk Quest setups

This is intentionally small. It is the first slice of the research-only system,
not broker automation.

## Files

- `config/portfolio_baseline.json` - current holdings snapshot
- `config/risk_rules.json` - deterministic portfolio guardrails
- `config/watchlist.json` - named setups and trigger levels
- `scripts/portfolio_tracker.py` - local report generator
- `scripts/market_watch.py` - quote-based watchlist monitor
- `data/latest_report.json` - generated tracker output

## Run

```bash
python3 openclaw-trader/scripts/portfolio_tracker.py
python3 openclaw-trader/scripts/market_watch.py --write
```
