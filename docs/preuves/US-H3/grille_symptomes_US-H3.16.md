# Preuve US‑H3.16 — Grille de symptômes

08/12/2026, serveur local, Playwright 360 × 740 et 1366 × 768. Tests : `jeu_web/tests/test_grille_symptomes.py` (7).
Captures : `grille_saisie_paire_360.png`, `grille_saisie_paire_1366.png`, `grille_resultat_paire_360.png`,
`grille_resultat_paire_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Remplir HP, BP, SH, SC, I en ↑ / = / ↓ avant de conclure | Paires P1–P5 : 5 grandeurs, un appui chacune (sélecteur segmenté), avant le choix du défaut | ✓ |
| Tendances attendues = codage du moteur sur la série | Colonne « Mesuré » = `coder_symptomes` de la série tirée | ✓ (test) |
| Comparée à la matrice | Colonnes panne réelle et panne choisie = lignes `symptomes` du catalogue généré depuis `matrice.cpp` | ✓ (test) |
| Icône **et** texte (NJ3) | Chaque cellule « ↑ haut », « = normal », « ↓ bas », « · indiff. » ; verdict ✓ / ✗ + texte pour lecteur d'écran | ✓ (test) |
| Étoiles inchangées | Même graine avec et sans grille : mêmes étoiles | ✓ (test) |
| Tournées N1–N10 | La grille du résultat reprend les réponses de l'étape « comparer » | ✓ (test) |
| N0 et examen | Pas de grille | ✓ (test) |
| 360 px | Tableau 319 px dans la page, aucun débordement horizontal ; formulaire de conclusion 891 px | ✓ |

Lecture ajoutée : « Pannes compatibles avec votre grille » et « avec les mesures » (lignes de matrice compatibles ;
F10 seulement si une voie est invalide, car sa ligne est entièrement « indifférent »).
