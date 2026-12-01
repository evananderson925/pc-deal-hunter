# Backlog

## Done
- **Slice 1, first working scraper** (2026-11-30). See CHANGELOG.
- **Slice 2, first deal notification** (2026-11-30). See CHANGELOG.
- **Slice 3, automated monitoring + no duplicate alerts** (2026-11-30). See CHANGELOG.
- **Slice 4, first real source: Slickdeals frontpage feed** (2026-11-30). See CHANGELOG.
- **Slice 5, hardware-aware target prices** (2026-11-30). See CHANGELOG.

## Next: Slice 6, run without the terminal open (Mac background job)
*Story:* As a shopper, I want checks to keep running after I close the terminal, so I don't miss deals overnight while my Mac is on.
*Acceptance:*
- A macOS launchd job (user-level, in ~/Library/LaunchAgents, so ask Evan first) runs one check every 10 minutes.
- Logs to a file in the project; README shows how to start, stop, and check it.
- Cloud hosting stays a later slice (cost discussion first).

Alternative Slice 6: deal scoring (POUNCE/WATCH/PASS) on top of the target table.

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
