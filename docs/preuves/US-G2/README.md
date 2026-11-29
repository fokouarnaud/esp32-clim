# Preuves US-G1 / US-G2 — simulation (29/11/2026)

## 1. Campagne native (contrôleur complet ddf_core, `python simulation/campagne/lancer_campagne.py 20`)

- 220 essais : 10 défauts x 20 graines bien classés (200/200), 20 NORMAL sans alarme.
- Délais de confirmation 290-380 s (moyenne 357 s), critère ≤ 900 s.
- 140 jours sains simulés (7 j x 20 graines) : 0 confirmation, 0 coupure.
- Sensibilité à la rampe (60 / 300 / 900 s, 150 essais) : 150/150 bien classés, délai max 550 s.
- Sûreté : seul F9 coupe (cause U_MIN, 270-290 s après le début de la baisse de tension).
- Résultats bruts : `simulation/resultats/` ; figures : `rapport/img/sim_*.png`.
- Suite native complète : `pio test -e native` → 326 tests sur 326 réussis.

## 2. velxio.dev en ligne (ESP32-DevKitC V4 émulé, piloté par Playwright MCP)

Paquets `python simulation/preparer_velxio.py <n>`, import par File > Open project, Run
(compilation ESP-IDF sur le serveur), lecture du moniteur série.

| Scénario | Confirmation | Délai | Relais | Capture |
|---|---|---|---|---|
| NORMAL | aucune jusqu'à t = 5400 s | — | au repos | `velxio_dev_scenario_0.png` |
| F1 | t = 3970 s, F1 | 370 s | au repos | `velxio_dev_f1.png` |
| F2 | t = 3970 s, F2 | 370 s | au repos | — |
| F3 | t = 3940 s, F3 | 340 s | au repos | `velxio_dev_scenario_3.png` |
| F4 | t = 3970 s, F4 | 370 s | au repos | `velxio_dev_scenario_4.png` |
| F5 | t = 3970 s, F5 | 370 s | au repos | `velxio_dev_scenario_5.png` |
| F6 | t = 3950 s, F6 | 350 s | au repos | `velxio_dev_scenario_6.png` |
| F7 | t = 3970 s, F7 | 370 s | au repos | `velxio_dev_scenario_7.png` |
| F8 | t = 3970 s, F8 | 370 s | au repos | `velxio_dev_scenario_8.png` |
| F9 | t = 3940 s, F9 | 340 s | **coupé dès 3900 s** (U_MIN) | `velxio_dev_scenario_9.png` |
| F10 | t = 3890 s, F10 | 290 s | au repos | `velxio_dev_scenario_10.png` |

Bilan : 10/10 défauts bien classés, 0 alarme sur NORMAL, délais 290-370 s, identiques à la
campagne native ; seul F9 commande le relais, par la sûreté.
Remarques : la console n'affiche qu'une ligne par minute environ, l'instant de première coupure
de F9 est donc celui de la première ligne affichée ; F10 affiche SH = -999.0 (valeur invalide).
Limites : voir le chapitre 5 du rapport (défauts imposés cohérents avec la matrice, bruit faible,
compresseur en marche continue).