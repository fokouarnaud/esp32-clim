# Preuve US‑H3.32 — Fluidité (priorité absolue, NJ14)

Mesures du 07/12/2026, serveur local (`runserver`, sans compression), Playwright, 360 × 740,
réseau 4G lente simulée (150 ms de latence, 1,6 Mbit/s) et processeur ralenti ×4.
Script : `.playwright-mcp/mesure_fluidite.js` (hors dépôt). Tests : `jeu_web/tests/test_fluidite_pages.py`.

## Cause principale trouvée

La figure de l'armoire (SVG de 285 Ko) était recopiée dans le HTML de **chaque** page (accueil, carte, manche,
résultat, intervention) : ≈ 296 Ko de HTML par page (≈ 65 Ko compressés en production), retéléchargés à chaque clic.
Elle est désormais servie **une fois** à `/figure/<empreinte>.svg` (`Cache-Control: public, max-age=31536000,
immutable`), puis réutilisée depuis le cache ; la page ne garde que son état (JSON < 1 Ko).

## Poids (compressé gzip, comme en production)

| Élément | Avant | Après |
|---------|-------|-------|
| HTML de l'accueil | ≈ 65 Ko | 4 Ko |
| HTML de la carte | ≈ 65 Ko | 4 Ko |
| HTML d'une manche | ≈ 65 Ko | 4 Ko |
| Figure | dans chaque page | 57 Ko, **une seule fois** (1 requête serveur sur un parcours accueil → carte → manche → carte) |
| CSS + JS (en cache) | 36 Ko | 36 Ko |

## Ressenti (4G lente, processeur ×4)

| Mesure | Seuil US‑H3.32 | Carte | Manche P1 |
|--------|----------------|-------|-----------|
| Premier affichage (FCP = LCP) | ≤ 2,5 s | 0,34 s | 0,62 s |
| Décalage de mise en page (CLS) | < 0,1 | 0,004 | 0,009 (avant correction : 0,106) |
| Délai appui → image suivante (INP) | ≤ 200 ms | onglet 56 ms | indice 48 ms, organe de la figure 88 ms, choix du défaut 56 ms |

L'ouverture d'un indice met 0,6 à 0,7 s à afficher sa **réponse** en 4G lente (deux allers‑retours de 150 ms) ;
le bouton touché change d'aspect **dès l'appui** (`.htmx-request`) et ignore un second appui.

## Serveur

Le commit SQLite représentait ≈ 70 % du temps d'ouverture d'un indice (≈ 155 ms en local).
`journal_mode=TRUNCATE` (sans perte de sûreté, `synchronous=FULL` conservé) : ≈ 130 ms.
`synchronous=NORMAL` ramènerait ≈ 80 ms mais avec un petit risque sur la base en cas de coupure brutale du
serveur : **non retenu sans décision**.

## Reste à mesurer

- En production (PythonAnywhere), sur un Android d'entrée de gamme réel (Infinix X6525D, déjà utilisé pour G20).
- Les fichiers statiques de PythonAnywhere n'envoient que `Last-Modified` (pas de `Cache-Control`) : le navigateur
  les revalide ; à voir si un gain reste possible.
