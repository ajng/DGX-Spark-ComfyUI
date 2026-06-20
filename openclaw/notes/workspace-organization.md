---
type: Reference
title: OpenClaw Workspace Organization
description: How OpenClaw separates durable knowledge, daily notes, memory, tools, and periodic reminders.
tags:
  - openclaw
  - workspace
  - memory
  - organization
timestamp: 2026-06-18T00:12:50Z
---

# Workspace Organization

This workspace is the agent's home base. It stores operational instructions, long-term memory, local setup notes, and periodic task reminders.

The key idea is simple: if something should survive a future session, it needs to be written to a file. Do not rely on the agent remembering it mentally.

## Canonical Layout

- `AGENTS.md`: workspace rules and operating instructions.
- `SOUL.md`: tone and personality guidance.
- `USER.md`: lightweight notes about the human, preferences, timezone, and relevant context.
- `MEMORY.md`: curated long-term memory.
- `memory/YYYY-MM-DD.md`: daily notes and raw session logs.
- `TOOLS.md`: local environment notes such as devices, SSH aliases, and setup-specific details.
- `HEARTBEAT.md`: small checklist or reminders for proactive periodic checks.

## OKF Bundle

- `openclaw/` is the canonical OKF bundle for durable workspace knowledge.
- `index.md` is for bundle navigation.
- `log.md` records bundle updates.
- `notes/` holds organizational references.
- `design/` holds durable architecture and process docs.

## Memory Rules

Use daily notes for raw capture:

- What happened today
- Temporary project context
- Experiments
- Decisions that may need later review
- Things the agent should not lose before the next session

Use `MEMORY.md` for distilled memory:

- Stable preferences
- Durable project decisions
- Important context that should affect future behavior
- Lessons learned that should not be repeated

## Heartbeats and Cron

Use `HEARTBEAT.md` when checks can be batched and timing can be approximate.

Use cron when exact timing or isolation matters.

## Practical Workflow

When organizing work in OpenClaw:

1. Put durable behavior rules in `AGENTS.md`.
2. Put personal preferences and stable facts in `MEMORY.md`.
3. Put raw day-to-day notes in `memory/YYYY-MM-DD.md`.
4. Put environment-specific setup details in `TOOLS.md`.
5. Put periodic reminders in `HEARTBEAT.md`.
6. Use cron for precise reminders or detached background work.

## Citations

[1] [OKF SPEC](https://raw.githubusercontent.com/GoogleCloudPlatform/knowledge-catalog/main/okf/SPEC.md)

[2] [OKF README](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/README.md)
