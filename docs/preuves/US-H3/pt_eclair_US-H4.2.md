# Preuve US‑H4.2 — Jeu « P/T éclair » (P‑19)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_jeu_pt.py` (306 cas). Captures : `pt_eclair_360.png`, `pt_eclair_bilan_1366.png`.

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
