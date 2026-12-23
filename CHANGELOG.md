# Changelog

## Unreleased (frontend)
- Price watches share the 15/day paid-agent cap, no retry after a failed web run; web option off by default for new watches.
- `prix-web` agent restricted to WebSearch, WebFetch and Write in its output folder (no Read).
- Stealth browser removed: Google Shopping and Cdiscount use plain requests like the other shops; a shop that refuses with an HTTP error is reported as failed.
- `check.py --dry` starts no web agent, uses no web search quota, writes nothing to the state folder and posts nothing.
- Shop requests are plain requests with a User-Agent that names the tool; no browser imitation.
- README documents `web_out` in `settings.json` and the optional `prix-web` agent, which ships with no agent in this repository.
- UI in French and English (follows the app language).
- The paid web search checkbox is now off by default and remembered.
- Offers with unknown shipping no longer win ties; the best-total card warns when shipping is unknown; median is computed on totals.
- Keyboard focus is kept on sortable headers and source chips after a re-render; the hidden best-total card no longer shows empty.
- Polling: tolerates 3 network errors, slows down in a hidden tab, stops after the page is left. Previous results are kept when a search is refused.
- Alert threshold accepts cents; the "title words" filter reports how many offers it dropped.
- Deep search opens a session in the default `general/inbox` topic (exists on every install).

## 0.1.0
- First public version: 3-source search, optional web agent, ranking and flags, watches with feed alerts.
- Hardening: NaN threshold, detached agent, 240 s search timeout, state cleanup, size-limited JSON, `https` URLs only, per-day cap and cooldown for web searches, file lock for the cron.
- Python interpreter configurable (`PRIX_PYTHON`), helper module renamed `prix_common` to avoid clashing with other extensions.
