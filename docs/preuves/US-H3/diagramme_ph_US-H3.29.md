# Preuve US‑H3.29 — Diagramme enthalpique sain / panne (P‑12, décision G34)

08/12/2026, serveur local, Playwright MCP 360 × 740, thèmes clair et sombre (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_diagramme_ph.py`. Captures : `diagramme_ph_360.png`, `diagramme_ph_360_sombre.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Enthalpies générées (G34) | `outils/extraire_enthalpie.py` (CoolProp 8.1.0) → `donnees/enthalpie_r404a.json` ; `--verifier` OK | ✓ |
| Concordance avec le firmware | Pressions de rosée et de bulle = `tables_fluides.h` à 0,1 % sur −50…+60 °C | ✓ |
| Tracé côté serveur, aucun modèle en JavaScript | SVG rendu par Django ; cycle construit depuis BP, HP, SH, SC, DT_REF de la série | ✓ |
| Sain et panne | Cycle sain (série NORMAL au même instant) en pointillés, cycle de la manche en trait plein numéroté 1–4 | ✓ |
| Physique | Détente isenthalpique ; en F1, BP plus basse et SH plus élevée que le sain | ✓ |
| Ne trahit pas la panne | Diagramme refusé (409) avant la réponse ; chargé à l'ouverture du bloc seulement (fluidité) | ✓ |
| Accessibilité | `role="img"` + description textuelle des deux cycles ; légende par motif de trait (pas la couleur seule) | ✓ |

Limite : vapeur surchauffée et liquide sous‑refroidi estimés par h_sat ± cp · écart (dit « à titre indicatif » à l'écran).
