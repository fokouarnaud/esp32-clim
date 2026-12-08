# Preuve US‑H3.28 — Mise en scène, version légère (décision G38)

08/12/2026, serveur local, Playwright MCP 360 × 740, manche P1 (compte local supprimé ensuite). Tests :
`jeu_web/tests/test_mise_en_scene.py`. Capture : `mise_en_scene_reperes_360.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Désigner un organe | Après l'inspection du filtre et du compresseur, un repère se pose sur chacun (2 repères) | ✓ |
| Pas de couleur seule (NJ3) | Rond plein = touché, anneau = regardé ; légende « Organe déjà touché / regardé » (FR / EN) | ✓ |
| Fluidité d'abord (NJ14) | Repères fixes posés à la mise à jour ; aucune animation, transition ni minuterie (test) | ✓ |
| Rien de FrigoBase (NJ8) | Simples cercles SVG du jeu | ✓ |

Non fait (G38) : mains, ruban du sens de l'air, pince posée animée, loupes sur les vannes, oscillation d'affichage :
écartés au profit de la fluidité (NJ14), à reprendre seulement sur demande et avec une mesure de fluidité.
