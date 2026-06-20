#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


WORKSPACE = Path("/home/albert/.openclaw/workspace")
SHOPPING = WORKSPACE / "shopping"
ARTIFACT_ROOT = SHOPPING / "artifacts"
LOG_ROOT = SHOPPING / "logs"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Report recent host-cron activity for Shop Scout watcher jobs.")
    parser.add_argument("--hours", type=float, default=24.0, help="Lookback window in hours. Default: 24")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    return parser.parse_args()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def isoformat(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    text = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def safe_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return default


def load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        payload = json.loads(data)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def run_crontab_list() -> dict[str, Any]:
    command = ["crontab", "-l"]
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {
        "command": " ".join(command),
        "exitCode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr.strip(),
    }


def parse_crontab_entries(stdout: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    pending_comment: str | None = None
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            pending_comment = None
            continue
        if line.startswith("#"):
            pending_comment = line[1:].strip() or None
            continue

        parts = line.split()
        if len(parts) < 6:
            entries.append({"raw": raw_line, "parseStatus": "unparsed", "comment": pending_comment})
            pending_comment = None
            continue

        entries.append(
            {
                "raw": raw_line,
                "parseStatus": "ok",
                "comment": pending_comment,
                "schedule": " ".join(parts[:5]),
                "command": " ".join(parts[5:]),
            }
        )
        pending_comment = None
    return entries


def parse_timestamped_log_entries(log_path: Path, start: datetime, end: datetime) -> list[dict[str, Any]]:
    if not log_path.exists():
        return []

    entries: list[dict[str, Any]] = []
    with log_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.rstrip("\n")
            if not line:
                continue

            parts = line.split(" ", 2)
            if len(parts) < 2:
                continue

            timestamp = parse_datetime(parts[0])
            if timestamp is None:
                continue
            if timestamp < start or timestamp > end:
                continue

            message = parts[1] if len(parts) == 2 else parts[1] + " " + parts[2]
            entries.append({"timestamp": timestamp, "raw": line, "message": message})
    return entries


def summarize_log_entries(entries: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts = {
        "silentSuccess": 0,
        "alertSent": 0,
        "sendFailed": 0,
        "checkerFailed": 0,
        "parseFailed": 0,
        "other": 0,
    }
    statuses: list[str] = []
    notes: list[str] = []
    send_failures: list[str] = []
    failed_fetch_count_max: int | None = None
    degraded_silent_runs = 0
    latest_summary_payload: dict[str, Any] | None = None

    for entry in entries:
        message = entry["message"]
        if "ok no_new_alerts" in message or "ok no_new_leads" in message:
            status_counts["silentSuccess"] += 1
            statuses.append("silent_success")
        elif "sent_alerts" in message or "sent_digest" in message:
            status_counts["alertSent"] += 1
            statuses.append("alert_sent")
        elif "send_failed" in message:
            status_counts["sendFailed"] += 1
            statuses.append("send_failed")
            send_failures.append(message)
        elif "checker_failed" in message:
            status_counts["checkerFailed"] += 1
            statuses.append("checker_failed")
        elif "checker_json_failed" in message:
            status_counts["parseFailed"] += 1
            statuses.append("checker_json_failed")
        else:
            status_counts["other"] += 1
            statuses.append("other")

        summary_marker = "summary="
        if summary_marker not in message:
            continue
        snippet = message.split(summary_marker, 1)[1]
        summary_text = snippet.split(" artifactDir=", 1)[0]
        try:
            summary_payload = json.loads(summary_text)
        except json.JSONDecodeError:
            continue
        if not isinstance(summary_payload, dict):
            continue
        latest_summary_payload = summary_payload
        raw_failed = summary_payload.get("failedFetchCount")
        if isinstance(raw_failed, int):
            failed_fetch_count_max = max(failed_fetch_count_max or 0, raw_failed)
        is_silent = "ok no_new_alerts" in message or "ok no_new_leads" in message
        if is_silent and isinstance(raw_failed, int) and raw_failed > 0:
            degraded_silent_runs += 1

    latest = entries[-1] if entries else None
    latest_message = latest["message"] if latest else None

    if latest_message:
        notes.append(latest_message)
    if failed_fetch_count_max:
        notes.append(f"max failedFetchCount in window: {failed_fetch_count_max}")

    health = "healthy"
    severity = "info"
    hidden_failure_signals: list[str] = []
    is_boring = False
    boredom_reason: str | None = None

    if status_counts["sendFailed"] or status_counts["checkerFailed"] or status_counts["parseFailed"]:
        health = "failing"
        severity = "high"
        if status_counts["sendFailed"]:
            hidden_failure_signals.append("send path failed")
        if status_counts["checkerFailed"]:
            hidden_failure_signals.append("checker failed")
        if status_counts["parseFailed"]:
            hidden_failure_signals.append("checker output could not be parsed")
    elif degraded_silent_runs or (failed_fetch_count_max or 0) > 0:
        health = "degraded"
        severity = "medium"
        if degraded_silent_runs:
            hidden_failure_signals.append("silent runs masked fetch failures")
        if (failed_fetch_count_max or 0) > 0:
            hidden_failure_signals.append(f"failedFetchCount peaked at {failed_fetch_count_max}")
    elif status_counts["silentSuccess"] >= 4 and status_counts["alertSent"] == 0:
        is_boring = True
        boredom_reason = "repeated silent runs with no alert"

    return {
        "runCount": len(entries),
        "statusCounts": status_counts,
        "latestRunAt": isoformat(latest["timestamp"]) if latest else None,
        "latestMessage": latest_message,
        "latestStatus": statuses[-1] if statuses else None,
        "latestSummary": latest_summary_payload,
        "sendFailures": send_failures[:3],
        "notes": notes[:3],
        "maxFailedFetchCount": failed_fetch_count_max,
        "degradedSilentRunCount": degraded_silent_runs,
        "health": health,
        "severity": severity,
        "hiddenFailureSignals": hidden_failure_signals,
        "isBoring": is_boring,
        "boredomReason": boredom_reason,
    }


def compact_alert(alert: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": alert.get("name"),
        "title": alert.get("title"),
        "priceUsd": alert.get("priceUsd"),
        "url": alert.get("url"),
        "reason": alert.get("alertReason") or alert.get("reason"),
        "signature": alert.get("signature"),
    }


def compact_lead(lead: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": lead.get("title"),
        "priceUsd": lead.get("priceUsd"),
        "url": lead.get("url"),
        "reason": lead.get("reason"),
        "signature": lead.get("signature"),
    }


def build_artifact_run(path: Path, payload: dict[str, Any], timestamp: datetime) -> dict[str, Any]:
    summary = payload.get("summary")
    summary = summary if isinstance(summary, dict) else {}
    new_alert_count = safe_int(summary.get("newAlertCount"))
    new_lead_count = safe_int(summary.get("newLeadCount"))
    alert_count = safe_int(summary.get("alertCount"), len(payload.get("alerts") or []))
    lead_count = safe_int(summary.get("leadCount"), len(payload.get("leads") or []))
    failed_fetch_count = safe_int(summary.get("failedFetchCount"))
    blocked_count = safe_int(summary.get("blockedCount"))
    alert_sent = new_alert_count > 0 or new_lead_count > 0
    silent = not alert_sent
    degraded_silent = silent and (failed_fetch_count > 0 or blocked_count > 0)
    status = "alert_sent" if alert_sent else ("degraded_silent" if degraded_silent else "silent_success")

    signal: dict[str, Any] | None = None
    if alert_sent and new_alert_count > 0:
        new_alerts = payload.get("newAlerts")
        if isinstance(new_alerts, list) and new_alerts:
            signal = compact_alert(new_alerts[0])  # type: ignore[arg-type]
    elif alert_sent and new_lead_count > 0:
        new_leads = payload.get("newLeads")
        if isinstance(new_leads, list) and new_leads:
            signal = compact_lead(new_leads[0])  # type: ignore[arg-type]
    elif degraded_silent:
        signal = {
            "reason": "silent run with hidden failure signals",
            "failedFetchCount": failed_fetch_count,
            "blockedCount": blocked_count,
        }
    else:
        signal = {"reason": "silent by design"}

    return {
        "generatedAt": isoformat(timestamp),
        "artifactPath": str(path),
        "summary": {
            "checksRun": safe_int(summary.get("checksRun")),
            "candidateCount": safe_int(summary.get("candidateCount")),
            "alertCount": alert_count,
            "newAlertCount": new_alert_count,
            "leadCount": lead_count,
            "newLeadCount": new_lead_count,
            "blockedCount": blocked_count,
            "failedFetchCount": failed_fetch_count,
        },
        "status": status,
        "signal": signal,
    }


def summarize_artifact_job(job_key: str, job_runs: list[dict[str, Any]]) -> dict[str, Any]:
    job_runs.sort(key=lambda item: item["generatedAt"])
    latest = job_runs[-1]
    summary = latest["summary"]
    silent_success_count = sum(1 for run in job_runs if run["status"] == "silent_success")
    alert_sent_count = sum(1 for run in job_runs if run["status"] == "alert_sent")
    degraded_silent_run_count = sum(1 for run in job_runs if run["status"] == "degraded_silent")
    max_failed_fetch_count = max((run["summary"]["failedFetchCount"] for run in job_runs), default=0)
    max_blocked_count = max((run["summary"]["blockedCount"] for run in job_runs), default=0)

    hidden_failure_signals: list[str] = []
    if degraded_silent_run_count:
        if max_failed_fetch_count > 0:
            hidden_failure_signals.append("silent runs masked fetch failures")
        if max_blocked_count > 0:
            hidden_failure_signals.append("silent runs masked blocked sources")
    if max_failed_fetch_count > 0:
        hidden_failure_signals.append(f"failedFetchCount peaked at {max_failed_fetch_count}")
    if max_blocked_count > 0:
        hidden_failure_signals.append(f"blockedCount peaked at {max_blocked_count}")

    health = "degraded" if hidden_failure_signals else "healthy"
    severity = "medium" if health == "degraded" else "info"
    is_boring = silent_success_count >= 4 and alert_sent_count == 0 and not hidden_failure_signals
    boredom_reason = "repeated silent runs with no new alerts or leads" if is_boring else None

    latest_signal = latest.get("signal")
    latest_status = latest["status"]
    latest_summary = latest["summary"]

    notes: list[str] = []
    if isinstance(latest_signal, dict):
        reason = latest_signal.get("reason")
        if reason and reason != "silent by design":
            notes.append(str(reason))
        if latest_status == "alert_sent" and latest_signal.get("priceUsd") is not None:
            notes.append(f"latest priceUsd={latest_signal.get('priceUsd')}")
    if hidden_failure_signals:
        notes.extend(hidden_failure_signals[:2])

    return {
        "key": job_key,
        "name": latest.get("name") or job_key,
        "sourceRoot": latest.get("sourceRoot"),
        "artifactRoot": latest.get("artifactRoot"),
        "logPath": latest.get("logPath"),
        "logExists": latest.get("logExists", False),
        "detectedInCrontab": latest.get("detectedInCrontab", False),
        "crontabEntries": latest.get("crontabEntries", []),
        "runCount": len(job_runs),
        "statusCounts": {
            "silentSuccess": silent_success_count,
            "alertSent": alert_sent_count,
            "degradedSilent": degraded_silent_run_count,
        },
        "latestRunAt": latest["generatedAt"],
        "latestStatus": latest_status,
        "latestSummary": latest_summary,
        "latestSignal": latest_signal,
        "notes": notes[:3],
        "maxFailedFetchCount": max_failed_fetch_count,
        "degradedSilentRunCount": degraded_silent_run_count,
        "health": health,
        "severity": severity,
        "hiddenFailureSignals": hidden_failure_signals[:3],
        "isBoring": is_boring,
        "boredomReason": boredom_reason,
        "recentRuns": job_runs[-3:],
    }


def discover_artifact_jobs(start: datetime, end: datetime) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if not ARTIFACT_ROOT.exists():
        return {}

    for result_path in sorted(ARTIFACT_ROOT.glob("*/*/result.json")):
        payload = load_json(result_path)
        if not payload:
            continue
        generated_at = parse_datetime(payload.get("generatedAt"))
        if generated_at is None:
            generated_at = datetime.fromtimestamp(result_path.stat().st_mtime, tz=timezone.utc)
        if generated_at < start or generated_at > end:
            continue

        watch_name = payload.get("watch")
        if not isinstance(watch_name, str) or not watch_name.strip():
            continue

        job_key = result_path.parents[1].name
        run = build_artifact_run(result_path, payload, generated_at)
        run["name"] = watch_name
        run["sourceRoot"] = str(result_path.parents[1])
        run["artifactRoot"] = str(result_path.parents[1])
        run["logPath"] = str(LOG_ROOT / f"{job_key}-cron.log")
        run["logExists"] = Path(run["logPath"]).exists()
        grouped[job_key].append(run)

    reports: dict[str, dict[str, Any]] = {}
    for job_key, runs in grouped.items():
        reports[job_key] = summarize_artifact_job(job_key, runs)
    return reports


def discover_log_jobs(start: datetime, end: datetime, existing_keys: set[str]) -> dict[str, dict[str, Any]]:
    reports: dict[str, dict[str, Any]] = {}
    if not LOG_ROOT.exists():
        return reports

    for log_path in sorted(LOG_ROOT.glob("*-cron.log")):
        key = log_path.stem.removesuffix("-cron")
        if key in existing_keys:
            continue
        entries = parse_timestamped_log_entries(log_path, start=start, end=end)
        if not entries:
            continue
        summary = summarize_log_entries(entries)
        latest = entries[-1]
        reports[key] = {
            "key": key,
            "name": key.replace("-", " ").title(),
            "logPath": str(log_path),
            "logExists": True,
            "runCount": summary["runCount"],
            "statusCounts": summary["statusCounts"],
            "latestRunAt": summary["latestRunAt"],
            "latestStatus": summary["latestStatus"],
            "latestMessage": summary["latestMessage"],
            "latestSummary": summary["latestSummary"],
            "notes": summary["notes"],
            "maxFailedFetchCount": summary["maxFailedFetchCount"],
            "degradedSilentRunCount": summary["degradedSilentRunCount"],
            "health": summary["health"],
            "severity": summary["severity"],
            "hiddenFailureSignals": summary["hiddenFailureSignals"],
            "isBoring": summary["isBoring"],
            "boredomReason": summary["boredomReason"],
            "recentRuns": [
                {
                    "timestamp": isoformat(entry["timestamp"]),
                    "message": entry["message"],
                }
                for entry in entries[-3:]
            ],
        }
    return reports


def match_relevant_crontab_entries(crontab_entries: list[dict[str, Any]], reports: dict[str, dict[str, Any]]) -> None:
    for report in reports.values():
        report["crontabEntries"] = []
        report["detectedInCrontab"] = False

    for entry in crontab_entries:
        if entry.get("parseStatus") != "ok":
            continue
        command = str(entry.get("command") or "")
        if "/home/albert/.openclaw/" not in command and "/home/albert/.openclaw/workspace/" not in command and "shopping/scripts/" not in command:
            continue

        for key, report in reports.items():
            key_hint = key.replace("_", "-")
            if key_hint in command or key in command:
                report.setdefault("crontabEntries", []).append(entry)
                report["detectedInCrontab"] = True


def build_summary(
    reports: dict[str, dict[str, Any]],
    relevant_crontab_entries: list[dict[str, Any]],
    crontab: dict[str, Any],
    crontab_entry_count: int,
) -> dict[str, Any]:
    report_list = list(reports.values())
    alert_job_count = sum(1 for report in report_list if report.get("statusCounts", {}).get("alertSent", 0) > 0)
    degraded_job_count = sum(1 for report in report_list if report.get("health") != "healthy")
    boring_job_count = sum(1 for report in report_list if report.get("isBoring"))
    missing_log_count = sum(1 for report in report_list if not report.get("logExists"))
    return {
        "jobCount": len(report_list),
        "alertJobCount": alert_job_count,
        "degradedJobCount": degraded_job_count,
        "boringJobCount": boring_job_count,
        "missingLogCount": missing_log_count,
        "crontabEntryCount": crontab_entry_count,
        "relevantCrontabEntryCount": len(relevant_crontab_entries),
        "crontabExitCode": crontab.get("exitCode"),
    }


def main() -> int:
    args = parse_args()
    end = now_utc()
    start = end - timedelta(hours=args.hours)

    crontab = run_crontab_list()
    crontab_entries = parse_crontab_entries(crontab["stdout"]) if crontab["exitCode"] == 0 else []
    relevant_crontab_entries = [
        entry
        for entry in crontab_entries
        if entry.get("parseStatus") == "ok"
        and ("/home/albert/.openclaw/" in (entry.get("command") or "") or "/home/albert/.openclaw/workspace/" in (entry.get("command") or "") or "shopping/scripts/" in (entry.get("command") or ""))
    ]

    artifact_reports = discover_artifact_jobs(start=start, end=end)
    log_reports = discover_log_jobs(start=start, end=end, existing_keys=set(artifact_reports))
    reports = {**artifact_reports, **log_reports}
    match_relevant_crontab_entries(crontab_entries, reports)

    job_reports = sorted(reports.values(), key=lambda item: (item.get("health") != "healthy", item.get("name") or item.get("key") or ""))
    payload = {
        "generatedAt": isoformat(end),
        "window": {"start": isoformat(start), "end": isoformat(end), "hours": args.hours},
        "crontab": {
            "command": crontab["command"],
            "exitCode": crontab["exitCode"],
            "stderr": crontab["stderr"],
            "entryCount": len(crontab_entries),
            "relevantEntryCount": len(relevant_crontab_entries),
            "entries": relevant_crontab_entries,
        },
        "summary": build_summary(reports, relevant_crontab_entries, crontab, len(crontab_entries)),
        "jobs": job_reports,
    }

    indent = 2 if args.pretty else None
    print(json.dumps(payload, indent=indent, sort_keys=bool(indent)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
