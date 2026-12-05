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

## Mesures sur un vrai téléphone : Infinix X6525D (Smart 8), Android 14, 1,8 Go, Chrome 158

Chrome du téléphone piloté par adb (débogage à distance, protocole DevTools), page servie par le poste
(`adb reverse`), vrais événements tactiles (20 × 25 px). Délai = du `touchstart` au premier `scroll` vu
par la page (sans aller-retour de l'outil). Trois gestes par cas.

| Version | Page | Délai avant défilement | Image médiane / pire |
|---------|------|------------------------|----------------------|
| `ba79d10` (animation CSS continue) | Accueil | 2,2 à 6,3 s | 750 ms / 3,3 s |
| `ba79d10` | Carte | 213 à 429 ms | 100 ms / 223 ms |
| `fefd4bb` (horloge 12 pas/s) | Accueil | 0,7 à 1,5 s | 11–17 ms / 0,8 s |
| `fefd4bb` | Carte | 59 à 65 ms | 11–17 ms / 183 ms |
| gouverneur (ce commit) | Accueil | **7 à 10 ms** | 11–17 ms / 33 ms |
| gouverneur | Carte | **8 à 28 ms** | 11–17 ms / 33 ms |

Trace Chrome du téléphone : l'accroc de ~750 ms était une rastérisation GPU de la figure
(`RendererRasterWorker` → `RasterDecoderImpl::DoEndRasterCHROMIUM`, Vulkan) que chaque pas d'animation
relançait ; le geste attendait sa fin. Figure fixe : 8 à 44 ms. Cadence mesurée par la page : 15 images/s
quand la figure s'anime, 60 quand elle est fixe — d'où le gouverneur : sonde de 1 s au démarrage, figure
fixe sous 40 images/s, bouton « Animer la figure » / « Arrêter l'animation » (WCAG 2.2.2). Sur ordinateur
la figure reste animée. Liste des flux en cache (ramasse-miettes de 169 ms vu dans la trace) ; figure sur
son propre calque (`contain: layout paint style`, `will-change: transform`).
