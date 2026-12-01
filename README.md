# PC Deal Hunter

A personal tool that will watch gaming PC listings and deal feeds, score them against a benchmark machine, and send phone alerts. It never buys anything.

**Status:** Slice 1 done. It scrapes a practice site (books.toscrape.com). No real retailer is monitored yet.

## Setup (macOS)

```bash
cd ~/Desktop/pc-deal-hunter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python -m pc_deal_hunter                 # scrape books.toscrape.com page 1
python -m pc_deal_hunter <listing-url>   # another listing page on the same site
pytest                                   # offline tests using local HTML fixtures
```

## Layout

```
pc_deal_hunter/
  models.py               Product + Availability (source-independent)
  http.py                 fetch_html(): timeouts, User-Agent, FetchError
  sources/books_toscrape.py  practice adapter: HTML -> list[Product]
  __main__.py             CLI: prints a table
tests/fixtures/           saved HTML used by tests
```

How it works: `fetch_html` downloads the page (HTTP GET), BeautifulSoup turns the HTML into a searchable tree, CSS selectors like `article.product_pod .price_color` pick out each field, and the adapter normalizes them into `Product` objects.

`scraper.js` is an empty leftover file from before the Python project; it is unused.
