# Best price for Harness Maxxing

![Best price in Harness Maxxing](assets/banner.jpg)

A Harness page with two tabs: current French deals, and a product sheet with the price recorded over time. No votes, no comments, no account.

[Version française plus bas](#en-français).

The screenshots below show version 0.2.0; they do not show the two tabs yet.

![Desktop page, dark theme](assets/shot-page.jpg)

![Phone layout, 390 px](assets/shot-mobile.jpg)

## What it does

- **Deals**: cards with picture, title, price, shop, date and link, read from the public RSS feed of [Dealabs](https://www.dealabs.com) (source shown on the page). Sort by date or price; filter by shop, category and maximum price.
- **Keyword alerts**: a keyword and a maximum price. A matching deal posts one notification; the same link is not announced twice.
- **Compare**: offers ranked by total price, price tracking with a threshold, and a chart of the recorded prices with the lowest one and the date of the first record.

## Sources

| Source | Use | State |
|---|---|---|
| Dealabs RSS feed (`/rss/tous`) | Deals | Active, at most one request every 30 minutes, 1 MB limit, https links and images only |
| LDLC | Product search | Active |
| Rue du Commerce | Product search | Off: robots.txt forbids `/recherche/` |
| Cdiscount | Product search | Off: access blocked (robots.txt answers 403) |
| Boulanger | Product search | Off: access blocked (error 400) |
| E.Leclerc | Product search | Off: not selected by default, irregular results, no robots.txt |
| Bing Shopping | Product search | Off: search engine, automated requests not used |
| Google Shopping | Product search | Off: search engine, automated requests not used |

The code of the inactive sources is kept in `worker.py`. To turn one on again, on your own responsibility, move its line from `EXCLUDED` to `SOURCES` in `prix_common.py`, keeping only the name.

## Limits

- **The feed gives no former price and no discount percentage**, so none is shown.
- The feed only holds the 30 latest deals. On 28/12/2026 they covered about 1.5 hours. With a check every six hours, most deals are never seen by keyword alerts. A shorter schedule sees more of them, but also sends more shop requests for price watches.
- The history holds only what the addon recorded itself (the last 20 searches and the last 60 totals of each watch). Follow a product to build a history. Older records may come from sources that are now off.
- With LDLC alone, the comparison covers one shop.
- Shipping of LDLC offers is unknown and is never counted as free.
- A shop can change its pages and return no offer. The addon does not bypass anti-bot protection and does not use a stealth browser.

## Install

Run these commands on the server. `$HOME/maxxing` is the default Harness workspace; use the `extensions` folder of your own instance if it differs.

```
git clone https://github.com/T4nguy01/harness-prix "$HOME/repos/harness-prix"
ln -s "$HOME/repos/harness-prix" "$HOME/maxxing/extensions/prix"
"$(scrapling-python -c 'import sys; print(sys.executable)')" -m pip install "scrapling[fetchers]>=0.5.4"
```

Then reload extensions in Harness. The page is named "Best price" (English) or "Meilleur prix" (French).

- The minimum tested Scrapling version is 0.5.4.
- `PRIX_PYTHON` (optional): path of a Python interpreter that has Scrapling, used instead of `scrapling-python`. Set it for both the Harness server and the scheduled task.
- `PRIX_STATE` (optional): state folder read by `check.py`. It must be the same folder as the one the page uses.

## Scheduled task

Price watches and keyword alerts are checked by `check.py`:

```
25 */6 * * * /usr/bin/python3 <path>/check.py
```

Replace `<path>` with the full path of the extension folder. `check.py --dry` lists what would be checked; it sends no request, writes nothing and posts no alert.

A price watch alerts again when the total falls at least 5 % below the last alert, or after it went back above the threshold. Paused watches are skipped. Alerts are written in French.

## Files

Private files (mode 0600) in `/var/lib/claude-maxxing/extensions/prix/`: `settings.json`, `watches.json`, `history.json`, `search-<id>.json`, `deals.json`.

## Tests

```
python3 -I tests/test_prix_common.py
python3 -I tests/test_check_dry.py
python3 -I tests/test_deals.py
python3 -I -m py_compile api.py check.py worker.py prix_common.py deals.py
node --check page.js
```

The tests make no network request.

## En français

Une page Harness à deux onglets : « Bons plans » et « Comparer ». Pas de votes, pas de commentaires, pas de compte. Les captures ci-dessus montrent la version 0.2.0.

**Bons plans.** Cartes avec photo, titre, prix, boutique, date et lien, issues du flux RSS public de [Dealabs](https://www.dealabs.com) (source indiquée sur la page). Tri par date ou par prix, filtres par boutique, catégorie et prix maximum. Alerte par mot-clé avec prix maximum, une seule fois par offre.

**Comparer.** Offres classées par prix total, suivi de prix avec seuil, courbe des relevés de l'addon, plus bas relevé et date du premier relevé.

| Source | Usage | État |
|---|---|---|
| Flux RSS Dealabs | Bons plans | Active, une requête au plus toutes les 30 minutes, réponse limitée à 1 Mo, liens et images en https seulement |
| LDLC | Recherche de produit | Active |
| Rue du Commerce | Recherche de produit | Retirée : robots.txt interdit `/recherche/` |
| Cdiscount | Recherche de produit | Retirée : accès bloqué (robots.txt répond 403) |
| Boulanger | Recherche de produit | Retirée : accès bloqué (erreur 400) |
| E.Leclerc | Recherche de produit | Retirée : non retenue par défaut, résultats irréguliers, pas de robots.txt |
| Bing Shopping | Recherche de produit | Retirée : moteur de recherche, requêtes automatisées non retenues |
| Google Shopping | Recherche de produit | Retirée : moteur de recherche, requêtes automatisées non retenues |

Le code des sources retirées reste dans `worker.py`. Pour en réactiver une, sous votre responsabilité, déplacez sa ligne de `EXCLUDED` vers `SOURCES` dans `prix_common.py`, en ne gardant que le nom.

**Limites.**

- **Le flux ne donne ni ancien prix ni pourcentage de remise** : aucun n'est affiché.
- Le flux ne contient que les 30 dernières offres, soit environ 1 heure 30 le 28/12/2026. Avec une vérification toutes les six heures, la plupart des offres échappent aux alertes. Une tâche plus fréquente en voit davantage, mais envoie aussi plus de requêtes aux boutiques pour les suivis de prix.
- L'historique ne contient que les relevés de l'addon (les 20 dernières recherches et les 60 derniers totaux de chaque suivi). Des relevés anciens peuvent venir de sources désormais retirées.
- Avec LDLC seul, la comparaison porte sur une seule boutique. Le port de ses offres est inconnu et n'est jamais compté comme gratuit.

**Installation.** Sur le serveur (`$HOME/maxxing` est l'espace de travail Harness par défaut) :

```
git clone https://github.com/T4nguy01/harness-prix "$HOME/repos/harness-prix"
ln -s "$HOME/repos/harness-prix" "$HOME/maxxing/extensions/prix"
"$(scrapling-python -c 'import sys; print(sys.executable)')" -m pip install "scrapling[fetchers]>=0.5.4"
```

Rechargez ensuite les extensions dans Harness. Variables facultatives : `PRIX_PYTHON` (interpréteur Python disposant de Scrapling) et `PRIX_STATE` (dossier d'état lu par `check.py`).

**Tâche planifiée.** Remplacez `<chemin>` par le chemin complet du dossier de l'extension. La commande `check.py --dry` liste ce qui serait vérifié, sans requête, sans écriture et sans alerte.

```
25 */6 * * * /usr/bin/python3 <chemin>/check.py
```

## License

MIT. See `LICENSE`.
