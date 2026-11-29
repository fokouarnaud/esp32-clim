# Démonstrations vidéo CF-DDF (OBS Studio)

Ordre de passage pendant la soutenance. Vidéos dans `rapport/videos/` (ignoré par git, régénérables) ; présentation `rapport/presentation_demonstrations.pptx` (`python rapport/outils/build_demos.py`).
**Reproduire les résultats** : [`reproduire_demos.md`](reproduire_demos.md) ; banc de capteurs en ligne : <https://velxio.dev/fokouarnaud/esp32clim/>.
Enregistrement :`rapport/outils/enregistrer_demos.py` (OBS WebSocket) et `rapport/outils/demos/demo_console.ps1` ; scénarios Velxio pilotés par Playwright MCP (skill `enregistrer-demos`).

| Démo | Titre | Fichier | Durée | À observer | Résultat attendu |
|---|---|---|---|---|---|
| 1 | Tests unitaires du firmware | `01_tests_unitaires.mp4` | 133 s | pio test -e native : le cœur ddf_core (grandeurs, diagnostic, sûreté, alertes, journal) testé sur PC. | 326 tests sur 326 réussis |
| 2 | Campagne de simulation | `02_campagne_simulation.mp4` | 106 s | Le vrai contrôleur rejoue 11 scénarios × 20 graines et 7 jours sains par graine, référence apprise sur 24 h. | 200/200 défauts bien classés, 0 fausse alarme sur 140 jours |
| 3 | velxio.dev — fonctionnement sain | `03_velxio_NORMAL.mp4` | 90 s | ESP32 émulé : apprentissage, inhibition 5 min, puis surveillance jusqu'à t = 5400 s. | etat=AUCUN, aucune alarme, relais au repos |
| 4 | velxio.dev — F1 manque de fluide | `04_velxio_F1.mp4` | 82 s | Défaut injecté à t = 3600 s : la surchauffe monte, l'enceinte se réchauffe. | SUSPECT puis CONFIRME F1 à t = 3970 s (+370 s) |
| 5 | velxio.dev — F2 surcharge | `05_velxio_F2.mp4` | 73 s | Défaut injecté à t = 3600 s : HP et sous-refroidissement montent, surchauffe baisse. | CONFIRME F2 à t = 3970 s (+370 s) |
| 6 | velxio.dev — F3 mauvaise condensation | `06_velxio_F3.mp4` | 73 s | Défaut injecté à t = 3600 s : HP et approche du condenseur montent. | CONFIRME F3 à t = 3940 s (+340 s) |
| 7 | velxio.dev — F4 évaporateur givré | `07_velxio_F4.mp4` | 75 s | Défaut injecté à t = 3600 s : BP et surchauffe baissent, l'enceinte se réchauffe. | CONFIRME F4 à t = 3970 s (+370 s) |
| 8 | velxio.dev — F5 ventilateur évaporateur arrêté | `08_velxio_F5.mp4` | 76 s | Même signature que F4, mais courant du ventilateur nul : la matrice les distingue. | CONFIRME F5 à t = 3970 s (+370 s) |
| 9 | velxio.dev — F6 capillaire obstrué | `09_velxio_F6.mp4` | 73 s | Défaut injecté à t = 3600 s : surchauffe et sous-refroidissement montent ensemble. | CONFIRME F6 à t = 3950 s (+350 s) |
| 10 | velxio.dev — F7 compresseur inefficace | `10_velxio_F7.mp4` | 75 s | Défaut injecté à t = 3600 s : BP haute, HP basse, courant faible. | CONFIRME F7 à t = 3970 s (+370 s) |
| 11 | velxio.dev — F8 porte ou isolation | `11_velxio_F8.mp4` | 76 s | Défaut injecté à t = 3600 s : charge thermique accrue, BP et surchauffe montent. | CONFIRME F8 à t = 3970 s (+370 s) |
| 12 | velxio.dev — F9 sous-tension, coupure de sûreté | `12_velxio_F9.mp4` | 73 s | Tension secteur à 175 V : la sûreté coupe le compresseur avant même le diagnostic. | relais=COUPE dès t = 3900 s, CONFIRME F9 à t = 3940 s |
| 13 | velxio.dev — F10 défaut de capteur | `13_velxio_F10.mp4` | 76 s | Transmetteur BP débranché : la mesure devient invalide (SH = -999), jamais 0. | CONFIRME F10 à t = 3890 s (+290 s), aucun faux F1–F9 |
| 14 | Cas de test de sûreté | `14_tests_surete.mp4` | 24 s | test_surete et test_controleur en détail : coupure HP, surintensité, sous-tension, anti-court-cycle, verrouillage, bypass ; relais jamais commandé par F1–F8 et F10. | 12/12 et 18/18 cas réussis |
| 15 | velxio.dev — banc de capteurs, coupure HP | `15_banc_capteurs_coupure_hp.mp4` | 65 s | Banc à composants achetables (5 DS18B20, DHT22, potentiomètres HP/BP, OLED) ; on tourne le potentiomètre HP au-delà de 26 bar. | HP ≈ 30 bar : voyant RELAIS allumé (sûreté HP_MAX), diagnostic inchangé |
