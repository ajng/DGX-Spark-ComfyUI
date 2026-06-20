# Shopping Scripts

Deterministic helpers for Shop Scout watches live here.

- `host_cron_activity_report.py`: host-cron evidence helper that summarizes live crontab entries plus recent artifact/log activity for Shop Scout watchers, so the daily digest can stay short and high-signal.

Run it manually with:

```bash
python3 /home/albert/.openclaw/workspace/shopping/scripts/host_cron_activity_report.py --pretty
```
