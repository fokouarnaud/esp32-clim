# Preuve US‑H3.30 — Recherche par symptôme (P‑15) et fiches imprimables (P‑16), priorité C

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_recherche_fiches.py` (8). Captures : `recherche_360.png`, `recherche_1366.png`,
`fiches_impression_1366.png` (rendu « impression »). PDF : `fiches_11_US-H3.30.pdf` (A4, 14 pages, 2,7 Mo).

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Pannes compatibles avec un symptôme, lues dans la matrice générée | `/recherche/` : une tendance par grandeur (— / ↑ / = / ↓) ; même règle que la grille des paires (US‑H3.16), désormais dans `logique/recherche.py` : « indifférent » compatible, NORMAL = tout « = », F10 seulement sur voie invalide | ✓ (tests sur 30 critères simples) |
| Exemple terrain | SH ↑ et SC ↓ → F1, F3, F7, F8, F9 (F6 et NORMAL exclus) ; chaque panne renvoie à sa fiche | ✓ (test, capture) |
| Fiches imprimables des 11 cas, générées depuis les JSON | `/fiches/` : NORMAL, F1–F10, tout déplié ; en impression, en-tête, boutons et bandeau masqués, une fiche par page | ✓ (test, capture, PDF) |
| 360 px | Cibles de 44 px, aucun débordement | ✓ (Playwright) |

**Limite** : le PDF est produit par le navigateur (bouton « Imprimer ou enregistrer en PDF ») ; aucun générateur côté
serveur. Les fiches restent « à valider par l'encadreur ». L'annexe du rapport (US‑H3.10) pourra reprendre ce PDF.
