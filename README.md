# Best price for Harness Maxxing

![Meilleur prix : bons plans Dealabs et recherche dans les boutiques](assets/banner.png)

A Harness page with current French deals and one search button per shop. No votes, no comments, no account, no key, no cost.

[Version française plus bas](#en-français).

**Search in each shop: the button opens the search in your browser; no price is read automatically.**

## What it does

- **Deals**: cards with picture, title, price, shop, date and link, read from the public feed of [Dealabs](https://www.dealabs.com). Keyword search; filters by shop, category, maximum price and publication date; sort by newest, lowest price or highest price.
- **Keyword alerts**: a keyword and a maximum price. A matching deal posts one notification; the same link is not announced twice.
- **Find a product**: one button per shop, the current matching Dealabs deals, and the prices recorded from Dealabs deals, each with its original link.

![Deals page, demonstration data](assets/shot-bons-plans.png)

![Product sheet, demonstration data](assets/shot-fiche.png)

<img src="assets/shot-mobile.png" width="390" alt="Mobile view, demonstration data">

Screenshots use made-up products and shops. The interface is in French or English.

## What the server reads

Only the Dealabs public feed (`/rss/tous`): requests at least 29 minutes apart, 1 MB limit, https links and images on dealabs.com only. No shop is ever read by the server.

## Shop buttons

Amazon, Fnac, Darty, Cdiscount, Rue du Commerce, Back Market, Boulanger, Carrefour, Auchan, E.Leclerc, LDLC, eBay, Cultura, Ubaldi and Alternate. A button only opens a link in your browser, in a new tab; the server never calls these addresses.

Checked in a browser on 28/12/2026 with one word: Rue du Commerce, Back Market, Carrefour, Auchan, E.Leclerc, LDLC, eBay, Alternate. Not confirmed (the page did not show results to an automated browser, format taken from public sources): Amazon, Fnac, Darty, Cdiscount, Boulanger, Cultura, Ubaldi.

## Limits

- The feed gives no former price and no discount.
- The feed only holds the 30 latest deals. On 28/12/2026 they covered about 1.5 hours, hence the 30 minute schedule. A deal can still be missed.
- The price history starts with this version and only holds what the addon saw in the feed (2000 entries at most).
- Price tracking is disabled. Older price watches are shown as unavailable and can be deleted.

## Install

Run these commands on the server. `$HOME/maxxing` is the default Harness workspace.

```
git clone https://github.com/T4nguy01/harness-prix "$HOME/repos/harness-prix"
ln -s "$HOME/repos/harness-prix" "$HOME/maxxing/extensions/prix"
```

Then reload extensions in Harness and create the [scheduled task](#scheduled-task): without it, no alert is ever sent. Python standard library only. `PRIX_STATE` (optional): state folder read by `check.py`; it must be the folder the page uses.

## Scheduled task

Create it on the Harness scheduled jobs page as a shell command (or in the server crontab), replacing `<path>` with the clone folder:

```
*/30 * * * * /usr/bin/python3 <path>/check.py --deals
```

It reads the Dealabs feed and posts keyword alerts, written in French. Two runs never work at the same time. `--deals --dry` lists what would be done, with no request and no write. Without `--deals`, `check.py` reads nothing and only prints that price tracking is disabled.

## Files

Private files (mode 0600) in `/var/lib/claude-maxxing/extensions/prix/`: `watches.json`, `deals.json`, `deals-history.json`.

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

Une page Harness avec les bons plans du moment et un bouton de recherche par boutique. Pas de votes, pas de commentaires, pas de compte, pas de clé, aucun coût.

**Recherche dans chaque boutique : le bouton ouvre la recherche dans votre navigateur ; aucun prix n'est lu automatiquement.**

**Bons plans.** Cartes avec photo, titre, prix, boutique, date et lien, issues du flux public de [Dealabs](https://www.dealabs.com). Recherche par mots-clés ; filtres par boutique, catégorie, prix maximum et date de publication ; tri par date, prix croissant ou prix décroissant. Alerte par mot-clé avec prix maximum, une seule fois par offre.

**Chercher un produit.** Un bouton par boutique, les offres Dealabs correspondantes et les prix enregistrés des bons plans Dealabs, chacun avec son lien d'origine.

**Ce que lit le serveur.** Uniquement le flux public de Dealabs, avec des requêtes espacées d'au moins 29 minutes. Aucune boutique n'est jamais lue par le serveur.

**Boutons.** Amazon, Fnac, Darty, Cdiscount, Rue du Commerce, Back Market, Boulanger, Carrefour, Auchan, E.Leclerc, LDLC, eBay, Cultura, Ubaldi et Alternate. Un bouton ouvre seulement un lien dans votre navigateur, dans un nouvel onglet ; le serveur n'appelle jamais ces adresses. Vérifiées dans un navigateur le 28/12/2026 avec un seul mot : Rue du Commerce, Back Market, Carrefour, Auchan, E.Leclerc, LDLC, eBay, Alternate. Non confirmées (la page n'a pas montré de résultats à un navigateur automatisé, format tiré de sources publiques) : Amazon, Fnac, Darty, Cdiscount, Boulanger, Cultura, Ubaldi.

**Limites.** Le flux ne donne ni ancien prix ni remise. Il ne contient que les 30 dernières offres, soit environ 1 heure 30 le 28/12/2026 : une offre peut échapper. L'historique commence avec cette version et garde 2000 prix au maximum. Le suivi de prix est désactivé ; les anciens suivis sont affichés « indisponible » et peuvent être supprimés.

**Installation.** Sur le serveur (`$HOME/maxxing` est l'espace de travail Harness par défaut) :

```
git clone https://github.com/T4nguy01/harness-prix "$HOME/repos/harness-prix"
ln -s "$HOME/repos/harness-prix" "$HOME/maxxing/extensions/prix"
```

Rechargez ensuite les extensions dans Harness et créez la tâche planifiée ci-dessous : sans elle, aucune alerte n'est envoyée.

**Tâche planifiée.** `*/30 * * * * /usr/bin/python3 <chemin>/check.py --deals` lit le flux et envoie les alertes par mot-clé. Sans `--deals`, `check.py` ne lit rien et indique seulement que le suivi de prix est désactivé.

## License

MIT. See `LICENSE`.
