# Preuve US‑H5.6 (PRD‑8.10, JF3) — Moteur et cheval‑vapeur

09/12/2026, serveur local, Playwright MCP, compte local supprimé après l'essai. Tests : `jeu_web/tests/test_jeu_moteur.py`
(255 tests, dont 249 graines contrôlées une à une) ; suite complète 2306 tests verts. Capture : `moteur_H5.6_390_sombre.png`.

| CA | Vérification | Résultat |
|----|--------------|----------|
| CA1 CV ↔ W | Constante nommée `CV_W = 735,5` ; réponse = CV × 735,5 arrondi (test) | ✓ |
| CA1 courant | I ≈ P / (η · U · cos φ), facteurs lus dans `banc_selection.json` (même source que le banc US‑H5.9), « ordre de grandeur, la plaque fait foi » | ✓ |
| CA2 bornes | Gros plan `anatomy` (`outils/bornes_figure.mjs --verifier`) : trois broches touchables (cibles 44 px) ; lectures générées vérifiant C‑R + C‑S = R‑S ; trouver le commun et le démarrage ; bobinage de marche ou de démarrage coupé (OL) | ✓ |
| NJ4 | Même graine, même partie ; boutons mélangés | ✓ |

Écarts : le CA2 parle d'un compresseur « en coupe » ; la figure est un **gros plan de la traversée de bornes** (plus lisible à
360 px). Résistances des bobinages : plages estimées (`regles_jeu.json`, `moteur`), « à valider par l'encadreur ».
Non fait : plaque signalétique et remplacement du compresseur (US‑H5.7) ; téléphone réel.
