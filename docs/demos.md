# Démonstrations vidéo CF-DDF (OBS Studio)

Ordre de passage pendant la soutenance. Vidéos dans `rapport/videos/` (ignoré par git, régénérables) ; présentation `rapport/presentation_demonstrations.pptx` (`python rapport/outils/build_demos.py`).
**Reproduire les résultats** : [`reproduire_demos.md`](reproduire_demos.md) ; banc de capteurs en ligne : <https://velxio.dev/fokouarnaud/esp32clim/>.
Enregistrement :`rapport/outils/enregistrer_demos.py` (OBS WebSocket) et `rapport/outils/demos/demo_console.ps1` ; scénarios Velxio pilotés par Playwright MCP (skill `enregistrer-demos`).

| Démo | Titre | Fichier | Durée | À observer | Résultat attendu |
|---|---|---|---|---|---|
| 1 | Tests unitaires du firmware | `01_tests_unitaires.mp4` | 165 s | pio test -e native : le cœur ddf_core (grandeurs, diagnostic, sûreté, alertes, journal) testé sur PC. | 367 tests sur 367 réussis |
| 2 | Campagne de simulation | `02_campagne_simulation.mp4` | 104 s | Le vrai contrôleur rejoue 11 scénarios × 20 graines et 7 jours sains par graine, référence apprise sur 24 h. | 200/200 défauts bien classés, 0 fausse alarme sur 140 jours |
| 3 | velxio.dev — fonctionnement sain | `03_velxio_NORMAL.mp4` | 176 s | Banc complet, firmware de l'armoire : inhibition 5 min, puis surveillance jusqu'à t = 5400 s. | etat=AUCUN, aucune alarme, relais au repos |
| 4 | velxio.dev — F1 manque de fluide | `04_velxio_F1.mp4` | 136 s | Défaut injecté à t = 3600 s : la surchauffe monte, l'enceinte se réchauffe. | SUSPECT puis CONFIRME F1 à t = 3970 s (+370 s) |
| 5 | velxio.dev — F2 surcharge | `05_velxio_F2.mp4` | 137 s | Défaut injecté à t = 3600 s : HP et sous-refroidissement montent, surchauffe baisse. | CONFIRME F2 à t = 3970 s (+370 s) |
| 6 | velxio.dev — F3 mauvaise condensation | `06_velxio_F3.mp4` | 141 s | Défaut injecté à t = 3600 s : HP et approche du condenseur montent. | CONFIRME F3 à t = 3940 s (+340 s) |
| 7 | velxio.dev — F4 évaporateur givré | `07_velxio_F4.mp4` | 139 s | Défaut injecté à t = 3600 s : BP et surchauffe baissent, l'enceinte se réchauffe. | CONFIRME F4 à t = 3970 s (+370 s) |
| 8 | velxio.dev — F5 ventilateur évaporateur arrêté | `08_velxio_F5.mp4` | 141 s | Même signature que F4, mais courant du ventilateur nul : la matrice les distingue. | CONFIRME F5 à t = 3970 s (+370 s) |
| 9 | velxio.dev — F6 capillaire obstrué | `09_velxio_F6.mp4` | 137 s | Défaut injecté à t = 3600 s : surchauffe et sous-refroidissement montent ensemble. | CONFIRME F6 à t = 3950 s (+350 s) |
| 10 | velxio.dev — F7 compresseur inefficace | `10_velxio_F7.mp4` | 136 s | Défaut injecté à t = 3600 s : BP haute, HP basse, courant faible. | CONFIRME F7 à t = 3970 s (+370 s) |
| 11 | velxio.dev — F8 porte ou isolation | `11_velxio_F8.mp4` | 134 s | Défaut injecté à t = 3600 s : charge thermique accrue, BP et surchauffe montent. | CONFIRME F8 à t = 3970 s (+370 s) |
| 12 | velxio.dev — F9 sous-tension, coupure de sûreté | `12_velxio_F9.mp4` | 137 s | Tension secteur à 175 V : la sûreté coupe le compresseur avant même le diagnostic. | relais=COUPE dès t = 3900 s, CONFIRME F9 à t = 3940 s |
| 13 | velxio.dev — F10 défaut de capteur | `13_velxio_F10.mp4` | 133 s | Transmetteur BP débranché : la mesure devient invalide (SH = -999), jamais 0. | CONFIRME F10 à t = 3890 s (+290 s), aucun faux F1–F9 |
| 14 | Cas de test de sûreté | `14_tests_surete.mp4` | 25 s | test_surete et test_controleur en détail : coupure HP, surintensité, sous-tension, anti-court-cycle, verrouillage, bypass ; relais jamais commandé par F1–F8 et F10 ; capteur de tension débranché : F10, jamais de coupure U_MIN. | 12/12, 18/18 et 17/17 cas réussis |
| 15 | velxio.dev — banc de capteurs, coupure HP | `15_banc_capteurs_coupure_hp.mp4` | 68 s | Banc complet en direct (le firmware de l'armoire lit les capteurs du banc) ; on tourne le potentiomètre qui remplace le transmetteur HP au-delà de 26 bar. | 18,1 bar sain ; relais=COUPE dès HP = 26,3 bar (sûreté HP_MAX), diagnostic toujours etat=AUCUN |
| 16 | Tableau de bord sur smartphone | `16_tableau_smartphone.mp4` | 48 s | Page servie par l'ESP32 (ici par le banc PC avec le vrai contrôleur), ouverte dans Chrome (thème clair) sur un Infinix X6525D (Android 14) ; défaut F3 rejoué, mise à jour en direct par WebSocket. | « En direct » ; normal, puis Défaut suspecté F3, puis Défaut confirmé F3 avec la fiche « Que faire ? » |
| 17 | Alertes sans internet : SMS, appel, SMS ETAT | `17_alertes_sms.mp4` | 33 s | Vrai contrôleur, vraie gestion des notifications et vrai pilote AT ; seul le SIM800L est simulé. Un contact envoie « ETAT », un numéro inconnu est ignoré, puis F3 est confirmé. | SMS d'alerte au cycle de confirmation (t = 3940 s), appel et escalade après 600 s, « OK » acquitte |
