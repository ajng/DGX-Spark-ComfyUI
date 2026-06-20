#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from html import unescape
from typing import Any
from urllib.parse import urlparse


USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
DETERMINISTIC_SKIP_REASONS = {
    "B&H": "known_bot_gated_source",
    "Best Buy": "known_timeout_or_bot_gate",
    "Slickdeals": "known_bot_gated_search_results",
}


@dataclass
class FetchResult:
    url: str
    final_url: str | None
    status_code: int | None
    ok: bool
    body: str
    error: str | None = None


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def parse_watch_urls(text: str) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    section = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("### "):
            section = line[4:].strip()
            continue
        match = re.match(r"-\s+(.*?):\s+(https?://\S+)", line)
        if not match:
            continue
        label, url = match.groups()
        items.append({"section": section, "label": label.strip(), "url": url.strip()})
    return items


def fetch(url: str, timeout: int = 8) -> FetchResult:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            body = response.read().decode(charset, "ignore")
            return FetchResult(
                url=url,
                final_url=response.geturl(),
                status_code=getattr(response, "status", 200),
                ok=True,
                body=body,
            )
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "ignore")
        except Exception:
            pass
        return FetchResult(
            url=url,
            final_url=e.geturl(),
            status_code=e.code,
            ok=False,
            body=body,
            error=f"HTTP {e.code}",
        )
    except Exception as e:
        return FetchResult(
            url=url,
            final_url=None,
            status_code=None,
            ok=False,
            body="",
            error=str(e),
        )


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(value or "")).strip()


def seller_from_url(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if "apple.com" in host:
        return "Apple"
    if "bhphotovideo.com" in host:
        return "B&H"
    if "bestbuy.com" in host:
        return "Best Buy"
    if "slickdeals.net" in host:
        return "Slickdeals"
    return host


def extract_title(html: str) -> str | None:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.I | re.S)
    return clean_text(match.group(1)) if match else None


def flatten_jsonld(data: Any) -> list[Any]:
    out: list[Any] = []
    if isinstance(data, list):
        for item in data:
            out.extend(flatten_jsonld(item))
    elif isinstance(data, dict):
        out.append(data)
        if "@graph" in data:
            out.extend(flatten_jsonld(data["@graph"]))
    return out


def extract_jsonld_products(html: str) -> list[dict[str, Any]]:
    products: list[dict[str, Any]] = []
    for raw in re.findall(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, flags=re.I | re.S):
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        for item in flatten_jsonld(data):
            if isinstance(item, dict) and item.get("@type") == "Product":
                products.append(item)
    return products


def parse_price(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"([0-9][0-9,]*(?:\.[0-9]{2})?)", value)
        if match:
            return float(match.group(1).replace(",", ""))
    return None


def first_offer(product: dict[str, Any]) -> dict[str, Any] | None:
    offers = product.get("offers")
    if isinstance(offers, list) and offers:
        for offer in offers:
            if isinstance(offer, dict):
                return offer
    if isinstance(offers, dict):
        return offers
    return None


def parse_int(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text, flags=re.I)
    return int(match.group(1)) if match else None


def parse_last_int(pattern: str, text: str) -> int | None:
    matches = re.findall(pattern, text, flags=re.I)
    return int(matches[-1]) if matches else None


def parse_storage_gb(text: str) -> int | None:
    tb_match = re.search(r"(\d+(?:\.\d+)?)\s*TB\s+(?:SSD|storage)", text, flags=re.I)
    if tb_match:
        return int(float(tb_match.group(1)) * 1024)
    gb_match = re.search(r"(\d+)\s*GB\s+(?:SSD|storage)", text, flags=re.I)
    if gb_match:
        return int(gb_match.group(1))
    return None


