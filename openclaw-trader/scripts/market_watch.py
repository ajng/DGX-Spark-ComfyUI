#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"


@dataclass
class SymbolState:
    symbol: str
    role: str
    thesis: str
    price: float
    previous_close: float
    day_change_percent: float
    trigger_above: float | None
    secondary_trigger_above: float | None
    invalidation_below: float | None
    status: str
    distance_to_trigger_percent: float | None


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def fetch_quotes(symbols: list[str]) -> dict[str, dict[str, Any]]:
    normalized: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=5d"
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urlopen(request, timeout=15) as response:
                payload = json.load(response)
        except (HTTPError, URLError, TimeoutError) as exc:
            raise RuntimeError(f"quote fetch failed for {symbol}: {exc}") from exc

        results = payload.get("chart", {}).get("result") or []
        if not results:
            continue
        meta = results[0].get("meta") or {}
        normalized[symbol] = meta
    return normalized


def round2(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 2)


def pct_change(current: float, baseline: float) -> float:
    if not baseline:
        return 0.0
    return round(((current - baseline) / baseline) * 100, 2)


def distance_percent(current: float, target: float | None) -> float | None:
    if target is None or not current:
        return None
    return round(((target - current) / current) * 100, 2)


def classify(current: float, trigger: float | None, secondary: float | None, invalidation: float | None) -> str:
    if invalidation is not None and current < invalidation:
        return "invalidated"
    if secondary is not None and current >= secondary:
        return "secondary_triggered"
    if trigger is not None and current >= trigger:
        return "triggered"
    if trigger is not None and current >= trigger * 0.99:
        return "near_trigger"
    return "waiting"


def build_symbol_state(item: dict[str, Any], quote_data: dict[str, Any]) -> SymbolState:
    current = float(
        quote_data.get("regularMarketPrice")
        or quote_data.get("postMarketPrice")
        or quote_data.get("preMarketPrice")
        or 0.0
    )
    prev_close = float(
        quote_data.get("regularMarketPreviousClose")
        or quote_data.get("chartPreviousClose")
        or quote_data.get("previousClose")
        or 0.0
    )
    trigger = item.get("trigger_above")
    secondary = item.get("secondary_trigger_above")
    invalidation = item.get("invalidation_below")

    return SymbolState(
        symbol=item["symbol"],
        role=item["role"],
        thesis=item["thesis"],
        price=round(current, 2),
        previous_close=round(prev_close, 2),
        day_change_percent=pct_change(current, prev_close),
        trigger_above=trigger,
        secondary_trigger_above=secondary,
        invalidation_below=invalidation,
        status=classify(current, trigger, secondary, invalidation),
        distance_to_trigger_percent=distance_percent(current, trigger),
    )


