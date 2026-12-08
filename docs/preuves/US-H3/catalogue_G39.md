# Preuve G39 — Catalogue en 4 entrées, quiz regroupés, vignettes SVG anatomy

08/12/2026, serveur local, Playwright MCP. Tests : `jeu_web/tests/test_catalogue_g39.py` (13 tests), suite complète
1629 tests verts. Captures : `catalogue_G39_1366_clair.png`, `catalogue_G39_390_sombre.png`, `quiz_G39_390.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| 4 entrées dans l'ordre | Enquêtes au capillaire, Quiz du technicien, Fluides, huiles et moteurs, Détendeur thermostatique à égalisation externe | ✓ |
| Quiz regroupés | `/quiz/` liste P/T éclair, Mise en service, Écran de surveillance, Électricité du groupe, Pose du boîtier ; adresses inchangées | ✓ |
| Vignettes `anatomy` | Objet réel sur un banc : capillaire en spirale et évaporateur givré ; manifold et multimètre ; bouteille, compresseur et bidon d'huile ; détendeur, bulbe et égalisation | ✓ |
| Fluidité (NJ14) | Fichiers SVG séparés, un par thème (`<picture>`), `loading="lazy"`, dimensions déclarées ; < 30 Ko compressés chacun ; aucune animation ; accueil ≈ 10 Ko transférés | ✓ |
| Fraîcheur | `node jeu_web/outils/vignettes.mjs --verifier` (test) | ✓ |
| Jeux à venir | « En préparation », sans lien (US‑H5, US‑H6) | ✓ |
| Ancienne capture | JPG de la carte des niveaux retirés | ✓ |

Non vérifié : téléphone réel (après déploiement, sur demande).