def normalize_candidate(
    *,
    name: str,
    description: str,
    url: str,
    seller: str,
    source_label: str,
    source_section: str,
    price_usd: float | None,
    condition: str,
    return_days: int | None,
) -> dict[str, Any]:
    text = clean_text(" ".join([name, description]))
    lower = text.lower()

    if "mac mini" in lower:
        family = "mac_mini"
    elif "mac studio" in lower:
        family = "mac_studio"
    elif "macbook" in lower or "imac" in lower or "mac pro" in lower:
        family = "other_mac"
    else:
        family = "unknown"

    chip = None
    for pattern in ["m5", "m4 max", "m4 pro", "m3 ultra", "m2 ultra", "m2", "m1"]:
        if pattern in lower:
            chip = pattern.replace(" ", "_")
            break

    cpu_cores = parse_last_int(r"(\d+)[\-\u2010-\u2015 ]*core cpu", text)
    gpu_cores = parse_last_int(r"(\d+)[\-\u2010-\u2015 ]*core gpu", text)
    # Require a non-digit boundary before the memory figure so concatenated
    # strings like "October 202424GB unified memory" do not parse as 424GB.
    memory_gb = parse_last_int(r"(?:^|[^\d])(\d{2,3})\s*GB unified memory", text) or parse_last_int(
        r"(?:^|[^\d])(\d{2,3})\s*GB memory", text
    )
    storage_gb = parse_storage_gb(text)

    target_bucket = None
    exclusion_reason = None
    if family not in {"mac_mini", "mac_studio"}:
        exclusion_reason = "non_target_family"
    elif memory_gb and memory_gb > 128:
        exclusion_reason = "above_budget_memory"
    elif chip in {"m1", "m2"}:
        exclusion_reason = "older_generation"
    elif chip == "m3_ultra":
        exclusion_reason = "ultra_out_of_scope"
    elif family == "mac_mini" and memory_gb in {16, 24}:
        exclusion_reason = "low_memory"
    elif family == "mac_mini" and memory_gb == 48 and storage_gb in {512, 1024} and chip in {"m4_pro", "m5"}:
        target_bucket = "mini_48"
    elif family == "mac_studio" and chip == "m4_max" and cpu_cores == 16 and gpu_cores == 40 and memory_gb == 64 and storage_gb in {512, 1024}:
        target_bucket = "studio_64"
    elif family == "mac_studio" and chip == "m4_max" and cpu_cores == 16 and gpu_cores == 40 and memory_gb == 128 and storage_gb in {512, 1024}:
        target_bucket = "studio_128"
    elif family in {"mac_mini", "mac_studio"}:
        exclusion_reason = "non_target_config"

    return {
        "name": name,
        "description": description,
        "url": url,
        "seller": seller,
        "sourceLabel": source_label,
        "sourceSection": source_section,
        "condition": condition,
        "priceUsd": price_usd,
        "returnDays": return_days,
        "family": family,
        "chip": chip,
        "cpuCores": cpu_cores,
        "gpuCores": gpu_cores,
        "memoryGb": memory_gb,
        "storageGb": storage_gb,
        "targetBucket": target_bucket,
        "excluded": exclusion_reason is not None,
        "exclusionReason": exclusion_reason,
        "reviewNeeded": target_bucket is not None or exclusion_reason is None,
    }


def parse_apple_products(html: str, url: str, source_label: str, source_section: str) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for product in extract_jsonld_products(html):
        offer = first_offer(product)
        condition = "new"
        if "Refurbished" in str(product.get("name", "")):
            condition = "refurbished"
        if offer and "itemCondition" in offer and "RefurbishedCondition" in str(offer.get("itemCondition")):
            condition = "refurbished"
        return_days = None
        if offer and isinstance(offer.get("hasMerchantReturnPolicy"), dict):
            try:
                return_days = int(offer["hasMerchantReturnPolicy"].get("merchantReturnDays"))
            except Exception:
                return_days = None
        candidate = normalize_candidate(
            name=clean_text(str(product.get("name", ""))),
            description=clean_text(str(product.get("description", ""))),
            url=str(product.get("url") or url),
            seller="Apple",
            source_label=source_label,
            source_section=source_section,
            price_usd=parse_price(offer.get("price") if offer else None),
            condition=condition,
            return_days=return_days,
        )
        availability_text = ""
        if product.get("offers"):
            availability_text = json.dumps(product.get("offers"), ensure_ascii=False)
        full_text = clean_text(" ".join([candidate["name"], candidate["description"], availability_text, html]))
        out_of_stock = bool(re.search(r"\bout of stock\b|\bcurrently unavailable\b|\btemporarily unavailable\b", full_text, flags=re.I))
        candidate["inStock"] = not out_of_stock
        candidate["availabilityNote"] = "out_of_stock" if out_of_stock else "in_stock_or_unspecified"
        if out_of_stock:
            candidate["excluded"] = True
            candidate["exclusionReason"] = "out_of_stock"
            candidate["reviewNeeded"] = False
        if candidate["family"] in {"mac_mini", "mac_studio"} or candidate["targetBucket"] is not None:
            candidates.append(candidate)
    return dedupe_candidates(candidates)


def dedupe_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, float | None]] = set()
    out: list[dict[str, Any]] = []
    for candidate in candidates:
        key = (candidate["url"], candidate["priceUsd"])
        if key in seen:
            continue
        seen.add(key)
        out.append(candidate)
    return out


