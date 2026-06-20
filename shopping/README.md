# Shop Scout

Shop Scout is Albert's shopping research and deal-tracking workspace.

Scope:

- Track items of interest for worthwhile sales and inventory.
- Build grocery and household staple price baselines.
- Research product categories to separate junk from durable, high-value options.
- Recommend purchases, but never make transactions.

Current files:

- `watchlist.md` - specific products and upgrade targets
- `grocery-baseline.md` - household grocery/staple buying patterns and price rules
- `school-uniform-watch.md` - human-readable Ellie / Blankner elementary school uniform watch brief
- `bedsheets-watch.md` - human-readable queen-sheet buying brief
- `lunch-gear-watch.md` - human-readable adult lunch bag / lunch box buying brief

Scheduler policy:

- Use OpenClaw cron for agentic or conversational jobs, and for anything that should show up naturally in the unified scheduler view.
- Use host cron only for tiny deterministic scripts that need a reliable local command path and should stay silent unless they find a real hit.
- Current Shop Scout host-cron jobs on this system are discovered from the live crontab, not assumed from memory or a single doc.
- The daily background digest must do a discovery pass and account for both OpenClaw cron activity and every Shop Scout host-cron watcher it finds so background reporting matches what Albert actually sees.
