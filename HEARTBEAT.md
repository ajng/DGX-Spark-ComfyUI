# HEARTBEAT.md

Use heartbeat for small, low-noise OpenClaw operations checks. Do not infer tasks from old chats.

On each heartbeat:

1. Read `memory/heartbeat-state.json` if it exists.
2. If the last OpenClaw ops check was less than 8 hours ago, reply `HEARTBEAT_OK`.
3. Otherwise, check:
   - Cron scheduler status and active job list.
   - Whether Phase 1 routing or durable topic sessions need Albert's input.
   - Whether any configured durable topic sessions need attention.
4. Only notify Albert if something changed, failed, or needs his input. Otherwise reply `HEARTBEAT_OK`.
5. Update `memory/heartbeat-state.json` with the check timestamp and outcome.

Quiet hours: from 23:00 to 08:00 UTC, only notify for failures or time-sensitive items.

Current Phase 1 status:

- Initial topic set and names are confirmed.
- Telegram targets are mapped in `memory/openclaw-phase1.json`.
- No standing Phase 1 input is needed from Albert unless a routing test fails or a new topic/chat is added.
