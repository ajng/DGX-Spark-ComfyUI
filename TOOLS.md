# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.

## WhatsApp

- Olaf phone: +14072582909
- Note: verification texts for Olaf's WhatsApp setup currently arrive on Jed's phone, not directly to the agent.

## Media Server

- Media credentials are now injected via 1Password/OpenClaw runtime; do not rely on `~/.config/olaf/media.env` for routine agent runs.
- Permission mode: confirm-first before adding or changing media.
- Cleanup/destructive actions: never delete, unmonitor, move, or modify media without explicit approval for the specific action.
- Cleanup reports should use household combined Jellyfin watch history; only consider a title stale if no relevant household user has watched it recently.
- Radarr defaults:
  - Root folder: \`/mnt/media/Movies\`
  - Quality profile: \`Any\` (id: \`1\`)
  - Monitored: \`true\`
  - Minimum availability: \`released\`
- Sonarr defaults:
  - Root folder: \`/mnt/media/TVShows\`
  - Quality profile: \`Any\` (id: \`1\`)
  - Monitored: all episodes
  - Series type: \`standard\`

## Python

- Prefer `python3`, not bare `python`. This machine has `/usr/bin/python3`, but `python` is not guaranteed to exist on `PATH`.
- Do not assume `python3 -m pip` works. Avoid ad-hoc runtime installs in agent snippets unless the user explicitly wants Python package setup.
- If a task only needs quick market/news/price lookup, prefer built-in finance/web tools over introducing one-off Python dependencies like `yfinance`.

## Backups

- Store workspace backups outside the workspace, under `~/.openclaw/backups/`.
- Use that location for restore points so backup runs do not recurse into prior backups.

## Related

- [Agent workspace](/concepts/agent-workspace)
