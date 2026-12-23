# Best price for Harness Maxxing

Compares the total price, shipping included, of a product across French shops. It flags suspicious offers and watches products for price drops. It is a page for [Harness Maxxing](https://harness-maxxing.com).

## What it does

- Searches Bing Shopping, LDLC, Rue du Commerce, E.Leclerc, Cdiscount, Google Shopping and Boulanger in one query, then sorts the offers by total price. It reads the public pages with plain requests.
- Flags, without deleting, offers that look like accessories, subscription bundles, low-end marketplaces or abnormally low prices.
- Watches a product with a price threshold. A cron job posts to the Harness feed when the best total drops under it.
- Optional: a Claude agent named `prix-web` searches more retailers. No agent ships with this repository: you create it (see Install). It is slower, uses paid Claude tokens, is off by default and is capped at 15 searches per day. Without that agent, the option adds no offers.
- **Deep search** (button): opens a Claude session that can use WebSearch and the Harness Browser, with the sign-ins of that browser, on shops such as Amazon and Google. You start it by hand, and it costs tokens.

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

1. **Watch job**: run `python3 <workspace>/extensions/prix/check.py` every 6 hours. `--dry` queries the shops and prints what would be posted. It writes nothing, posts nothing, starts no agent and uses no search quota. `PRIX_STATE` sets the state folder (default `/var/lib/claude-maxxing/extensions/prix`).
2. **Web search agent (optional)**: create an agent named `prix-web`, copy `agent/prix-web/CLAUDE.md` into its folder, and allow only `WebSearch`, `WebFetch` and writes to its `out/` folder. The agent writes its result to `<state>/web-<id>.json`. Set `"web_out"` in `<state>/settings.json` to an absolute path of an existing folder (not a symbolic link), for example the agent's `out/` folder, when the agent can only write to its own folder.

## Data and privacy

- Your search text goes to the public result pages of the shops above, fetched from your server with plain requests and a User-Agent that names the tool.
- Deep search sends your query to a Claude session, which can open pages in the Harness Browser.
- With the web option on, the product name goes to your Claude agent.
- Alerts go to your own Harness feed. Nothing else leaves the server.
- The code runs on your server. Read it before you install it.

## Limits

- The tool does not bypass bot protection. A shop that refuses a request with an HTTP error is reported as failed, and the other shops still answer. A shop that answers with a block page and HTTP 200 shows 0 offers, with no error.
- Test of 2026-12-23 with plain requests: Bing Shopping, LDLC, Rue du Commerce and E.Leclerc gave offers. Cdiscount answered HTTP 403, Boulanger HTTP 400. Google Shopping answered, but its page held no offer, so it shows 0 offers and no error. These results change when the shops change.
- A shop can change its layout or block the page. A failing source is reported, and the search goes on.
- Prices are indicative. Check the shop's page before you buy. The tool never buys anything.

## Remove

Delete `<workspace>/extensions/prix`, the watch job, the `prix-web` agent and the state folder.

## Development

```bash
python3 -I tests/test_prix_common.py
python3 -I tests/test_check_dry.py
python3 -I -m py_compile api.py check.py worker.py prix_common.py
```

See [CHANGELOG.md](CHANGELOG.md). MIT license, see [LICENSE](LICENSE).
