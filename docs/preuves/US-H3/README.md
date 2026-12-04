# Preuves US-H3 (jeu de dépannage), 04/12/2026

Captures Playwright de `jeu/dist/index.html` (servi en local sur 127.0.0.1, une seule requête réseau :
la page elle-même). Taille du fichier construit : 613 Kio (budget 2 Mo).

| Fichier | Contenu | CA |
|---------|---------|----|
| `carte_1366_clair.png`, `carte_1366_sombre.png` | Carte des niveaux, thèmes clair et sombre | H3.2 |
| `enquete_F1_1366_clair.png` | Enquête F1 : indices ouverts, teintes et huile révélées sur la figure | H3.3, H3.4 |
| `figure_F1_evaporateur.png` | F1 : front d'évaporation limité à la première passe | H3.4 |
| `zoom_evaporateur_F6.png` | Zoom évaporateur, F6 (givre d'entrée) | H3.4 CA3 |
| `clavier_organe_focus.png` | Organe atteint au clavier (Tab), Entrée ouvre l'indice | H3.4 CA3, NJ3 |
| `etats_figure_11.png` | Les 11 états (NORMAL, F1 à F10) ; 11 empreintes distinctes sur 11 | DoD US-H3 n° 3 |
| `enquete_P1_360_sombre.png`, `resultat_P1_360_sombre.png` | Paire F1/F6 en 360 px, animations réduites, fiche en 5 blocs | H3.5, H3.8, NJ3 |
| `bilan_examen_1366_clair.png` | Bilan d'examen et matrice de confusion (réponses volontairement fausses) | H3.7 |

Non prouvé à ce jour : ouverture ≤ 3 s sur un Android d'entrée de gamme, parcours clavier complet
N0 → EX, rendu en niveaux de gris, relecture par l'encadreur, essai avec des élèves.
À taille vignette, les états F9 et F10 se distinguent mal de NORMAL (indices ténus : flux ralenti,
câble BP débranché).
