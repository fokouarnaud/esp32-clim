# Fluidité du défilement sur téléphone (US-H3.8, NJ2) — 05/12/2026

Banc : Chrome (Playwright), 360 × 740, écran tactile, densité 2, **processeur ralenti ×6** (téléphone
Android d'entrée de gamme), vrais événements tactiles (glissé de 20 × 30 px), élève connecté, aide fermée.
Script : `.playwright-mcp/banc.js` (hors dépôt).

| Page | Mesure | Avant | Après |
|------|--------|-------|-------|
| Carte | fil principal occupé au repos | 101 % | 50 % |
| Carte | délai avant le premier mouvement | 664 ms | 102 ms |
| Carte | image médiane / p95 pendant le geste | 83 / 133 ms | 17 / 50 ms |
| Manche N0 | fil principal occupé au repos | 101 % | 48 % |
| Manche N0 | délai avant le premier mouvement | 547 ms | 165 ms |
| Manche N0 | image médiane / p95 pendant le geste | 67 / 117 ms | 17 / 33 ms |

Les délais comprennent l'aller-retour de l'outil de mesure (lecture de `scrollY` dans la page).

Cause : animation CSS continue des pointillés de flux (60 redessins/s de la figure de ~800 tracés) et
hélices redessinées toutes les 45 ms. Correctif : une seule horloge JavaScript (~12 pas/s), en pause tant
que le doigt est posé, pendant le défilement (reprise 250 ms après), hors écran, onglet caché ou
animations réduites. Tests : `jeu_web/tests/test_fluidite.py`.
