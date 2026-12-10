# Best price for Harness Maxxing

Compares the total price, shipping included, of a product across French shops. It flags suspicious offers and watches products for price drops. It is a page for [Harness Maxxing](https://harness-maxxing.com).

## What it does

- Searches Bing Shopping, Cdiscount, Google Shopping, LDLC, Rue du Commerce, E.Leclerc and Boulanger in one query, then sorts the offers by total price.
- Flags, without deleting, offers that look like accessories, subscription bundles, low-end marketplaces or abnormally low prices.
- Watches a product with a price threshold. A cron job posts to the Harness feed when the best total drops under it.
- Optional: a Claude agent (`prix-web`) searches more retailers. It is slower and costs tokens, so it is off by default and capped at 15 searches per day.

## Requirements

- Harness Maxxing with page extensions.
- `scrapling-python` on the server, in `PATH`, or set `PRIX_PYTHON`.
- No account and no API key.

## Install

```bash
git clone https://github.com/T4nguy01/harness-prix <workspace>/extensions/prix
```

Then reload the extensions from the Harness UI, or restart the service.

Optional:

1. **Watch job**: run `python3 <workspace>/extensions/prix/check.py` every 6 hours. Add `--dry` to print without posting. `PRIX_STATE` sets the state folder.
2. **Web search agent**: create an agent named `prix-web`, copy `agent/prix-web/CLAUDE.md` into its folder, and allow only `WebSearch`, `WebFetch` and writes to its `out/` folder.

## Data and privacy

- Your search text goes to the public result pages of the shops above, fetched from your server.
- With the web option on, the product name goes to your Claude agent.
- Alerts go to your own Harness feed. Nothing else leaves the server.
- The code runs on your server. Read it before you install it.

## Limits

- Google Shopping and Cdiscount are fetched with a stealth browser. This goes against those sites' terms of use, and your server's IP may be blocked. Use it at your own risk.
- A shop can change its layout or block the page. A failing source is reported, and the search goes on.
- Prices are indicative. Check the shop's page before you buy. The tool never buys anything.

## Remove

Delete `<workspace>/extensions/prix`, the watch job, the `prix-web` agent and the state folder.

## Development

```bash
python3 -I tests/test_prix_common.py
python3 -I -m py_compile api.py check.py worker.py prix_common.py
```

See [CHANGELOG.md](CHANGELOG.md). MIT license, see [LICENSE](LICENSE).
