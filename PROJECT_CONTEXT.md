# Project context

**Goal:** Never miss another gaming PC deal. Detect price drops, restocks, and new deals fast; alert to phone. Complements (does not replace) Evan's ChatGPT reports at ~8 AM, 1 PM, 7 PM MT. Never auto-purchase.

**Owner:** Evan, BYU Information Systems student. Strong in JS/SQL/Supabase/GitHub; newer to Python and scraping. Mac. Wants short explanations of key decisions.

## Benchmark
iBUYPOWER Y40 (Walmart, Y40BA7R97XT03), $2,099: Ryzen 7 9800X3D, RX 9070 XT 16GB, 32GB DDR5, 1TB NVMe, B650 Wi-Fi, 850W Gold, 360mm AIO, Win 11 Home. Value (performance per dollar) is the goal, not a hard budget.

## Products to watch (historical observations, not current)
- Best Buy iBUYPOWER Slate SBA7R97XT02 (SKU 6631782): 9800X3D / 9070 XT / 32GB / 2TB; $1,649.99 BF 2025, ~$2,099.99 recently.
- Walmart CyberPowerPC SLC8900WST: 9800X3D / 9070 GRE 12GB / 32GB / 2TB; $1,599, sold out Cyber Monday 2026.
- HP OMEN MAX 45L GT23-0797m: possible 9070 XT config, target ~$1,850 (unverified).
- ASUS ROG GM700 family (unverified).

## Target prices (new prebuilt, >=32GB RAM, >=1TB SSD; configurable)
| CPU | GPU | Target |
|---|---|---:|
| 9800X3D | RX 9070 GRE | $1,600 |
| 9800X3D | RTX 5070 | $1,750 |
| 7800X3D | RX 9070 XT | $1,800 |
| 9800X3D | RX 9070 | $1,850 |
| 9800X3D | RX 9070 XT | $2,099 |
| 9800X3D | RTX 5070 Ti | $2,200 |
| 9800X3D | RTX 5080 | $2,450 |

9800X3D + 9070 XT bands: <=$1,799 phenomenal; $1,800–1,999 excellent; $2,000–2,099 meets target; $2,100–2,199 consider; $2,200–2,399 wait; $2,400+ poor.

## Rules
- Accuracy: distinguish in stock / out of stock / unknown / stale / failed / unverified promo / listed / historical. Failed request ≠ out of stock. Flag missing data; never invent it.
- Respect robots.txt, ToS, rate limits; prefer APIs/feeds; no CAPTCHA/anti-bot bypass.
- Budget $0–10/mo preferred, $15 max. No paid services without Evan's approval.
- Stack: Python, requests, BeautifulSoup, pytest, SQLite → Supabase later, Discord webhooks.

## Decisions
- 2026-11-30: Package layout `pc_deal_hunter/` with pure per-source parsers returning a shared `Product` model, so real retailers slot in later.
- 2026-11-30: Prices as `Decimal` (no float rounding); missing price = `None`.
- 2026-11-30: Availability enum with explicit `UNKNOWN`; request failures raise `FetchError`.
- 2026-11-30: First real source is Slickdeals' frontpage RSS (allowed). Reddit is blocked by robots.txt for all bots; Slickdeals search-RSS is disallowed. Feed prices are flagged unverified (`Product.price_verified=False`).
- 2026-11-30: Target table lives in `targets.toml` (source of truth for alert thresholds). Unknown or ambiguous hardware is skipped and logged.
- 2026-11-30: Hosting = GitHub Actions on a public repo (free). Chosen over a Mac launchd job (needs Mac on) and a paid VPS (cost). Trade-off: schedule timing is best-effort.
- 2026-11-30: Deal labels use price bands scaled from the 9070 XT bands (POUNCE <= ~95.2% of target). Weighted 0–100 score deferred until benchmark data exists. Confidence is separate.
- 2026-12-03: Newegg, Micro Center and Reddit are not read directly (Cloudflare bot wall / robots.txt). Their deals are covered through DealNews and TechBargains feeds, which name the store. Same deal on several feeds = same CPU + GPU + whole-dollar price within 3 days.
