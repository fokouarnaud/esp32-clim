# Preuve US‑H3.24 — Temps virtuel du technicien (P‑25), décision G33

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_temps_virtuel.py` (9) et anciens tests passés des points aux minutes. Captures :
`temps_virtuel_paire_360.png`, `temps_virtuel_paire_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Durées par geste dans `regles_jeu.json`, sourcées | Bloc `temps_virtuel` : regarder 1, toucher 2, pince 3, raccorder le manifold 10, pression suivante 1 (min) ; `source` = estimation provisoire, `valide_encadreur: false` (bandeau affiché) | ✓ (tests) |
| Remplace les points dans les paires et l'examen | Coût de chaque indice = voies nouvelles ; jauge « 13 min sur le terrain (sur 60) » ; onglets « Regarder 1 min », « Mesures 1 à 13 min » ; une Tsat lue sur un manomètre déjà posé ne coûte rien | ✓ (tests, Playwright) |
| Étoiles sur justesse + temps virtuel | 1 ★ bon défaut ; 2 ★ bonne action et ≤ 35 min ; 3 ★ ≤ 20 min et temps réel cible | ✓ (tests) |
| Correction | « 23 min sur le terrain. Pour 3 étoiles, 20 min au plus : faites d'abord le geste qui tranche. » | ✓ (test) |
| Tournées N0–N10 | Toujours gratuites (G23) | ✓ (suite) |

**À valider par l'encadreur** : les durées (estimation de pratique, aucune source publiée). US‑H3.25 reportée (G33).
