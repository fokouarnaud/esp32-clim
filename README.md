# CF-DDF — détection et diagnostic de défauts d'une armoire frigorifique négative par ESP32

Projet de formation, spécialité Froid et climatisation, CFP « La Vocation » (Odza, Yaoundé),
année 2026‑2027. Encadreur : M. Junior. Étudiants : Fokou Arnaud, Naoussi Leonel.

Cible : armoire inox, groupe Electrolux MR22T, R404A, environ −18 °C, détente par capillaire,
dégivrage électrique. Un ESP32 mesure températures, pressions, courants et tension, calcule
surchauffe et sous-refroidissement, reconnaît le défaut probable parmi F1 à F10, alerte sans
internet (SMS, buzzer, OLED, page web locale) et ne coupe le compresseur que sur haute pression,
surintensité ou sous-tension sévère.

## Essayer tout de suite

- **Simulation en ligne (velxio.dev, offre gratuite)** : générer le projet puis l'importer
  (*File → Import project*) : le même `main_real.cpp` que l'armoire y tourne sur le banc décrit
  plus bas. **Run**, puis le moniteur série (icône écran en haut à droite) : une ligne par minute
  simulée `t=…s etat=… defaut=…`. Tourner le potentiomètre HP au-delà de 26 bar : le relais coupe
  (`HP_MAX`), buzzer et voyant s'allument ; le ramener : réarmement après 5 min, buzzer muet.
  Après 3 coupures en 1 h, `relais=COUPE_VERROUILLE` : taper `REARMER` dans le champ « Send » du
  moniteur série (sur l'armoire : console USB ou bouton admin de la page web, jamais par SMS).
- **Reproduire toutes les démonstrations et les résultats du rapport** :
  [`docs/reproduire_demos.md`](docs/reproduire_demos.md).

```sh
git clone https://github.com/fokouarnaud/esp32-clim.git && cd esp32-clim
cd firmware && pio test -e native && pio run -e velxio && cd ..   # 386 tests unitaires
python simulation/preparer_velxio.py tout            # simulation/velxio/cf-ddf-capteurs.vlx + scénarios 0..10
python simulation/campagne/lancer_campagne.py        # 200/200 défauts bien classés, 0 fausse alarme
```

## Tester le tableau de bord sur smartphone

Sur l'armoire, l'ESP32 crée son propre WiFi « CF-DDF » (WPA2) et sert le tableau de bord, sans
application ni internet, à portée du WiFi (quelques dizaines de mètres ; au-delà, ce sont les SMS).

**1. Sans matériel : banc sur PC** (vrai contrôleur du firmware, même page, défaut F3 rejoué)

```sh
python simulation/tableau_web/serveur_banc.py 3 3500 1.0
```

- navigateur du PC : <http://localhost:8080> ;
- smartphone sur le **même WiFi que le PC** : `http://<adresse IP du PC>:8080` (`ipconfig` donne
  l'adresse ; autoriser Python dans le pare-feu Windows si la page ne répond pas) ;
- smartphone Android en USB (débogage USB) : `adb reverse tcp:8080 tcp:8080`, puis
  <http://localhost:8080> dans Chrome.

Attendu : « En direct », puis « Défaut suspecté F3 », puis « Défaut confirmé F3 » avec la fiche
« Que faire ? ». Le banc ne reproduit ni le point d'accès ni le portail captif.

**2. Avec un ESP32 : point d'accès, portail captif et étiquette QR**

```sh
cp firmware/include/secrets.example.h firmware/include/secrets.h   # puis y mettre un vrai mot de passe
cd firmware && pio run -e real -t upload && cd ..
python docs/etiquette/gen_etiquette.py        # étiquette QR (non versionnée) dans docs/etiquette/_build/
```

1. Scanner le QR « WiFi » de l'étiquette (ou rejoindre « CF-DDF » avec le mot de passe).
2. Le téléphone propose « Se connecter au réseau » : le tableau de bord s'ouvre seul.
3. Sinon, second QR ou `http://192.168.4.1` ; `http://cf-ddf.local` marche sur les appareils qui
   résolvent les noms mDNS (PC, iPhone, Android 12 et plus), sans garantie avant Android 12.
   Essai réel du 03/12/2026 (ESP32 sans capteurs, Android 14) : les trois accès marchent
   ([preuves](docs/preuves/US-E1/)).

Sans capteurs branchés, les voies absentes s'affichent « invalide » (jamais 0) et lèvent F10,
sans couper le compresseur : sondes DS18B20, tension secteur et, depuis le 04/12/2026, courants
(entrée sans point milieu) et pressions (entrée en l'air : le tirage interne de GPIO32/33, activé
le temps d'une lecture, la fait tomber sous 0,1 V alors qu'un transmetteur relié tient au moins 0,24 V).
Limite connue : une pince SCT-013 débranchée d'une plaque câblée se lit 0 A (point milieu présent).

**3. Essais WiFi du 04/12/2026**

| Essai | Résultat |
|---|---|
| ESP32 réel : point d'accès « CF-DDF » | visible en WPA2, tableau de bord en 1,4 s (≤ 3 s), smartphone OK |
| ESP32 réel : portail captif (`/generate_204`) | redirection 302 vers le tableau de bord |
| ESP32 réel : écriture sans session (`/api/bypass`, `/api/parametres`) | refusée, HTTP 401 |
| ESP32 réel : tension absente | `U_SEC` invalide, F10, relais non coupé |
| velxio.dev : WiFi « Velxio-GUEST » | connecté (10.13.37.42), serveur web démarré |
| velxio.dev : ouvrir la page depuis le navigateur | **impossible en offre gratuite** : passerelle IoT payante (HTTP 402) |

## Banc velxio.dev : composants, rôle et remplacement sur l'armoire

Le banc (`simulation/preparer_velxio.py`) ne contient que des pièces réelles du catalogue velxio.dev,
et seulement celles qu'utilise le firmware, câblées sur les mêmes GPIO que la plaque d'essai.
Velxio n'affiche que le nom de catalogue ; la légende est en tête de `sketch.ino`.

| Sur velxio.dev | Rôle dans le banc | GPIO | Sur l'armoire (env `real`) |
|---|---|---|---|
| ESP32-DevKitC V4 | carte, même firmware `main_real.cpp` | — | ESP32-WROOM-32 DevKit 38 broches (clone DevKitC V4) |
| 5 × DS18B20 + 4,7 kΩ | T_REF, T_LIQ, T_EVI, T_ASP, T_AMB (bus 1-Wire) | 13 | 5 sondes DS18B20 étanches 3 fils, pâte thermique, collier, Armaflex |
| DHT11 | air entrée condenseur + HR local | 4 | DHT11 (possédé), hors enceinte |
| Potentiomètre | HP (aucun capteur > 10 bar dans velxio.dev) | 32 | transmetteur 0-34,5 bar 0,5-4,5 V sur Schrader HP, pont 10 k / 12 k |
| DFRobot SEN0257 + 10 k / 12 k | BP | 33 | transmetteur 0-10 bar 0,5-4,5 V sur Schrader BP, même pont |
| 2 × DFRobot SEN0098 (50 A) | I compresseur, I ventilateur évaporateur | 34, 35 | 2 pinces SCT-013 (030 et 005) sur point milieu 15 k / 10 k |
| Seeed Grove AC Voltage Sensor | tension secteur | 36 (VP) | module ZMPT101B |
| Interrupteur à glissière + 10 k / 10 k / 100 kΩ | contact ILS de porte lu en tension (0 = fermée ≈ 1,6 V, 1 = ouverte ≈ 3 V) | 39 (VN) | ILS de porte + aimant, même réseau ; câble absent = 0 V = invalide (F10) |
| Interrupteur + 1 kΩ + PC817 + 10 kΩ | état de la résistance de dégivrage E1 (opto retiré ou aucun dégivrage en 24 h = invalide) | 14 | opto PC817 sur la résistance de dégivrage (230 V, câblé par l'encadreur) |
| Module relais Grove | coupure compresseur (HP, I, U graves) | 2 | module relais 5 V JQC-3FF-S-Z, contact NF en série vers la bobine du contacteur KM1 |
| Buzzer, LED rouge + 220 Ω | alarme locale, voyant | 25, 26 | buzzer actif, voyant |
| OLED SSD1306, DS3231 | écran, horloge | 21/22 (I2C) | mêmes modules |
| Carte microSD | journal CSV 10 s | 18/19/23, CS 27 | module microSD |
| SIM800L (panneau SMS) | SMS et appels | 16/17 | SIM800L + buck 4 V / 2 A + ≥ 1000 µF |
| WiFi « Velxio-GUEST » (client) | réseau virtuel du simulateur | — | point d'accès « CF-DDF » (+ WiFi du site en option) |

Seules différences de code, propres à l'env `velxio` (`CF_DDF_VELXIO`) : adaptation des modules de
courant/tension de velxio.dev (`ddf/hal/adc_banc_velxio.h`, testée), temps accéléré (1 cycle DDF de
10 s simulées toutes les 200 ms), réseau « Velxio-GUEST », et ESP Async WebServer / AsyncTCP copiées
dans le projet (velxio.dev ne sait pas les compiler depuis son catalogue, voir `preparer_velxio.py`).
Le cœur `ddf/` est identique au bit près.

## Résultats en simulation (chapitre 5 du rapport)

| Critère | Cible | Simulation |
|---|---|---|
| Bon classement des défauts | ≥ 80 % | 100 % (200/200) |
| Délai de détection | ≤ 15 min | 290 à 380 s (≤ 550 s avec rampe lente) |
| Fausses alarmes en fonctionnement sain | ≤ 1 / semaine | 0 sur 140 jours |
| Coupure seulement sur défaut grave | HP, I, U | seul F9 (`U_MIN`) |

Les essais sur l'armoire réelle restent à réaliser.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `firmware/` | PlatformIO : cœur `lib/ddf_core` (C++14, testé sur PC), envs `native`, `sim`, `sim_capteurs`, `real`, `velxio` |
| `simulation/` | campagne native, paquets velxio.dev (`preparer_velxio.py`), banc du tableau de bord smartphone (`tableau_web/`), banc des alertes SMS (`alertes/`), résultats CSV |
| `rapport/` | rapport LaTeX, article de revue, présentations, outils de génération |
| `docs/` | conception, schémas TikZ, preuves par User Story, index des démos (`demos.md`) |

Cahier des charges, User Stories et Definition of Done : [`AGENTS.md`](AGENTS.md).
Aucun identifiant ni mot de passe n'est versionné (`secrets.h` est ignoré par git).
