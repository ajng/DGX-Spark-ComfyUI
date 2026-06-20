#!/usr/bin/env python3

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def percent(value: float, total: float) -> float:
    return round((value / total) * 100, 2) if total else 0.0


def build_report(portfolio: dict, rules: dict) -> dict:
    total = portfolio["portfolio_total_usd"]
    buying_power = portfolio["buying_power_usd"]
    max_single = rules["max_single_stock_percent"]
    min_keep = rules["min_keep_position_percent"]
    manual_review = set(rules["manual_review_symbols"])
    core_symbols = set(rules["core_symbols"])

    holdings = []
    micro_positions = []
    oversized_single_names = []
    core_total = 0.0

    for raw in sorted(portfolio["holdings"], key=lambda item: item["value_usd"], reverse=True):
        weight = percent(raw["value_usd"], total)
        position = {
            "symbol": raw["symbol"],
            "asset_type": raw["asset_type"],
            "value_usd": round(raw["value_usd"], 2),
            "weight_percent": weight,
        }
        if raw.get("note"):
            position["note"] = raw["note"]

        holdings.append(position)

        if raw["symbol"] in core_symbols:
            core_total += raw["value_usd"]

        if weight < min_keep:
            micro_positions.append(position)

        if raw["asset_type"] == "stock" and weight > max_single:
            oversized_single_names.append(position)

    cash_percent = percent(buying_power, total)
    target_floor = rules["target_cash_floor_percent"]
    target_ceiling = rules["target_cash_ceiling_percent"]

    report = {
        "as_of": portfolio["as_of"],
        "portfolio_total_usd": round(total, 2),
        "buying_power_usd": round(buying_power, 2),
        "cash_percent": cash_percent,
        "core_total_usd": round(core_total, 2),
        "core_weight_percent": percent(core_total, total),
        "preferred_build_symbol": rules["preferred_build_symbol"],
        "cash_status": {
            "target_floor_percent": target_floor,
            "target_ceiling_percent": target_ceiling,
            "within_range": target_floor <= cash_percent <= target_ceiling,
        },
        "oversized_single_names": oversized_single_names,
        "micro_positions": micro_positions,
        "manual_review_positions": [p for p in holdings if p["symbol"] in manual_review],
        "holdings": holdings,
        "next_actions": [
            "Use the current baseline as the starting post-screenshot state until fills are confirmed.",
            "Trim oversized single-name exposure before adding new non-core positions.",
            f"Prefer building {rules['preferred_build_symbol']} over adding new fragmented positions.",
            "Verify manual-review symbols before any automated symbol handling is introduced.",
        ],
    }
    return report


def print_summary(report: dict) -> None:
    print("OpenClaw Trader Report")
    print(f"as_of: {report['as_of']}")
    print(f"portfolio_total_usd: ${report['portfolio_total_usd']:.2f}")
    print(f"buying_power_usd: ${report['buying_power_usd']:.2f}")
    print(f"cash_percent: {report['cash_percent']:.2f}%")
    print(f"core_weight_percent: {report['core_weight_percent']:.2f}%")
    print(f"preferred_build_symbol: {report['preferred_build_symbol']}")
    print()

    print("Oversized single names:")
    if report["oversized_single_names"]:
        for item in report["oversized_single_names"]:
            print(f"- {item['symbol']}: ${item['value_usd']:.2f} ({item['weight_percent']:.2f}%)")
    else:
        print("- none")
    print()

    print("Micro positions:")
    if report["micro_positions"]:
        for item in report["micro_positions"]:
            print(f"- {item['symbol']}: ${item['value_usd']:.2f} ({item['weight_percent']:.2f}%)")
    else:
        print("- none")
    print()

    print("Manual review symbols:")
    if report["manual_review_positions"]:
        for item in report["manual_review_positions"]:
            note = f" - {item['note']}" if item.get("note") else ""
            print(f"- {item['symbol']}: ${item['value_usd']:.2f} ({item['weight_percent']:.2f}%){note}")
    else:
        print("- none")
    print()

    print("Next actions:")
    for action in report["next_actions"]:
        print(f"- {action}")


def main() -> None:
    portfolio = load_json(CONFIG_DIR / "portfolio_baseline.json")
    rules = load_json(CONFIG_DIR / "risk_rules.json")
    report = build_report(portfolio, rules)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DATA_DIR / "latest_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n")
    print_summary(report)
    print()
    print(f"wrote: {out_path}")


if __name__ == "__main__":
    main()
