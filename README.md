# Best price (Meilleur prix) for Harness Maxxing

![banner](assets/banner.webp)

A page for [Harness Maxxing](https://harness-maxxing.com) that compares the **total price (shipping included)** of a product across French shops, flags suspicious offers, and watches products for price drops.

*Français : page Harness Maxxing qui compare le prix total (port compris) d'un produit chez plusieurs revendeurs français, repère les offres suspectes et suit les baisses de prix. L'interface est en français.*

| Light | Dark |
|---|---|
| ![light](assets/shot-light.webp) | ![dark](assets/shot-dark.webp) |

## Features

- One search queries **Bing Shopping, Cdiscount, Google Shopping, LDLC, Rue du Commerce, E.Leclerc and Boulanger** and merges the offers, sorted by total price.
- Optional **web search by a Claude agent** (`prix-web`) that reads many more retailers: slower (2 to 5 min), costs about $0.3-1 per search, capped at 15 per day. The cap is shared by the page and the price watches, and the checkbox is off by default.
- **Smart ranking**: new / used / refurbished detection, and offers flagged (not deleted) when they look like an accessory, a subscription bundle, a low-end marketplace (AliExpress, Temu...) or an abnormally low price. Filters, median, best total, one offer per seller.
- **Watches**: follow a product with a price threshold. A cron job posts to the Harness notifications feed when the best total goes under the threshold or drops by at least 5 %.
- Search history, light and dark themes, French UI.

## Requirements

- Harness Maxxing with the page-extension feature.
- `scrapling-python` on the server (skill `web-scraping`), found in `PATH`, or set `PRIX_PYTHON`.
- The `maxxing` CLI (feed alerts, agent runs).
- No key, no account, no API token.

## Install

```bash
git clone https://github.com/T4nguy01/harness-prix <workspace>/extensions/prix
curl -s -X POST <ui>/api/extensions/reload      # or restart the service
```

Optional parts:

1. **Watch cron** (shell job): `python3 <workspace>/extensions/prix/check.py` every 6 hours. `--dry` prints without posting. `PRIX_STATE` changes the state folder (default `/var/lib/claude-maxxing/extensions/prix`).
2. **Web search agent**: create an agent named `prix-web` in a topic of your choice, copy `agent/prix-web/CLAUDE.md` into it, allow **only** `WebSearch`, `WebFetch` and `Write(<agent folder>/out/**)` (no Read, no Bash, no browser). Without it the three built-in sources still work; leave the "search the web" box unticked.

## Deep search button

Under the results, **Deep search (Claude + browser)** opens a normal Harness session in the `general/inbox` topic with a prepared prompt. Unlike the web checkbox, this session uses the full Claude Code tools (WebSearch and the browser), is **not** covered by the 15/day cap and costs tokens like any session. Edit the prompt in the session before sending if you want to narrow it.

## What it sends, and where

- Your search text goes to `bing.com`, `cdiscount.com`, `google.com`, `ldlc.com`, `rueducommerce.fr`, `e.leclerc` and `boulanger.com` (public result pages, no login), fetched from your server.
- With the web option ticked, the product name goes to Claude (your Harness agent), which browses retailer sites.
- Alerts go to your own Harness feed. Nothing else leaves the server, and there is no analytics.
- State (history, watches, results) stays in the extension's state folder. Page contents are treated as data: URLs must be `https`, text is cleaned, files are size-limited.

This extension **runs code on your server** (`api.py`, `worker.py`, `check.py`, `prix_common.py`, all short, stdlib plus Scrapling). Read it before installing.

## Limits

- **Terms of use**: Google Shopping and Cdiscount are fetched with a stealth browser (Scrapling `StealthyFetcher`) that hides that it is automated. This goes against those sites' terms of service and your server's IP can be blocked. Use at your own risk; the other sources use plain HTTP.
- Price watches that tick "web" start the paid agent at most once per 20 h per watch, count in the same 15/day cap, and are not retried after a failure.
- It scrapes public pages: a shop can block or change its layout, and a failing source is reported without breaking the search.
- Prices are indicative; always check the retailer's page. The tool never buys anything.
- Shops and rules are French-oriented (`.fr` shops, euro prices).

## Remove

Delete `<workspace>/extensions/prix`, the "Prix suivis" cron job, the `prix-web` agent and the state folder.

## Development

```bash
python3 -I tests/test_prix_common.py
```

See [CHANGELOG.md](CHANGELOG.md). MIT license.

## Agent web (sécurité)

L'agent `prix-web` lit des pages web non fiables : mets-le en mode **Protégé** (sandbox), navigateur coupé, avec la liste des
domaines de revendeurs qu'il peut lire. Comme il ne peut écrire que dans son dossier, indique ce dossier dans
`<état>/settings.json` : `{"web_out": "/chemin/agents/prix-web/out"}` (créer `out/`). Sans ce réglage, il écrit dans le dossier d'état.
Toute sortie de l'agent est de toute façon revalidée par l'addon (texte nettoyé, URL https publiques, prix bornés).
