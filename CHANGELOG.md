# Changelog

## 2026-11-30: Slice 2, first deal notification
- `--max-price N` alerts on products at or below N; `--dry-run` prints instead; `--limit` caps alerts per run (default 5).
- `notify.py` posts to a Discord webhook from `DISCORD_WEBHOOK_URL` (.env, no new dependency). Error messages never include the URL.
- Verified live: one alert delivered to Evan's Discord. 7 new mocked tests (21 total).

## 2026-11-30: Slice 1, first working scraper
- Python 3.13 venv; deps pinned in requirements.txt (requests, beautifulsoup4, pytest).
- `python -m pc_deal_hunter` scrapes books.toscrape.com (practice site) and prints name, price, availability. Verified live: 20 products.
- 14 offline pytest tests against a local HTML fixture (in/out of stock, unknown availability, malformed price, broken card, failed request).
- Project docs, .gitignore, .env.example.
