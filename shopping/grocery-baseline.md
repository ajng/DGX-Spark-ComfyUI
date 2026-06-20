# Grocery Baseline

Purpose: track household grocery/staple purchases, normalize unit prices, and identify worthwhile stock-up sales.

## Sources

- Kroger Delivery orders, Central Florida, September 2025 through December 2025
  - Received 17 receipt images via Telegram DM on 2026-05-20.
  - 24 inbound image files were present because several receipts were duplicated during upload.
  - 16 receipts appear to be in the September-December 2025 period; one receipt OCR reads as May 14, 2025 and should be treated as out-of-window unless corrected.
- Future source: Amazon order history export when available
- Future source: Walmart order history/manual receipts after Kroger Delivery shutdown

## Processing Rules

- Treat Kroger and Private Selection products as store-brand references, not direct Walmart SKU matches.
- Convert white-label items into category/spec baselines, such as "whole milk, gallon" or "Greek yogurt, 32 oz".
- Preserve brand names when brand matters.
- Normalize prices by unit where possible: per oz, lb, count, roll, load, or serving.
- Track observed quantity and reorder cadence separately from price.
- Do not recommend a Walmart substitute only because it is cheap; match size, quality tier, and household preference first.
- September-December includes Thanksgiving and December holiday buying, so flag seasonal/holiday-heavy items instead of treating them as year-round staples.
- Household pattern: generally pescatarian because of Albert's husband. Meat purchases happen occasionally, but should not be treated as a normal high-frequency baseline unless repeated evidence says otherwise.

## Kroger Receipt Analysis - Initial Pass

OCR source: resized analysis copies in `shopping/kroger_receipts/resized/`; originals remain in OpenClaw inbound media cache.

Order totals from the 16 Sep-Dec receipts:

- Total observed spend: about $1,560.53
- Average order total: about $97.53
- Lowest observed order: $39.25
- Highest observed order: $158.90
- Several orders show heavy coupon/sale savings, often $30-$100 per order, so regular shelf price should not be treated as the household's normal buy price.

High-confidence recurring staples/categories:

- Frozen vegetables: green beans, peas, corn, mixed vegetables, broccoli, peas and carrots.
- Dairy and eggs: whole milk, lactose-free milk, eggs, shredded cheese, yogurt tubs, cream cheese, butter, heavy cream, coffee creamer.
- Produce: berries, apples, broccoli crowns, lettuce/salad greens, tomatoes, bananas, grapes, citrus/clementines, avocado, celery, peppers, potatoes.
- Bread and meal bases: tortillas, buns, sandwich bread, rolls, pasta, tortellini/tortelloni, rice mixes, taco shells.
- Plant-based proteins: Impossible, Beyond, Gardein, MorningStar, Field Roast, Lightlife, tofu.
- Seafood/pescatarian proteins: shrimp, fish sticks/fillets, clams, crabmeat.
- Beverages: Coke Zero, Cherry Coke Zero, Mountain Dew Zero, Fanta Zero, 7UP Zero, sparkling water, orange juice, apple juice, K-Cups.
- Snacks and convenience foods: chips, crackers, cereal, frozen pizza, lasagna, dumplings, waffles, toaster pastries, ice cream.
- Pantry/condiments: beans, tomatoes, broth, mayo, soy sauce, salsa, BBQ sauce, peanut butter, flour, sugar, baking supplies.

Diet/buying-pattern notes:

- The data supports a mostly pescatarian/vegetarian-leaning household baseline: frequent plant-based proteins and seafood; meat appears occasionally.
- Meat exceptions observed include turkey, chicken wings, beef franks/hot dogs, shaved steak, pulled chicken, pork spareribs, and chicken broth.
- Do not create meat stock-up alerts from these receipts alone. Treat meat as occasional or seasonal unless later Walmart/Amazon data shows a repeat pattern.

Seasonal items to down-weight:

- Thanksgiving/holiday: turkey, stuffing, cranberry sauce, gravy mix, poultry herbs, green beans, dinner rolls, baking supplies.
- December holiday/snacking: candy, chocolate, baking chips, cookie dough, specialty sweets.
- Halloween: assorted candy in October.

Pricebook candidates to normalize first:

- Milk: whole milk, half-gallon and gallon; lactose-free milk separately.
- Eggs: 12 ct and 18 ct.
- Frozen vegetables: 10-12 oz bags and larger broccoli bags.
- Plant-based proteins: Impossible/Beyond/Gardein/MorningStar/Field Roast by package size.
- Seafood: shrimp 2 lb bags, fish sticks/fillets, clams/crabmeat.
- Soda: 12-pack and 24-pack zero-sugar soda.
- Coffee: K-Cups 32 ct.
- Yogurt tubs: 32 oz.
- Cheese: shredded cheese 8 oz and 16 oz; sliced cheese separately.
- Berries: 6 oz blackberries/raspberries, 1 lb strawberries, blueberry clamshells.
- Bread/buns/tortillas: compare by count/oz.
- Frozen pizza/lasagna/prepared pasta.

Open OCR caveats:

- OCR is good enough for category and pricebook seeding, but not clean enough to be the final item ledger without a second pass.
- Receipt 15 OCR reads May 14, 2025 despite being part of the uploaded set; keep it separate until confirmed.
- Some $0.00 line items appear to be coupon/free-item effects, not normal prices.
