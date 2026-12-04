# Jeu de dépannage « armoire à capillaire » (US-H3, PRD-8 d'`AGENTS.md`)

Jeu web statique pour apprendre à reconnaître NORMAL et F1–F10. Cette version contient la
**logique** (testée) ; la figure `anatomy`, l'interface et la construction du fichier unique restent à faire.

## Commandes (depuis `jeu/`, Node ≥ 22.18, Python ≥ 3.10, aucune dépendance)

| Commande | Rôle |
|----------|------|
| `npm test` | Tests de la logique TypeScript (`node --test`, types retirés par Node) |
| `npm run couverture` | Tests + couverture lignes / branches / fonctions |
| `npm run test:py` | Tests de l'extraction Python |
| `npm run donnees` | Régénère `donnees/catalogue.json` et `donnees/series.json` |
| `npm run verifier` | Échoue si ces JSON ne correspondent plus au firmware ou à la simulation |
| `npm run construire` | Construit `dist/index.html`, seul fichier à distribuer (s'ouvre par double-clic, hors ligne) ; refuse un lien externe ou un fichier > 2 Mo |

## Données (`donnees/`)

- `catalogue.json` — **généré** : matrice `kMatrice`, planchers, `kSigma`, `seuilScore` (firmware
  `diagnostic/`), catalogue F1–F10 (`modele/modele.cpp`), courant nominal (`acquisition/scenario.h`).
  Ne jamais l'éditer : modifier le C++ puis `npm run donnees`.
- `series.json` — **généré** depuis `simulation/resultats/series/scenario_*.csv` (format tabulaire),
  avec la référence saine de la série NORMAL et le diagnostic du moteur (`resultats.csv`).
- `regles_jeu.json` — rédigé : coûts des indices, barème des étoiles, déblocage, examen.

## Logique (`src/logique/`)

| Module | Rôle | US |
|--------|------|----|
| `modele.ts` | Constantes figées (cas, grandeurs, organes, 17 niveaux) et validation des JSON | PRD-8.4 |
| `series.ts`, `alea.ts`, `manche.ts` | Décodage des séries, tirage à graine d'une manche | H3.1, H3.3 |
| `symptomes.ts` | Codage ↑/=/↓, portage de `coderSymptome` | H3.3 |
| `notation.ts` | Budget d'indices, étoiles, règle « sonde morte » de F10 | H3.3, H3.6 |
| `progression.ts` | Déblocage des niveaux, sauvegarde locale | H3.2 |
| `examen.ts` | Ordre des cas, matrice de confusion, export CSV | H3.7 |
| `etat_figure.ts` | État animé de la figure par cas (à faire valider par l'encadreur) | H3.4 |

## Interface (`src/`)

| Fichier | Rôle |
|---------|------|
| `index.html` | Page et `<template>` des 4 vues : carte, enquête, résultat + fiche en 5 blocs, bilan d'examen |
| `styles.css` | Jetons du thème (kit anatomy, sombre/clair automatique), un seul accent, contrastes AA, cibles de 44 px, `prefers-reduced-motion` |
| `app/main.ts` | Affichage et événements ; toute la logique vient de `src/logique/` |
| `app/textes.ts` | Libellés et textes des indices toucher/regarder, dérivés de `etat_figure.ts` en attendant `donnees/indices_terrain.json` |
| `../outils/figure.mjs` | Figure isométrique (kit `vendor/anatomy`, MIT), calculée à la construction ; chaque pièce porte son code d'organe |

Données rédigées : `donnees/fiches.json` (physique, comment trancher, idée reçue ; `valide_encadreur: false`).
Les symptômes et actions affichés dans les fiches sont lus dans `catalogue.json`, jamais recopiés.
Preuves visuelles : `docs/preuves/US-H3/README.md`.
