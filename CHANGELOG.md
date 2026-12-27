# Changelog

## 0.2.0 (2026-12-28)

- Rewrite of the search: the sources run in parallel (three at a time), each result shows as soon as it arrives, and a short cache (10 minutes) reuses a result for the same query.
- Unknown shipping is shown as "port inconnu" and is never counted as free. An alert on such an offer says "total non certifié".
- Settings: turn each source on or off.
- Watches: edit the threshold and condition, pause and resume, read the history.
- Duplicate offers are grouped. Accessories, bundles, refurbished goods and suspicious prices stay visible but do not win the best price.
- Removed the `prix-web` agent, the "Deep search" button and the `web_out` setting. Existing watches keep working; the cron job is unchanged.
- Interface: clearer first start in French and English, light and dark themes, keyboard focus, labels for screen readers, widths 320 to 1280 px.
- Fixes: special characters in LDLC and Rue du Commerce searches; a failed feed post is retried; a source without offers shows "no offer found" instead of "blocked"; "Search again" skips the 10-minute cache; immediate error when `scrapling-python` is missing; an unreadable `watches.json` is set aside; suspicious offers never win the best total.
- `check.py --dry` no longer queries the shops.
- Tests: the web-agent tests are gone; new tests cover paused watches, unknown shipping, duplicate grouping and the source filter.

Known limit: the threshold quoted in an alert message is rounded to the euro.

## 0.1.0

- First public version: seven shops, watches, feed alerts, `check.py --dry`.
