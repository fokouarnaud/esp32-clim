# Preuve US‑H4.5 — Jeu « Électricité du groupe » (P‑21, décision G36)

08/12/2026, serveur local, Playwright MCP 360 × 740 (clair et sombre) et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_jeu_electricite.py`. Captures : `electricite_tension_360.png`, `electricite_coupure_360.png`
(sombre), `electricite_protection_360.png`, `electricite_retour_360.png`, `electricite_bilan_360.png`,
`electricite_tension_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Jeu distinct | `/jeux/electricite/`, fiche « Électricité du groupe » au catalogue | ✓ |
| Mesures du terrain | Multimètre (`U_SEC`), pinces (`I_CMP`, `I_VEV`) lus dans une série à un instant tiré ; instruments dessinés (G29) | ✓ |
| Attendu calculé, pas recopié | Tendance = `coder_symptome` sur la référence saine ; coupure = seuils `ParametresSurete` extraits de `surete.h` (`catalogue.json` → `surete`, `--verifier` OK) | ✓ (249 graines) |
| US‑C1 enseignée | Coupure seulement sur HP > 26 bar, I > 8 A, U < 180 V ; mesure invalide ne coupe jamais ; F9 (≈ 175 V) → coupure | ✓ |
| Protections sourcées | `donnees/electricite.json` (`livre.pdf` p. 4‑5), FR / EN, « à valider par l'encadreur » ; bandeau affiché | ✓ |
| Durée avant redémarrage | Anti‑court‑cycle du firmware (300 s → 5 min), jamais écrite dans le texte | ✓ |
| Retour et bilan | Retour : bonne réponse puis pourquoi ; bilan « À revoir » : situation, réponse, choix de l'élève | ✓ |
| Robustesse | Ordre des boutons tiré de la graine : avant correction, appuyer toujours sur le premier donnait 7 / 8 (62 % des questions) ; test < 45 % | ✓ |
| Sans terme interne | Ni « CF‑DDF », ni « firmware », ni « moteur » dans le jeu | ✓ |

Non couvert ici (G36) : plaque signalétique, CV et bornes C / R / S, reportés dans US‑H5.6 (aucune plaque sourcée).
