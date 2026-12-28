# Changelog

## 0.4.2 (28/12/2026)

- Bouton Carrefour retiré : les conditions d'utilisation de carrefour.fr demandent une autorisation expresse pour les liens vers le site.

## 0.4.1 (28/12/2026)

- Un bouton de recherche par boutique : Amazon, Fnac, Darty, Cdiscount, Rue du Commerce, Back Market, Boulanger, Carrefour, Auchan, E.Leclerc, LDLC, eBay, Cultura, Ubaldi et Alternate. Le serveur n'appelle aucune de ces adresses : le bouton ouvre le lien dans votre navigateur.
- Alertes : écriture de `watches.json` sous verrou et de façon atomique ; une alerte n'est plus perdue quand la page et la tâche planifiée écrivent en même temps.
- Recherche : « switch 2 » trouve « Switch2 », sans trouver « Switch 20 ».
- Ouvrir une alerte remet les filtres à zéro.
- Sur mobile (600 pixels de large ou moins), les filtres sont repliés derrière un bouton « Filtres ».
- Documentation : seule la tâche planifiée de 30 minutes est décrite.

## 0.4.0 (28/12/2026)

- Retrait de la lecture des boutiques : plus aucune recherche automatique, ni chez LDLC (son robots.txt interdit /recherche/) ni ailleurs. Le serveur ne lit plus que le flux public de Dealabs.
- Retrait d'eBay.
- Retrait de Rakuten France de la liste (fermeture annoncée au 30/09/2026).
- Ajout des boutons de recherche par boutique (Amazon, Alternate). Recherche dans chaque boutique : le bouton ouvre la recherche dans votre navigateur ; aucun prix n'est lu automatiquement.
- Suivi de prix désactivé : les anciens suivis sont affichés « indisponible » et peuvent être supprimés. `check.py` sans option ne fait plus rien ; les alertes par mot-clé passent par `check.py --deals`.
- Bons plans : champ de mots-clés, filtre par ancienneté, tri par prix croissant ou décroissant.
- Fiche produit : prix enregistrés des bons plans Dealabs seulement, avec lien d'origine.
- Sécurité : liens, images et redirections du flux limités à dealabs.com ; tout flux contenant DOCTYPE ou ENTITY est refusé.
- Alertes : apostrophe typographique reconnue ; la page dit que la tâche planifiée est nécessaire.
- Affichage : onglets centrés, boutons d'alerte groupés, espacement des messages et erreur de la fiche produit encadrée.
- Nouvelle bannière et nouvelles captures, faites avec des données fictives.

No shop is read any more: search in each shop, the button opens the search in your browser; no price is read automatically.

## 0.3.0 (2026-12-28)

- Nouvel onglet « Bons plans » : flux public de Dealabs (photo, titre, prix, boutique, date, lien), tri par date ou par prix, filtres par boutique, catégorie et prix maximum. Le flux est lu au plus une fois toutes les 30 minutes. Il ne donne ni ancien prix ni remise.
- Alertes par mot-clé avec prix maximum, une seule fois par offre, avec `check.py --deals` toutes les 30 minutes.
- Fiche produit : les offres Dealabs dont le titre contient tous les mots cherchés sont affichées avec leur source.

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
