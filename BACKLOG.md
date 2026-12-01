# Backlog

## Done
- **Slice 1, first working scraper** (2026-11-30). See CHANGELOG.
- **Slice 2, first deal notification** (2026-11-30). See CHANGELOG.
- **Slice 3, automated monitoring + no duplicate alerts** (2026-11-30). See CHANGELOG.

## Next: Slice 4, first real gaming PC source (pulled forward)
*Story:* As a shopper, I want real gaming PC deal posts checked automatically, so the alerts are about PCs, not practice books.
*Acceptance:*
- Adapter for r/buildapcsales (public RSS/JSON) returning `Product`s parsed from titles like "[Prebuilt] ... 9800X3D / 9070 XT ... $1,799".
- Filter by configurable search terms (9800X3D, 9070 XT, ...) and a USD max price.
- Prices from posts marked as unverified (a post is not a confirmed retailer price).
- Fixture tests from a saved feed; respect feed rate limits (>=5 min interval) and a descriptive User-Agent.
- First step: confirm Reddit's current RSS/API terms. Fallback: Slickdeals RSS.

## Then
5. Multiple known products (configurable URLs).
6. Price history (SQLite).
7. Deal scoring (POUNCE / WATCH / PASS vs. benchmark).
8. Multiple retailers (prefer official APIs, e.g. Best Buy Products API).
9. Cloud deployment ($0–$15/mo; ask before spending).
10. Reliability: retries, backoff, stale-data detection, logging.
11. Dashboard (optional). 12. AI analysis (optional).

Why pull the feed source forward: Evan's priority is seeing real gaming PC deals early, and feeds are the easiest legitimate source.
