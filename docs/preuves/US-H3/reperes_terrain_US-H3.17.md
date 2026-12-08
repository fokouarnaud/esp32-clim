# Preuve US‑H3.17 — Repères de terrain (P‑07)

08/12/2026, serveur local, captures Playwright MCP 360 × 740 et 1366 × 768 (manche N3, panne F3).
Tests : `jeu_web/tests/test_reperes_terrain.py` (8). Captures : `reperes_resultat_360.png`, `reperes_resultat_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| CA1 : repères dans `jeu_web/donnees/reperes_terrain.json` | 5 repères : enceinte − évaporation, approche condenseur, SH, SC, tension secteur | ✓ (test) |
| CA1 : source et « à valider par l'encadreur » | `source` FR/EN, `valide_encadreur: false` ; bandeau du pied de page tant qu'un repère n'est pas relu | ✓ (test) |
| CA1 : aucune valeur saine écrite à la main | Chaque repère = somme signée des grandeurs du moteur (`termes`, noms de `reference_saine`) | ✓ (test) |
| CA2 : cohérents avec la référence saine des séries | Référence saine : 12,0 / 12,0 / 8,0 / 4,0 °C / 220 V, chacune dans sa plage | ✓ (test) |
| CA2 : affichés dans la correction | Section « Repères de terrain » du résultat (N0–N10, paires), avec la valeur de la manche | ✓ (test, captures) |
| Voie invalide | Le repère affiche « voie invalide », jamais 0 | ✓ (test) |
| NJ3 | ✓ dans le repère / ⚠ hors du repère / ✕ voie invalide, toujours avec texte | ✓ |
| 360 px | Aucun débordement horizontal ; section 873 px | ✓ |
| Bilingue | Libellés et sources FR/EN dans le JSON ; textes de l'interface dans `locale/en` | ✓ (`test_i18n.py`) |

Exemple (capture) : en F3, l'approche du condenseur relevée (22,2 °C) sort du repère 10–20 °C, les autres restent dedans.

**Non vérifiable maintenant** : les plages sont des ordres de grandeur usuels, **à confirmer** dans Stoecker & Jones
(1982) et l'ASHRAE Handbook Refrigeration (2022), et à relire par l'encadreur (`valide_encadreur` à passer à `true`
avec `date_relecture`). Point à trancher : l'exemple d'AGENTS.md « condensation ≈ air extérieur + 15 à 20 °C » ne
couvre pas l'approche saine du modèle (12 °C) ; la plage retenue est 10–20 °C. SC : 3–8 °C (la référence saine,
4,0 °C, est en bas de la plage 4–8 proposée en P‑07).
