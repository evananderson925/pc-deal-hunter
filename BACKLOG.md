# Backlog

## Done
- **Slice 1, first working scraper** (2026-11-30). See CHANGELOG.
- **Slice 2, first deal notification** (2026-11-30). See CHANGELOG.

## Next: Slice 3, automated monitoring + no duplicate alerts
*Story:* As a shopper, I want checks to run on a schedule and only alert me once per deal, so I'm not spammed.
*Acceptance:*
- `--every MINUTES` loop (or a cron/launchd entry) runs the check repeatedly.
- Small local state file (JSON) records what was alerted (product URL + price + availability).
- Re-alert only on meaningful change: new deal, price drop, back in stock.
- Failed requests are logged and never trigger "out of stock" or alerts.
- Tests for the dedupe rules with fixtures.

## Then
4. **First real source (recommended to pull forward):** r/buildapcsales via Reddit's public RSS/JSON feed, filtered by search terms (9800X3D, 9070 XT, ...). Feeds are a permitted, structured source and need no retailer scraping. Slickdeals RSS is a second option. Not yet verified: check current Reddit API/RSS terms and rate limits first.
5. Multiple known products (configurable URLs).
6. Price history (SQLite).
7. Deal scoring (POUNCE / WATCH / PASS vs. benchmark).
8. Multiple retailers (prefer official APIs, e.g. Best Buy Products API).
9. Cloud deployment ($0–$15/mo; ask before spending).
10. Reliability: retries, backoff, stale-data detection, logging.
11. Dashboard (optional). 12. AI analysis (optional).

Why pull the feed source forward: Evan's priority is seeing real gaming PC deals early, and feeds are the easiest legitimate source.
