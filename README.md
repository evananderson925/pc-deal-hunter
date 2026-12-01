# PC Deal Hunter

A personal tool that will watch gaming PC listings and deal feeds, score them against a benchmark machine, and send phone alerts. It never buys anything.

**Status:** Slices 1–3 done. It scrapes a practice site (books.toscrape.com), sends Discord alerts for items under a price threshold, and can run on a schedule without repeating alerts. No real retailer is monitored yet.

## Setup (macOS)

```bash
cd ~/Desktop/pc-deal-hunter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Discord alerts

Copy `.env.example` to `.env` and set `DISCORD_WEBHOOK_URL` (Discord: Server Settings → Integrations → Webhooks). `.env` is gitignored; the URL is never printed.

## Usage

```bash
python -m pc_deal_hunter                 # scrape books.toscrape.com page 1
python -m pc_deal_hunter --url <listing-url>   # another listing page on the same site
python -m pc_deal_hunter --max-price 15 --dry-run   # show alerts it would send
python -m pc_deal_hunter --max-price 15             # send them to Discord (max 5 per run, --limit N)
python -m pc_deal_hunter --max-price 15 --every 10 --quiet   # check every 10 min (Ctrl+C to stop)
pytest                                   # offline tests (no network, Discord mocked)
```

## Duplicate alerts

`.state/alerts.json` (gitignored) remembers the last price/availability per product. An alert is sent only for: a new deal, a price drop, back in stock, or dropping back under the threshold. A failed request changes nothing. A failed Discord send retries next check. Delete the file to reset. `--dry-run` never writes it.

The `--every` loop only runs while your Mac is awake and the terminal is open; cloud hosting is a later slice.

## Layout

```
pc_deal_hunter/
  models.py               Product + Availability (source-independent)
  http.py                 fetch_html(): timeouts, User-Agent, FetchError
  config.py               loads .env into environment variables
  notify.py               threshold check, alert text, Discord webhook POST
  state.py                alert memory + duplicate-alert rules
  sources/books_toscrape.py  practice adapter: HTML -> list[Product]
  __main__.py             CLI: prints a table
tests/fixtures/           saved HTML used by tests
```

How it works: `fetch_html` downloads the page (HTTP GET), BeautifulSoup turns the HTML into a searchable tree, CSS selectors like `article.product_pod .price_color` pick out each field, and the adapter normalizes them into `Product` objects.

