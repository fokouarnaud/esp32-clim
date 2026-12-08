# Preuve US‑H4.2 — Jeu « P/T éclair » (P‑19)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_jeu_pt.py` (306 cas). Captures : `pt_eclair_360.png`, `pt_eclair_bilan_360.png`, `pt_eclair_bilan_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Jeu distinct du catalogue | Accueil : « Enquêtes au capillaire », « P/T éclair » ; adresse `/jeux/pt/` | ✓ (test, Playwright) |
| Tous les fluides de `tables_fluides.h` | R404A, R507A, R22, R134a, R290, R407C tirés (test sur 400 graines) | ✓ |
| Valeurs traçables (NJ13) | Réponse et distracteurs = nœuds de `fluides_pt` (généré du firmware), pression relative ; aucune interpolation | ✓ (299 graines) |
| Réalisme de terrain | Rosée seulement pour une Tsat d'évaporation (−45 à +10 °C, BP), bulle pour une Tsat de condensation (+20 à +60 °C, HP) ; plages dans `regles_jeu.json` | ✓ |
| Rythme court et retour immédiat | Une question par écran (htmx), verdict et bonne réponse à la question suivante ; cibles 48 px ; aucun débordement à 360 px | ✓ |
| Déterminisme, double appui | Même graine = même question ; un appui répété sur la même question est ignoré | ✓ |
| Progression en base (G19) | `PartiePT` (UUID), meilleur score affiché ; partie d'un autre élève : 404 | ✓ |
| Étoiles | 5, 7, 9 bonnes réponses sur 10 → 1, 2, 3 ★ (`regles_jeu.json`) | ✓ |

## Critique UX / UI (skill design-taste-frontend, 08/12/2026)

Lecture : quiz d'entraînement pour élèves APC au téléphone, langage sobre et utilitaire ; réglages 3 / 2 / 5
(fluidité d'abord). Constats corrigés, chacun couvert par un test :

| Avant | Après |
|-------|-------|
| Fluide et valeur noyés dans une phrase | Carte : pastille du fluide, côté (BP rosée / HP bulle), **manomètre réel** (cadran de pression **sans** échelle °C, qui donnerait la réponse) ou Tsat en grand, consigne courte |
| Choix dans le désordre, en colonne | Ordre croissant (on cherche sur une échelle), grille 2 × 2, cibles 52 px, chiffres tabulaires, vrai signe moins (−15 °C) |
| Verdict détaché de sa question | Bandeau ✓ / ✗ qui rappelle « R22 · 0 °C (rosée) = 3,97 bar » |
| Progression en texte seul | 10 cases ✓ / ✗ / case en cours (icône + bordure, jamais la couleur seule) ; nom accessible « Question i sur n » |
| Bilan : score seul | Liste « À revoir » : rappel, « réponse : … · vous : … » ; Rejouer / Catalogue |
| Même point de table posé deux fois | Série sans doublon, toujours déterministe depuis la graine |
| Liens bruts violets, fiche du catalogue sans visuel | Lien discret ; fiche illustrée par le manomètre BP du jeu |
| Bilan coupé à droite à 390 px | Grille bornée à la largeur de l'écran (aucun débordement mesuré à 360 px) |
