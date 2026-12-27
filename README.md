# Best price for Harness Maxxing

![Best price in Harness Maxxing](assets/banner.jpg)

Compares the price of a product across seven French shops. Shipping is known for one case only: a Cdiscount offer showing free delivery. It groups duplicate offers, marks accessories, bundles, refurbished goods and suspicious prices, and can watch a product and post a feed alert when the total drops below a threshold you set.

[Version française plus bas](#en-français).

![Desktop page, dark theme](assets/shot-page.jpg)

![Phone layout, 390 px](assets/shot-mobile.jpg)

## What it does

- Searches Bing Shopping, Cdiscount, Google Shopping, LDLC, Rue du Commerce, E.Leclerc and Boulanger. The sources run in parallel, three at a time, and each one shows up as soon as it answers.
- Shows a total price. **Only a Cdiscount offer showing free delivery has a known shipping cost.** Every other price, from every source, excludes shipping and is marked "shipping unknown" ("port inconnu" in French). Unknown shipping is never counted as free.
- Separates accessories, bundles, refurbished offers and suspiciously low prices. Flagged offers stay visible, but they do not win the "best price" slot.
- Groups identical offers (same title, price and seller).
- Reuses a result for the same query for 10 minutes, to limit requests to the shops.
- Lets you turn each source on or off in Settings.
- Watches a product with a price threshold. You can edit it, pause it, resume it, delete it, and read its history.
- Posts an alert to the Harness feed when the best total for a watch falls under its threshold.

## What it does not do

- It does not bypass anti-bot protection and does not use a stealth browser. A shop that blocks plain requests is reported as blocked, with no offers from that shop.
- It does not buy anything and does not log into any shop.

## Install

Run these commands on the server. `$HOME/maxxing` is the default Harness workspace; use the `extensions` folder of your own instance if it differs.

```
git clone https://github.com/T4nguy01/harness-prix "$HOME/repos/harness-prix"
ln -s "$HOME/repos/harness-prix" "$HOME/maxxing/extensions/prix"
"$(scrapling-python -c 'import sys; print(sys.executable)')" -m pip install "scrapling[fetchers]>=0.5.4"
```

Then reload extensions in Harness. The page is named "Best price" (English) or "Meilleur prix" (French). No configuration file is needed: all sources are on at first start.

- The minimum tested Scrapling version is 0.5.4.
- `PRIX_PYTHON` (optional): path of a Python interpreter that has Scrapling, used instead of `scrapling-python`. Set it for both the Harness server and the scheduled task. Without `scrapling-python`, install the package with that interpreter's `pip`.
- `PRIX_STATE` (optional): state folder read by `check.py`. It must be the same folder as the one the page uses.

## First watch

1. Search for a product on the page, press "Track price", set a threshold, then press "Track".
2. Check it with `python3 "$HOME/maxxing/extensions/prix/check.py" --dry`. It lists the watches that would be checked. It sends no request to the shops, writes nothing and posts no alert.

## Scheduled task

Watches are checked by `check.py`, without arguments, every six hours:

```
25 */6 * * * /usr/bin/python3 <path>/check.py
```

Replace `<path>` with the full path of the extension folder. In Harness, add it as a server-side shell scheduled task named "Prix · suivi des prix · 6 h".

## Settings and files

The state folder is `/var/lib/claude-maxxing/extensions/prix/`. Files:

- `settings.json`: `{"sources": ["bing", "cdiscount", "google", "ldlc", "rueducommerce", "leclerc", "boulanger"]}`. Remove a name to turn that source off. An empty or invalid list means all sources.
- `watches.json`: the price watches, with their threshold, condition, pause state and last 60 totals.
- `history.json`: the last 20 queries.
- `search-<id>.json`: one result file per search, kept for the cache.

Files are private (mode 0600, folder 0700).

## Watches and alerts

`check.py` skips paused watches. After an alert, a watch alerts again when the total falls at least 5 % below it, or after the total went back above the threshold. If posting to the feed fails, the alert is tried again at the next check. Alerts are written in French; when shipping is unknown they end with "port inconnu, total non certifié" (shipping unknown, total not certified).

If `watches.json` cannot be read, it is renamed to `watches.json.corrompu-YYYYMMDD` and the list starts empty.

## Tests

```
python3 -I tests/test_prix_common.py
python3 -I tests/test_check_dry.py
python3 -I -m py_compile api.py check.py worker.py prix_common.py
node --check page.js
```

The first three checks run in GitHub Actions (`.github/workflows/tests.yml`). `node --check` is not in the workflow yet. The tests make no network request.

## Limits

- The shops change their pages. A change can make a source return zero offers. The page then shows "no offer found" for that source ("aucune offre trouvée" in French). A refusal or a block page is shown as "blocked" ("bloquée").
- Shipping: only free delivery shown by Cdiscount is read. All other offers show "shipping unknown" and their price excludes shipping.
- Speed depends on the shops. On a Raspberry Pi, one check of all seven sources took 11.7 s (28/12/2026). Before version 0.2.0, the sources ran one by one: a median of 31.6 s over 20 searches.

## En français

**Port.** Seule une offre Cdiscount affichant la livraison gratuite a un port connu. Tous les autres prix, quelle que soit la source, sont hors port et marqués « port inconnu ». Un port inconnu n'est jamais compté comme gratuit. Une alerte sur une telle offre se termine par « port inconnu, total non certifié ».

**Installation.** Sur le serveur (`$HOME/maxxing` est l'espace de travail Harness par défaut ; prenez le dossier `extensions` de votre instance s'il diffère) :

```
git clone https://github.com/T4nguy01/harness-prix "$HOME/repos/harness-prix"
ln -s "$HOME/repos/harness-prix" "$HOME/maxxing/extensions/prix"
"$(scrapling-python -c 'import sys; print(sys.executable)')" -m pip install "scrapling[fetchers]>=0.5.4"
```

Rechargez ensuite les extensions dans Harness. La version minimale testée de Scrapling est la 0.5.4. Variables facultatives : `PRIX_PYTHON` (interpréteur Python disposant de Scrapling, à définir pour le serveur Harness et pour la tâche planifiée) et `PRIX_STATE` (dossier d'état lu par `check.py`, le même que celui de la page).

**Première surveillance.** Cherchez un produit sur la page, appuyez sur « Suivre le prix », indiquez un seuil, puis « Suivre ». Contrôlez avec `python3 "$HOME/maxxing/extensions/prix/check.py" --dry` : la commande liste les suivis qui seraient vérifiés, sans requête vers les boutiques, sans écriture et sans alerte.

**Tâche planifiée.** Tâche côté serveur « Prix · suivi des prix · 6 h », sans arguments, en remplaçant `<chemin>` par le chemin complet du dossier de l'extension :

```
25 */6 * * * /usr/bin/python3 <chemin>/check.py
```

## License

MIT. See `LICENSE`.
