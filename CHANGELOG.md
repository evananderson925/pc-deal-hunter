# Changelog

## 2026-11-30: Slice 1, first working scraper
- Python 3.13 venv; deps pinned in requirements.txt (requests, beautifulsoup4, pytest).
- `python -m pc_deal_hunter` scrapes books.toscrape.com (practice site) and prints name, price, availability. Verified live: 20 products.
- 14 offline pytest tests against a local HTML fixture (in/out of stock, unknown availability, malformed price, broken card, failed request).
- Project docs, .gitignore, .env.example.
