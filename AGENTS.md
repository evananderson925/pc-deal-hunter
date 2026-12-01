# Instructions for future coding sessions

Read PROJECT_CONTEXT.md (requirements, benchmark, rules) and BACKLOG.md (next slice) first.

- Work in ~30-minute vertical slices. Each ends working, tested, documented, committed.
- Python 3.13, venv at `.venv`. Run `pytest` before committing. Add deps to requirements.txt (pinned).
- Keep site-specific parsing in `pc_deal_hunter/sources/<site>.py` as a pure `parse_*(html) -> list[Product]` plus a thin `scrape()`. Test parsers against fixtures in `tests/fixtures/`; tests must not hit the network.
- Never treat a failed request or unrecognized text as out of stock: use `FetchError` / `Availability.UNKNOWN`. Missing price is `None`, never 0.
- Every request uses `http.fetch_html` (timeout + User-Agent). Respect robots.txt, ToS, rate limits. Do not bypass CAPTCHAs or anti-bot measures.
- Secrets only via env vars (`.env`, gitignored). Never print them.
- Ask the user before: system-level installs, paid services, destructive changes, changes outside this folder.
- Update CHANGELOG.md and BACKLOG.md at the end of each slice.
