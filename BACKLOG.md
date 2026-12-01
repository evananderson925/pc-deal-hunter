# Backlog

## Done
- **Slice 1, first working scraper** (2026-11-30). See CHANGELOG.
- **Slice 2, first deal notification** (2026-11-30). See CHANGELOG.
- **Slice 3, automated monitoring + no duplicate alerts** (2026-11-30). See CHANGELOG.
- **Slice 4, first real source: Slickdeals frontpage feed** (2026-11-30). See CHANGELOG.
- **Slice 5, hardware-aware target prices** (2026-11-30). See CHANGELOG.
- **Slice 6, cloud runs on GitHub Actions** (2026-11-30). See CHANGELOG. (Replaced the planned Mac background job.)

## Next: Slice 7, deal scoring (POUNCE / WATCH / PASS)
*Story:* As a shopper, I want each alert labeled POUNCE, WATCH, or PASS, so I know at a glance whether to act now.
*Acceptance:*
- Uses the 9800X3D + 9070 XT price bands from PROJECT_CONTEXT.md, scaled per combo from targets.toml.
- Separate "data confidence" (feed price unverified, stock unknown, hardware detected?) from deal quality.
- POUNCE alerts stand out in Discord (e.g. @here mention, configurable).
- Fixture tests for each band.

## Candidates after that
- Known-product monitoring through the Best Buy Products API (Slate SKU 6631782). Needs a free developer key from Evan; access terms not yet checked.
- Reddit r/buildapcsales through the official OAuth API (Evan would register a free personal app; check terms first).

## Then
5. Multiple known products (configurable URLs).
6. Price history (SQLite).
7. Deal scoring (POUNCE / WATCH / PASS vs. benchmark).
8. Multiple retailers (prefer official APIs, e.g. Best Buy Products API).
9. Exact 5-minute checks on a small paid server (~$4–6/mo) only if GitHub's timing proves too slow; needs Evan's approval.
10. Reliability: retries, backoff, stale-data detection, logging.
11. Dashboard (optional). 12. AI analysis (optional).

Why pull the feed source forward: Evan's priority is seeing real gaming PC deals early, and feeds are the easiest legitimate source.
