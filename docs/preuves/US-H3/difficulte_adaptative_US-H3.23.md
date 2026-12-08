# Preuve US‑H3.23 — Difficulté adaptative (P‑04, priorité C)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_difficulte_adaptative.py` (13). Captures : `adaptatif_manche_360.png`, `adaptatif_manche_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Instant choisi selon l'écart au seuil max(k·σ, plancher) | Marge d'un instant = écart / seuil du symptôme le plus faible (constantes extraites du firmware) ; « lisible » = tiers des marges les plus fortes, « subtil » = tiers des plus faibles (`adaptatif.part`) | ✓ (tests sur N1, N3, N7, P1, P5 et 39 graines) |
| Attendus inchangés | Même cas, même série, même `diagnostic_attendu` qu'un tirage ordinaire | ✓ (tests) |
| Plus lisible après une erreur, plus subtil après des réussites | Dernière manche du niveau à 0 ★ → lisible ; `adaptatif.fenetre` (2) dernières à 3 ★ → subtil ; seules les manches de l'élève comptent | ✓ (tests) |
| Déterminisme (NJ4) | Lisibilité gardée sur la manche (`Manche.lisibilite`, migration 0009) : même graine + même lisibilité = même manche | ✓ (test) |
| Mesure équitable | Examen et pré / post-test jamais adaptés | ✓ (test) |
| Dire à l'élève | Une ligne courte sous le titre (« Cas plus net, pour reprendre la main. ») ; 360 px sans débordement | ✓ (capture) |

**Limite** : dans les séries simulées, le symptôme le plus faible dépasse toujours son seuil d'au moins 2,5 fois
(marges de 2,5 à 6,1) ; l'écart entre « lisible » et « subtil » est donc modeste (ex. F1 : 2,5–2,9 contre 3,1–3,5).
Un vrai cas « subtil » demanderait des séries où la panne s'installe progressivement (évolution de `simulation/`,
hors de ce jeu). NORMAL et F10 n'ont aucun symptôme : la lisibilité n'y change rien.
