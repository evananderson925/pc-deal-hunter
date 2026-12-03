# PC Deal Hunter

A personal tool that will watch gaming PC listings and deal feeds, score them against a benchmark machine, and send phone alerts. It never buys anything.

**Status:** Slices 1–8 done; runs every 10 minutes on GitHub Actions and labels deals POUNCE / WATCH / PASS. It watches three deal feeds (Slickdeals frontpage, DealNews Computers, TechBargains) for gaming PCs matching `search_terms.txt`, detects each deal's CPU/GPU, alerts when the price beats that combo's target in `targets.toml`, and can run on a schedule without repeating alerts. The books.toscrape.com practice source is still available.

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

## Watching real gaming PC deals

```bash
python -m pc_deal_hunter --source slickdeals --every 10 --quiet   # uses targets.toml per CPU/GPU
python -m pc_deal_hunter --source slickdeals --max-price 2099      # one flat threshold instead
python -m pc_deal_hunter --source slickdeals --all     # see everything in the feed, unfiltered
python -m pc_deal_hunter --source dealnews --dry-run    # DealNews Computers feed (names the store, e.g. Newegg)
python -m pc_deal_hunter --source techbargains --dry-run  # TechBargains feed (~600 tech deals)
```

Edit `search_terms.txt` to change which PCs count (one term per line; every word must appear in the title). Edit `targets.toml` to change the target price for each CPU + GPU combo. Deals whose combo isn't in the table, or whose title lists several CPUs/GPUs, are logged and never alerted on (hardware is never guessed).

Limits (be aware): the feed only holds the ~25 newest Slickdeals *frontpage* deals, so it catches big, popular PC deals, not every listing. Prices come from deal titles and are marked **unverified** (could be expired or need a coupon). Stock is always `unknown` from this source. Checks are capped at one per 5 minutes.

DealNews and TechBargains work the same way (unverified prices, stock unknown) but cover deals the Slickdeals frontpage misses, including Newegg and Micro Center, and show the store in the alert. The same deal seen on two feeds alerts once: deals match on CPU + GPU + whole-dollar price for 3 days (`.state/alerts-fingerprints.json`). Newegg, Micro Center and Reddit can't be read directly (Cloudflare bot check / robots.txt), so we don't.

Why not Reddit r/buildapcsales: Reddit's robots.txt disallows all automated access (checked 2026-11-30). Its official API would need you to register an app (free for personal use, terms to be checked).

## Running in the cloud (GitHub Actions)

`.github/workflows/check-deals.yml` runs the Slickdeals and DealNews checks every 10 minutes (TechBargains every other run, since its feed is large) on GitHub's servers, free (public repo), even when the Mac is off.

- The webhook comes from the repo secret `DISCORD_WEBHOOK_URL` (Settings → Secrets and variables → Actions). It is never in the code or logs.
- Alert memory is kept between runs in the Actions cache, so deals aren't re-alerted.
- Run a check now: repo → Actions → Check deals → Run workflow. Tick **Only send a test message** to just test Discord (`python -m pc_deal_hunter --test-alert` does the same locally). Pause: same page → ⋯ → Disable workflow.
- GitHub's timer is best-effort: runs may come late or be skipped at busy times.
- GitHub turns off scheduled workflows after 60 days with no commits in a public repo; it emails first. Push any commit or re-enable it on the Actions page.
- `tests.yml` runs pytest on every push.

## Deal labels

Each PC alert gets a deal label and a separate data-confidence level.

- **POUNCE** (pings `@here`): at least ~4.8% under target ("Excellent"), or ~14% under ("Phenomenal").
- **WATCH**: at or just under target.
- **PASS**: over target (only shown by `--max-price` overrides; normal alerts fire at or below target).
- Bands are the 9800X3D + 9070 XT bands from PROJECT_CONTEXT.md, scaled to each combo's target.
- **Data confidence**: High (verified price, in stock), Medium (feed price or unknown stock), Low (hardware unclear or listed out of stock).
- Turn off the ping: set `POUNCE_MENTION=none` in `.env`, or a repo variable `POUNCE_MENTION` = `none` for GitHub.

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
  sources/slickdeals.py   Slickdeals frontpage RSS -> list[Product] (unverified prices)
  sources/dealnews.py     DealNews Computers RSS (structured price + store)
  sources/techbargains.py TechBargains RSS (store name + direct store link)
  sources/feedutil.py     shared price/URL helpers for feeds
  search_terms.py         title keyword matching (reads search_terms.txt)
  hardware.py             CPU/GPU detection + target price lookup (reads targets.toml)
  scoring.py              POUNCE/WATCH/PASS bands + data confidence
  __main__.py             CLI: prints a table
tests/fixtures/           saved HTML used by tests
```

How it works: `fetch_html` downloads the page (HTTP GET), BeautifulSoup turns the HTML into a searchable tree, CSS selectors like `article.product_pod .price_color` pick out each field, and the adapter normalizes them into `Product` objects.