def parse_generic_page(html: str, url: str, label: str, section: str) -> list[dict[str, Any]]:
    title = extract_title(html) or label
    price_match = re.search(r"""["']price["']\s*[:=]\s*["']?([0-9][0-9,]*(?:\.[0-9]{2})?)""", html, flags=re.I)
    if not price_match:
        price_match = re.search(r"\$([0-9][0-9,]+(?:\.[0-9]{2})?)", html)
    price = parse_price(price_match.group(1)) if price_match else None
    condition = "open_box" if re.search(r"open\s*box", html, flags=re.I) else "new"
    text_bits = []
    for pat in [
        r"M4 Pro",
        r"M4 Max",
        r"M5",
        r"Mac mini",
        r"Mac Studio",
        r"16[- ]core CPU",
        r"40[- ]core GPU",
        r"48GB",
        r"64GB",
        r"128GB",
        r"512GB",
        r"1TB",
    ]:
        found = re.search(pat, html, flags=re.I)
        if found:
            text_bits.append(found.group(0))
    description = " ".join(text_bits)
    candidate = normalize_candidate(
        name=title,
        description=description,
        url=url,
        seller=seller_from_url(url),
        source_label=label,
        source_section=section,
        price_usd=price,
        condition=condition,
        return_days=None,
    )
    out_of_stock = bool(re.search(r"\bout of stock\b|\bcurrently unavailable\b|\btemporarily unavailable\b", html, flags=re.I))
    candidate["inStock"] = not out_of_stock
    candidate["availabilityNote"] = "out_of_stock" if out_of_stock else "in_stock_or_unspecified"
    if out_of_stock:
        candidate["excluded"] = True
        candidate["exclusionReason"] = "out_of_stock"
        candidate["reviewNeeded"] = False
    return [candidate]


def build_check(item: dict[str, str], response: FetchResult) -> dict[str, Any]:
    title = extract_title(response.body) if response.body else None
    blocked = False
    notes: list[str] = []
    if not response.ok and response.status_code in {403, 429}:
        blocked = True
        notes.append("likely_bot_gated")
    if response.ok and re.search(r"(captcha|access denied|bot verification)", response.body, flags=re.I):
        blocked = True
        notes.append("page_contains_bot_gate_markers")
    return {
        "section": item["section"],
        "label": item["label"],
        "url": item["url"],
        "seller": seller_from_url(item["url"]),
        "ok": response.ok,
        "statusCode": response.status_code,
        "finalUrl": response.final_url,
        "title": title,
        "blocked": blocked,
        "error": response.error,
        "notes": notes,
    }


def build_skipped_check(item: dict[str, str], reason: str) -> dict[str, Any]:
    seller = seller_from_url(item["url"])
    return {
        "section": item["section"],
        "label": item["label"],
        "url": item["url"],
        "seller": seller,
        "ok": False,
        "statusCode": None,
        "finalUrl": item["url"],
        "title": None,
        "blocked": True,
        "skipped": True,
        "error": f"deterministic_fetch_skipped: {reason}",
        "notes": [reason, "use_llm_or_manual_followup_if_needed"],
    }


def deterministic_skip_reason(item: dict[str, str]) -> str | None:
    seller = seller_from_url(item["url"])
    return DETERMINISTIC_SKIP_REASONS.get(seller)


def summarize(checks: list[dict[str, Any]], candidates: list[dict[str, Any]]) -> dict[str, Any]:
    target_candidates = [c for c in candidates if c["targetBucket"] is not None and not c["excluded"]]
    blocked = [c for c in checks if c["blocked"]]
    skipped = [c for c in checks if c.get("skipped")]
    return {
        "checksRun": len(checks),
        "candidateCount": len(candidates),
        "targetCandidateCount": len(target_candidates),
        "blockedSources": [f'{c["seller"]}: {c["label"]}' for c in blocked],
        "skippedSources": [f'{c["seller"]}: {c["label"]}' for c in skipped],
        "needsLlmReview": any(c["targetBucket"] is not None for c in candidates) or bool(blocked),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic checker for the Mac local-AI watch.")
    parser.add_argument(
        "--watch-file",
        default="/home/albert/.openclaw/workspace/shopping/mac-local-ai-watch.md",
        help="Path to the watch markdown file.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output.",
    )
    args = parser.parse_args()

    watch_text = read_text(args.watch_file)
    url_items = parse_watch_urls(watch_text)
    checks: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    fetch_items = [item for item in url_items if deterministic_skip_reason(item) is None]

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        response_map = {
            item["url"]: pool.submit(fetch, item["url"])
            for item in fetch_items
        }

    for item in url_items:
        skip_reason = deterministic_skip_reason(item)
        if skip_reason is not None:
            checks.append(build_skipped_check(item, skip_reason))
            continue
        response = response_map[item["url"]].result()
        check = build_check(item, response)
        checks.append(check)
        if not response.ok or check["blocked"]:
            continue
        if seller_from_url(item["url"]) == "Apple":
            candidates.extend(parse_apple_products(response.body, item["url"], item["label"], item["section"]))
        else:
            candidates.extend(parse_generic_page(response.body, response.final_url or item["url"], item["label"], item["section"]))

    target_candidates = [c for c in candidates if c["targetBucket"] is not None and not c["excluded"]]
    excluded_candidates = [c for c in candidates if c["excluded"]]
    ambiguous_candidates = [c for c in candidates if not c["excluded"] and c["targetBucket"] is None]

    payload = {
        "watch": "Mac Local AI Watch",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "watchFile": args.watch_file,
        "summary": summarize(checks, candidates),
        "checks": checks,
        "targetCandidates": target_candidates,
        "ambiguousCandidates": ambiguous_candidates,
        "excludedCandidates": excluded_candidates,
    }
    json.dump(payload, sys.stdout, indent=2 if args.pretty else None, sort_keys=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
