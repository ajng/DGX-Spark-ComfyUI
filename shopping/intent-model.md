# Shop Scout Intent Model

Shop Scout should optimize for worthwhile deals on things Albert actually intends to buy, not generic bargains.

## Intent Tiers

### Must-Have / Replenishment

Examples: groceries, household staples, recurring consumables.

- Assume purchase intent exists.
- Track cadence, preferred brands/specs, unit prices, and stock-up thresholds.
- Alert when a deal materially beats the normal paid price or when inventory/reorder timing matters.
- Substitutions are allowed only when they match household preferences and quality expectations.

### Active Target

Examples: Mac mini for OpenClaw.

- Purchase intent exists, but timing and specs matter.
- Track exact requirements, acceptable substitutions, warranty/condition rules, and target price.
- Alert on meaningful matches, inventory constraints, refurbished/open-box opportunities, or unusually strong bundles.

### Conditional Upgrade

Examples: iPad Pro 13 upgrade from current M1 Wi-Fi 256 GB with Apple keyboard case.

- Do not assume purchase intent from a discount alone.
- Alert only when the deal clears the upgrade bar after accounting for replacement accessories, practical benefit, and resale/trade-in context.

### Research / Inspiration

Examples: home decor, fashion, rugs, browsing ideas.

- Browsing does not imply purchase intent.
- Keep ideas as consideration notes, not watchlist items, unless Albert explicitly promotes them.
- Focus on style, constraints, quality signals, and options rather than deal alerts.

## Handoff Rule

Ideas from another topic or group should enter Shop Scout only when they include one of:

- explicit intent: "track this", "find a deal", "I want to buy", "watch for sales"
- concrete constraints: size, budget, room/use case, must-have specs, acceptable brands
- a named product/category with a decision timeline

Otherwise, file it as a consideration note and ask before creating alerts.

## Alert Discipline

Every deal alert should state:

- intent tier
- why the item matters
- current price versus baseline or expected value
- whether it is exact, substitute, bundle, or speculative
- recommended action: buy now, consider, wait, or ignore
