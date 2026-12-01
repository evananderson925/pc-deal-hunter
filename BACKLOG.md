# Backlog

## Done
- **Slice 1, first working scraper** (2026-11-30). See CHANGELOG.

## Next: Slice 2, first deal notification
*Story:* As a shopper, I want a Discord message when a product is at or below my price threshold, so I hear about deals without checking.
*Acceptance:*
- `DISCORD_WEBHOOK_URL` read from env (`.env`), never logged.
- Configurable threshold (CLI flag or small config file).
- Products at/below threshold produce one message each (name, price, availability, URL, timestamp).
- Webhook call is mocked in tests; one manual live send to Evan's server.
- `--dry-run` prints the message instead of sending.
*Needs from Evan:* a Discord webhook URL (Server Settings → Integrations → Webhooks), put in `.env`.

## Then
3. Automated monitoring: recurring checks + duplicate-alert suppression.
4. **First real source (recommended to pull forward):** r/buildapcsales via Reddit's public RSS/JSON feed, filtered by search terms (9800X3D, 9070 XT, ...). Feeds are a permitted, structured source and need no retailer scraping. Slickdeals RSS is a second option. Not yet verified: check current Reddit API/RSS terms and rate limits first.
5. Multiple known products (configurable URLs).
6. Price history (SQLite).
7. Deal scoring (POUNCE / WATCH / PASS vs. benchmark).
8. Multiple retailers (prefer official APIs, e.g. Best Buy Products API).
9. Cloud deployment ($0–$15/mo; ask before spending).
10. Reliability: retries, backoff, stale-data detection, logging.
11. Dashboard (optional). 12. AI analysis (optional).

Why pull the feed source forward: Evan's priority is seeing real gaming PC deals early, and feeds are the easiest legitimate source.
