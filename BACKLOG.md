# Backlog

## Done
- **Slice 1, first working scraper** (2026-11-30). See CHANGELOG.
- **Slice 2, first deal notification** (2026-11-30). See CHANGELOG.
- **Slice 3, automated monitoring + no duplicate alerts** (2026-11-30). See CHANGELOG.
- **Slice 4, first real source: Slickdeals frontpage feed** (2026-11-30). See CHANGELOG.

## Next: Slice 5, hardware-aware target prices
*Story:* As a shopper, I want each deal compared to the target price for its CPU/GPU combo, so a 9070 GRE PC at $1,900 doesn't alert just because it's under $2,099.
*Acceptance:*
- Target table from PROJECT_CONTEXT.md in a config file (e.g. `targets.toml`), editable.
- Extract CPU and GPU from deal titles (reuse search_terms normalization).
- Alert when price <= the matched combo's target; `--max-price` stays as an override.
- Alert text shows detected CPU/GPU, target, and savings; unknown hardware is flagged, not guessed.
- Fixture tests for extraction and target matching.

## Candidates after that
- Known-product monitoring through the Best Buy Products API (Slate SKU 6631782). Needs a free developer key from Evan; access terms not yet checked.
- Reddit r/buildapcsales through the official OAuth API (Evan would register a free personal app; check terms first).

## Then
5. Multiple known products (configurable URLs).
6. Price history (SQLite).
7. Deal scoring (POUNCE / WATCH / PASS vs. benchmark).
8. Multiple retailers (prefer official APIs, e.g. Best Buy Products API).
9. Cloud deployment ($0–$15/mo; ask before spending).
10. Reliability: retries, backoff, stale-data detection, logging.
11. Dashboard (optional). 12. AI analysis (optional).

Why pull the feed source forward: Evan's priority is seeing real gaming PC deals early, and feeds are the easiest legitimate source.
