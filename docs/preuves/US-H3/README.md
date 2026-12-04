# Preuves US-H3 (jeu de dépannage), 04/12/2026

Captures Playwright de `jeu/dist/index.html` (servi en local sur 127.0.0.1, une seule requête réseau :
la page elle-même). Taille du fichier construit : 655 Kio (budget 2 Mo).

| Fichier | Contenu | CA |
|---------|---------|----|
| `carte_1366_clair.png`, `carte_1366_sombre.png` | Carte des niveaux, thèmes clair et sombre | H3.2 |
| `enquete_F1_1366_clair.png` | Enquête F1 : indices ouverts, teintes et huile révélées sur la figure | H3.3, H3.4 |
| `figure_F1_evaporateur.png` | F1 : front d'évaporation limité à la première passe | H3.4 |
| `zoom_evaporateur_F6.png` | Zoom évaporateur, F6 (givre d'entrée) | H3.4 CA3 |
| `clavier_organe_focus.png` | Organe atteint au clavier (Tab), Entrée ouvre l'indice | H3.4 CA3, NJ3 |
| `etats_figure_11.png` | Les 11 états (NORMAL, F1 à F10) ; 11 empreintes distinctes sur 11 | DoD US-H3 n° 3 |
| `enquete_P1_360_sombre.png`, `resultat_P1_360_sombre.png` | Paire F1/F6 en 360 px, animations réduites, fiche en 5 blocs | H3.5, H3.8, NJ3 |
| `ux_carte_decor_haut.png`, `ux_carte_decor_bas.png` | Décor SVG original en 3 plans, parallaxe au défilement (le sol reste sous l'écran), bulle « Continuer ici » | H3.2 |
| `ux_carte_clair_animations_reduites.png` | Thème clair, parallaxe et flux arrêtés si animations réduites, focus clavier sur « Aide » | NJ3 |
| `ux_mobile_toucher_figure.png` | Toucher le filtre sur la figure en 360 px : le résultat s'affiche sous le dessin | H3.4 CA3 |
| `ux_mobile_zoom.png` | Zoom évaporateur en 360 px, figure recadrée, légende repliée | H3.4, H3.8 |
| `ux_flux_F1_zoom.png` | F1 : ébullition sur 15 % du serpentin puis vapeur ; forme du flux par état du fluide + légende | H3.4 CA2 |
| `bilan_examen_1366_clair.png` | Bilan d'examen et matrice de confusion (réponses volontairement fausses) | H3.7 |

Non prouvé à ce jour : ouverture ≤ 3 s sur un Android d'entrée de gamme, parcours clavier complet
N0 → EX, rendu en niveaux de gris, relecture par l'encadreur, essai avec des élèves.
À taille vignette, les états F9 et F10 se distinguent mal de NORMAL (indices ténus : flux ralenti,
câble BP débranché).

Test joueur du 04/12/2026 (Playwright) : aide ouverte au premier lancement puis mémorisée ; toucher à
9 px à côté du filtre reconnu (tolérance de 14 px) ; flux animé (stroke-dashoffset qui avance) dans
les 5 phases ; flux du serpentin neutre tant que l'évaporateur n'est pas regardé ; parallaxe nulle et
flux arrêté avec `prefers-reduced-motion: reduce`. Le décor reprend l'idée d'edclub (illustration en
parallaxe derrière la carte) sans son visuel (AGENTS.md §3).

Bilinguisme FR/EN (04/12/2026), cycle rouge puis vert : 27 nouveaux tests écrits d'abord, 21 en échec
(dont 19 sur assertion une fois les modules vides posés), puis 124/124 verts.
| Fichier | Ce qu'il prouve |
|---|---|
| `i18n_carte_en_1366.png` | Carte en anglais, sélecteur FR/EN (état par fond et graisse), titre et adresse `?lang=en` |
| `i18n_enquete_en_360.png` | Enquête en anglais en 360 px ; un aller-retour FR/EN garde points, relevé, défaut choisi et onglet |
| `i18n_resultat_fiche_en_360.png` | Résultat et fiche en anglais ; l'action traduite est notée juste (valeur = texte du firmware) |

Playwright : aucune clé manquante (⟦…⟧) sur carte, enquête, fiche, aide et bilan d'examen ; 0 requête
réseau hors la page ; 0 erreur ni avertissement en console.
