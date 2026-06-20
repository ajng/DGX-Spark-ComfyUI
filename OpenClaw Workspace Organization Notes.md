# OpenClaw Workspace Organization Notes

Date: 2026-05-19

## What This Workspace Is For

This workspace is the agent's home base. It stores operating instructions, long-term memory, local setup notes, and periodic task reminders.

The key idea is simple: if something should survive a future session, it needs to be written to a file. Do not rely on the agent remembering it mentally.

## Core Files

- `AGENTS.md`: Workspace rules and operating instructions.
- `SOUL.md`: Tone and personality guidance.
- `USER.md`: Lightweight notes about the human, preferences, timezone, and relevant context.
- `MEMORY.md`: Curated long-term memory. Use for distilled facts, decisions, and durable preferences.
- `memory/YYYY-MM-DD.md`: Daily notes and raw session logs. Use for things worth capturing now but not necessarily long-term.
- `TOOLS.md`: Local environment notes, such as devices, phone numbers, SSH aliases, cameras, speakers, and setup-specific details.
- `HEARTBEAT.md`: Small checklist or reminders for proactive periodic checks.

## Daily Notes vs Long-Term Memory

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

A practical pattern:

1. Capture details in `memory/YYYY-MM-DD.md`.
2. Later, promote only the useful long-term parts into `MEMORY.md`.
3. Keep `MEMORY.md` short enough to stay useful.

## Heartbeats and Cron

Use `HEARTBEAT.md` when checks can be batched and timing can be approximate.

Good heartbeat tasks:

- Check inbox periodically
- Look for upcoming calendar events
- Review recent notes
- Do low-urgency memory maintenance
- Check project status

Use cron when exact timing or isolation matters.

Good cron tasks:

- One-shot reminders
- Exact scheduled reminders
- Standalone background tasks
- Tasks that should deliver directly to a channel
- Tasks that should not depend on current session context

## Safety Rules

- Do not exfiltrate private data.
- Ask before external actions such as public posts, emails, or messages on the user's behalf.
- Prefer recoverable deletion, such as trash, over permanent deletion.
- In group chats, participate selectively instead of replying to everything.
- Keep private memory out of shared contexts.

## Practical Workflow

When organizing work in OpenClaw:

1. Put durable behavior rules in `AGENTS.md`.
2. Put personal preferences and stable facts in `MEMORY.md`.
3. Put raw day-to-day notes in `memory/YYYY-MM-DD.md`.
4. Put environment-specific setup details in `TOOLS.md`.
5. Put periodic reminders in `HEARTBEAT.md`.
6. Use cron for precise reminders or detached background work.

## Current Workspace State

The workspace currently includes:

- `AGENTS.md`
- `SOUL.md`
- `USER.md`
- `IDENTITY.md`
- `MEMORY.md`
- `TOOLS.md`
- `HEARTBEAT.md`
- `memory/2026-05-19.md`

## Suggested Next Step

As you keep learning OpenClaw, the most useful habit is to decide whether each new piece of information is:

- A rule
- A memory
- A daily note
- A tool/setup note
- A scheduled or proactive task

Then put it in the matching file.

## OKF Adaptation

The Google Knowledge Catalog OKF spec maps cleanly onto this workspace:

- Treat durable notes as `Concept` documents in a bundle.
- Add YAML frontmatter with at least `type`, and usually `title`, `description`, `tags`, and `timestamp`.
- Use `index.md` for directory listings and `log.md` for chronological updates.
- Keep concept links bundle-relative so the docs stay portable.
- Migrate incrementally: the existing workspace notes already have the right shape, they just need OKF frontmatter and bundle-aware navigation.
- The canonical OKF bundle now lives in `openclaw/`.

Practical first bundle candidates:

- `openclaw/` for operational docs and design notes
- `shopping/` for shopping/watchlist knowledge
- `openclaw-trader/` for trading strategy and control notes