def build_regime(states: dict[str, SymbolState], benchmarks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    qqq = benchmarks.get("QQQ", {})
    xle = benchmarks.get("XLE", {})
    xlv = benchmarks.get("XLV", {})

    qqq_change = pct_change(
        float(qqq.get("regularMarketPrice") or qqq.get("postMarketPrice") or 0.0),
        float(qqq.get("regularMarketPreviousClose") or qqq.get("chartPreviousClose") or 0.0),
    )
    xle_change = pct_change(
        float(xle.get("regularMarketPrice") or xle.get("postMarketPrice") or 0.0),
        float(xle.get("regularMarketPreviousClose") or xle.get("chartPreviousClose") or 0.0),
    )
    xlv_change = pct_change(
        float(xlv.get("regularMarketPrice") or xlv.get("postMarketPrice") or 0.0),
        float(xlv.get("regularMarketPreviousClose") or xlv.get("chartPreviousClose") or 0.0),
    )
    nvda = states.get("NVDA")
    xom = states.get("XOM")
    jpm = states.get("JPM")

    if nvda and nvda.status in {"triggered", "secondary_triggered"} and qqq_change >= 0:
        regime = "tech_rebound"
        summary = "Tech is reclaiming with NVDA confirmation."
    elif xom and xom.status in {"triggered", "secondary_triggered"} and xle_change > qqq_change:
        regime = "energy_lead"
        summary = "Energy is leading relative to tech."
    elif jpm and jpm.status == "triggered" and qqq_change <= 0:
        regime = "rates_rotation"
        summary = "Banks are acting better than rate-sensitive tech."
    elif xlv_change > 0 and qqq_change < 0:
        regime = "defensive_tape"
        summary = "Defensives are absorbing flows while tech stays soft."
    else:
        regime = "mixed"
        summary = "No clean regime yet. Favor patience."

    return {
        "regime": regime,
        "summary": summary,
        "benchmarks": {
            "QQQ_day_change_percent": qqq_change,
            "XLE_day_change_percent": xle_change,
            "XLV_day_change_percent": xlv_change,
        },
    }


def build_report(watchlist: dict[str, Any], quotes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    states: dict[str, SymbolState] = {}
    for item in watchlist["watchlist"]:
        quote_data = quotes.get(item["symbol"])
        if not quote_data:
            continue
        state = build_symbol_state(item, quote_data)
        states[state.symbol] = state

    benchmark_quotes = {symbol: quotes.get(symbol, {}) for symbol in watchlist["benchmarks"]}
    regime = build_regime(states, benchmark_quotes)

    actionable = [
        state.symbol
        for state in states.values()
        if state.status in {"triggered", "secondary_triggered", "near_trigger"}
    ]

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "source": "Yahoo Finance quote endpoint",
        "regime": regime,
        "actionable_symbols": actionable,
        "watchlist": [
            {
                "symbol": state.symbol,
                "role": state.role,
                "thesis": state.thesis,
                "price": state.price,
                "previous_close": state.previous_close,
                "day_change_percent": state.day_change_percent,
                "trigger_above": state.trigger_above,
                "secondary_trigger_above": state.secondary_trigger_above,
                "invalidation_below": state.invalidation_below,
                "status": state.status,
                "distance_to_trigger_percent": state.distance_to_trigger_percent,
            }
            for state in sorted(states.values(), key=lambda item: (item.role, item.symbol))
        ],
        "next_steps": build_next_steps(states, regime["regime"]),
    }
    return report


def build_next_steps(states: dict[str, SymbolState], regime: str) -> list[str]:
    steps: list[str] = []

    nvda = states.get("NVDA")
    xom = states.get("XOM")
    jpm = states.get("JPM")
    xlv = states.get("XLV")

    if regime == "tech_rebound" and nvda:
        steps.append("NVDA has reclaim confirmation. If the move still holds during the allowed window, consider the long setup.")
    if regime == "energy_lead" and xom:
        steps.append("Energy is leading. XOM or XLE deserve the next live check before requesting any trade.")
    if regime == "rates_rotation" and jpm:
        steps.append("JPM is confirming the firmer-rates rotation. Prefer that over forcing QQQ.")
    if regime == "defensive_tape" and xlv:
        steps.append("Defensive tape. XLV is the cleaner expression if a lower-beta trade is needed.")

    if not steps:
        steps.append("No clean setup yet. Default to patience and wait for a clearer regime.")

    steps.append("Do not request a trade unless the symbol is still confirmed inside the stated approval window.")
    return steps


def print_summary(report: dict[str, Any]) -> None:
    print("OpenClaw Market Watch")
    print(f"generated_at: {report['generated_at']}")
    print(f"regime: {report['regime']['regime']} - {report['regime']['summary']}")
    print(f"actionable_symbols: {', '.join(report['actionable_symbols']) or 'none'}")
    print()
    for item in report["watchlist"]:
        trigger = f" trigger>{item['trigger_above']}" if item["trigger_above"] is not None else ""
        print(
            f"- {item['symbol']}: ${item['price']:.2f} ({item['day_change_percent']:+.2f}%)"
            f" status={item['status']}{trigger}"
        )
    print()
    print("Next steps:")
    for step in report["next_steps"]:
        print(f"- {step}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a deterministic Stonk Quest watchlist report.")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write the JSON report to openclaw-trader/data/market_watch_report.json",
    )
    args = parser.parse_args()

    watchlist = load_json(CONFIG_DIR / "watchlist.json")
    symbols = sorted({*watchlist["benchmarks"], *(item["symbol"] for item in watchlist["watchlist"])})
    quotes = fetch_quotes(symbols)
    report = build_report(watchlist, quotes)

    if args.write:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        out_path = DATA_DIR / "market_watch_report.json"
        out_path.write_text(json.dumps(report, indent=2) + "\n")
        print_summary(report)
        print()
        print(f"wrote: {out_path}")
    else:
        print_summary(report)


if __name__ == "__main__":
    main()
