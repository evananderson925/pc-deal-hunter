# Changelog

## 2026-12-03: Slice 8, more free deal sources + cross-source dedupe
- New sources: DealNews Computers RSS (`--source dealnews`, structured price + store) and TechBargains RSS (`--source techbargains`, store + direct store link). Both allowed by robots.txt; both carry Newegg and Micro Center deals.
- Alerts now show the store when the feed names it (`Product.retailer`).
- Cross-source dedupe: a deal with the same CPU + GPU + whole-dollar price already alerted from another link in the last 3 days is skipped (`.state/alerts-fingerprints.json`).
- Workflow checks all three feeds each run (TechBargains ~every 20 min); one failing source no longer skips the others.
- Checked from GitHub Actions and ruled out: Reddit r/buildapcsales RSS (robots.txt `Disallow: /`, feed returns 404 to Actions), Newegg and Micro Center (Cloudflare bot challenge on every page; not bypassed), Ben's Bargains (robots.txt unreadable behind Cloudflare).
- 12 new tests (82 total). Verified live from GitHub Actions: Slickdeals 25 items, DealNews 44, TechBargains 600; all parsed, 0 matching target PCs at the time.

## 2026-11-30: Slice 7, deal scoring + test alert
- `scoring.py`: POUNCE / WATCH / PASS from the PROJECT_CONTEXT price bands, scaled per target; separate data confidence (High / Medium / Low with reasons).
- PC alerts show label, band, % under target, and confidence. POUNCE alerts ping `@here` (configurable `POUNCE_MENTION`); deal titles can never trigger pings.
- `--test-alert` and a "test alert" option on the GitHub "Run workflow" button.
- Decision: the spec's weighted 0–100 score is deferred until we have reliable benchmark data; bands are used instead.
- 13 new tests (70 total).

## 2026-11-30: Slice 6, cloud runs on GitHub Actions
- `check-deals.yml`: Slickdeals check every 10 min (plus manual "Run workflow"), webhook from repo secret, alert state persisted in the Actions cache, one run at a time.
- Feed outages don't fail the job; Discord failures do.
- `tests.yml`: pytest on every push.
- Repo: https://github.com/evananderson925/pc-deal-hunter (public).

## 2026-11-30: Slice 5, hardware-aware target prices
- `targets.toml` holds the CPU/GPU target table (stdlib tomllib, no new dependency).
- `hardware.py` detects CPU/GPU from titles; titles listing several options are flagged, never guessed.
- Slickdeals alerts now use the matched combo's target; `--max-price` still overrides. Alerts show detected hardware.
- 10 new tests (57 total). Verified live against the feed (0 PCs listed at the time) and with a dry run on the fixture.

## 2026-11-30: Slice 4, first real gaming PC source (Slickdeals)
- `--source slickdeals` reads the Slickdeals Frontpage RSS feed (stdlib XML parser, no new dependency) and keeps deals matching `search_terms.txt`.
- Prices parsed from `$` amounts in titles and marked unverified; availability always unknown; tracking params stripped from links.
- Per-source minimum interval (Slickdeals: 5 min). `--all` shows the unfiltered feed.
- Reddit skipped: robots.txt disallows all bots. Slickdeals search-RSS skipped: disallowed by robots.txt.
- 13 new tests (47 total). Verified live: feed fetched and parsed (25 items, 0 matching PCs at the time).

## 2026-11-30: Slice 3, automated monitoring + no duplicate alerts
- `--every MINUTES` repeats the check (min 1 minute); errors are logged and monitoring continues.
- `.state/alerts.json` remembers alerts; re-alerts only on new deal, price drop, back in stock, or re-crossing the threshold.
- Failed requests leave state untouched; failed sends retry next check; `--limit` overflow waits for the next check; dry runs don't save state.
- Removed unused scraper.js. 13 new tests (34 total). Verified live: second identical run sent 0 alerts; loop ran 2 checks 1 minute apart.

## 2026-11-30: Slice 2, first deal notification
- `--max-price N` alerts on products at or below N; `--dry-run` prints instead; `--limit` caps alerts per run (default 5).
- `notify.py` posts to a Discord webhook from `DISCORD_WEBHOOK_URL` (.env, no new dependency). Error messages never include the URL.
- Verified live: one alert delivered to Evan's Discord. 7 new mocked tests (21 total).

## 2026-11-30: Slice 1, first working scraper
- Python 3.13 venv; deps pinned in requirements.txt (requests, beautifulsoup4, pytest).
- `python -m pc_deal_hunter` scrapes books.toscrape.com (practice site) and prints name, price, availability. Verified live: 20 products.
- 14 offline pytest tests against a local HTML fixture (in/out of stock, unknown availability, malformed price, broken card, failed request).
- Project docs, .gitignore, .env.example.
