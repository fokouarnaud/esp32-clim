# Interfaces électriques CF-DDF — ESP32-DevKitC V4 (clone 38 broches, WROOM-32)

Document de conception pour le câblage de la carte et le chapitre 3 du rapport.
Règle (AGENTS.md) : **uniquement des composants réels, référencés et achetables** ; disponibilité
au Cameroun vérifiée avec source et date, sinon marquée « à vérifier en boutique ».

> ⚠ Tout câblage 230 V se fait hors tension, par ou sous le contrôle de l'encadreur, et le
> schéma relais → contacteur est validé et signé avant mise sous tension (DoD Sûreté n°4).

## 1. Brochage ESP32

| GPIO | Fonction | Remarque |
|---|---|---|
| 2 | Commande relais de coupure (NPN, actif haut) | état bas au reset ; LED intégrée = témoin de coupure |
| 4 | DHT11 (data) | tirage 4,7–10 kΩ vers 3,3 V |
| 13 | Bus 1-Wire des 5 DS18B20 (T_REF, T_LIQ, T_EVI, T_ASP, T_AMB) | **tirage 4,7 kΩ** vers 3,3 V ; alimentation 3 fils (pas parasite) |
| 27 | CS carte microSD | tirage 10 kΩ vers 3,3 V |
| 18 / 19 / 23 | SPI SCK / MISO / MOSI | carte microSD |
| 21 / 22 | I2C SDA / SCL (DS3231 0x68, SSD1306 0x3C) | **une seule** paire de tirages 4,7 kΩ vers 3,3 V |
| 16 / 17 | UART2 RX / TX ↔ SIM800L TXD / RXD | diviseur sur RXD du SIM800L (voir §3) |
| 32 / 33 | ADC1 : pression HP / BP | après pont diviseur + filtre RC |
| 34 / 35 | ADC1 : courant compresseur / ventilateur évaporateur | entrée seule ; point milieu ≈ 1,3 V (15 kΩ / 10 kΩ, voir §2) |
| 36 (VP) | ADC1 : tension secteur (ZMPT101B) | entrée seule |
| 5 | Lecture du bypass S2 (2ᵉ pôle TBT, contact vers la masse) | tirage 10 kΩ vers 3,3 V + RC 10 kΩ/100 nF ; broche de démarrage maintenue haute (décision du 02/12/2026) |
| à éviter | 0, 12, 15 (démarrage), 6–11 (flash), ADC2 (inutilisable avec le WiFi) | |

## 2. Capteurs : ce qu'ils fournissent et l'adaptation vers 3,3 V

| Capteur | Signal fourni | Adaptation | Composants |
|---|---|---|---|
| DS18B20 étanche (×5) | numérique 1-Wire, 0,0625 °C, ±0,5 °C (−10…+85 °C), ±2 °C au-delà | **un seul bus** GPIO13, **tirage 4,7 kΩ** vers 3,3 V, alimentation 3 fils ; câble ≤ 10–20 m en étoile courte ; sondes identifiées par leur adresse ROM (`include/sondes.h`) | 5 sondes inox étanches, 4,7 kΩ, 100 nF près du connecteur |
| Transmetteur de pression HP/BP | 0,5–4,5 V, alimenté en 5 V | **pont diviseur** 10 kΩ (haut) / 12 kΩ (bas), rapport 0,545 → 4,5 V donne 2,45 V (limite de précision de l'ADC à 11 dB : 150–2450 mV) ; **filtre RC** 1 kΩ + 100 nF ; diode de protection vers 3,3 V conseillée | 10 kΩ + 12 kΩ (1 %), 1 kΩ, 100 nF (par voie) |
| DHT11 | numérique 1 fil, 3,3–5 V | **tirage 4,7–10 kΩ** vers 3,3 V (vérifier s'il est déjà sur le module) | 10 kΩ |
| SCT-013-030 (30 A/1 V) | tension alternative ±1,41 V crête | **point milieu ≈ 1,3 V** : 15 kΩ (vers 3,3 V) / 10 kΩ (vers masse) + 10 µF → signal centré dans la plage 150–2450 mV de l'ADC ; ±1,1 V utiles (≈ 23 A crête avec le -030, large pour un compresseur de ~3 A) | 15 kΩ, 10 kΩ, 10 µF, prise jack 3,5 mm |
| SCT-013-005 (ventilateur) | idem, 5 A/1 V | idem | idem |
| ZMPT101B | alternatif centré sur Vcc/2 | **alimenter le module en 3,3 V** ; régler le gain pour rester dans 0,15–2,45 V (plage de précision de l'ADC). Contrôle logiciel (`tensionSecteur`) : moyenne hors 1100–3000 codes, écrêtage ou < 80 V → U_SEC invalide (F10), jamais de coupure `U_MIN` sur capteur débranché | module ZMPT101B |
| ILS de porte | contact sec, lu **en tension** (3 niveaux) | câble 3 fils ; **côté ILS** : 10 kΩ vers 3,3 V et ILS + 10 kΩ vers GND ; **côté carte** : 100 kΩ vers GND + RC 10 kΩ / 100 nF → **GPIO39 (VN, ADC1_CH3)**. Fermée ≈ 1,57 V, ouverte ≈ 3,0 V, câble absent ou coupé ≈ 0 V → PORTE invalide (F10) ; seuils 0,5 V / 2,3 V (`ConfigCapteurs`) | ILS + aimant, 2 × 10 kΩ, 100 kΩ, 10 kΩ, 100 nF |
| PC817 dégivrage | côté 230 V | entrée : **2 × 47 kΩ 1 W en série + 1N4007 antiparallèle** ; sortie : collecteur → **GPIO14** avec **tirage 10 kΩ placé à côté de l'opto** (0 = dégivrage actif). Opto retiré : GPIO14 en l'air suit le tirage interne imposé (lecture au tirage bas puis haut : niveaux différents) → DEGIV invalide (F10). Côté 230 V non raccordé : indétectable instantanément ; aucun dégivrage vu depuis 24 h → DEGIV invalide (F10 : contrôler l'opto **et** la minuterie) | PC817, 2 × 47 kΩ 1 W, 1N4007, 10 kΩ |

## 3. Actionneurs, communication, alimentation

| Élément | Interface | Bonne pratique |
|---|---|---|
| **Relais de coupure** (JQC-3FF-S-Z 5 V, bobine 69 Ω / 71,4 mA) | GPIO2 → **470 Ω** → base **NPN** (2N2222, Ic max 600 mA) ; **10 kΩ base-masse** ; **diode 1N4007** en roue libre. Si le module relais possède déjà son transistor (module 3 broches VCC/GND/IN), vérifier qu'il est à **déclenchement haut** (« high level trigger ») : alors GPIO2 → IN suffit | fail-safe matériel : au reset la GPIO est en haute impédance, la résistance base-masse bloque le transistor → relais au repos → compresseur autorisé |
| **Contact NF du relais** | en série dans le circuit de commande de **KM1** : thermostat → pressostats HP/BP → **NF relais** → bobine KM1 | ne jamais couper la puissance compresseur directement ; **varistance ou RC** sur la bobine KM1 ; fusible sur le circuit de commande |
| Buzzer, voyant | **GPIO25** (buzzer), **GPIO26** (voyant), actifs haut ; une GPIO fournit au plus ~20 mA | buzzer actif 5 V via transistor NPN (base 1 kΩ) ; LED + 220–330 Ω |
| Écran SSD1306, RTC DS3231 | I2C | modules 3,3 V ; pile CR2032 sur le DS3231 |
| SIM800L | UART2 | alimentation **4,0 V / 2 A dédiée** (buck) + **≥ 1000 µF** au plus près ; **diviseur 1 kΩ / 2 kΩ** sur RXD (logique 2,8 V) ; antenne dégagée |
| Alimentation générale | HLK-10M05 (230 V → 5 V / 2 A) | fusible + varistance en entrée ; 5 V → régulateur 3,3 V de la carte ; masses communes en étoile ; 100 nF par module |
| Séparation | boîtier IP65 | zones 230 V et basse tension séparées, borniers distincts |

## 4. Disponibilité (à compléter en boutique — prix constatés dans la nomenclature)

| Composant | Statut | Source / date |
|---|---|---|
| ESP32-WROOM-32 DevKit 38 broches | possédé ; aussi en vente au Cameroun | [Composants Faciles (Douala)](https://composantsfaciles.dreamsmartitservices.com/en/microcontroleurs-et-microprocesseurs/392-esp32-esp-wroom-32-38-pin.html), [Djam](https://djam.odoo.com/en/shop/category/development-boards-modules-28) — 28/11/2026 |
| Relais JQC-3FF 5 V, DHT11 | possédés | — |
| Sondes DS18B20 étanches (×5) | **retenues** (révision du 28/11/2026, à la place de PT100 + MAX31865 non trouvés localement) | à confirmer en boutique |
| Transmetteurs de pression 0,5–4,5 V (1/4" SAE) | fournisseurs frigoristes ou en ligne | à vérifier |
| SIM800L | **non trouvé localement** à ce stade | à vérifier |
| SCT-013, ZMPT101B, DS3231, SSD1306, microSD, PC817, 2N2222, 1N4007, résistances, condensateurs | courants dans les boutiques Arduino | à vérifier en boutique (Mokolo, marché Central) |
| HLK-10M05, boîtier IP65, buck 4 V | à vérifier | — |

## 5. Équivalences en simulation (velxio.dev, banc complet du 04/12/2026)

Le tableau complet (composant velxio.dev, rôle, GPIO, pièce de l'armoire) est dans le `README.md`,
section « Banc velxio.dev ». Écarts avec l'armoire :

| Réel | Simulation |
|---|---|
| DS18B20 étanches | `pro-ds18b20` (vrai bus 1-Wire ; adresses ROM attribuées par le simulateur) |
| Transmetteur HP 0–34,5 bar + pont 10 k / 12 k | potentiomètre (aucun capteur > 10 bar dans velxio.dev) |
| Transmetteur BP 0–10 bar + pont | DFRobot SEN0257 (0,5–4,5 V) derrière le même pont 10 k / 12 k |
| SCT-013 030 / 005 + point milieu 15 k / 10 k | 2 × DFRobot SEN0098 (50 A), adaptés par `ddf/hal/adc_banc_velxio.h` |
| ZMPT101B | Seeed Grove AC Voltage Sensor, même adaptation |
| ILS de porte + réseau 10 k / 10 k / 100 k | interrupteur à glissière + mêmes résistances sur GPIO39 (position 0 = porte fermée ≈ 1,6 V) |
| Opto PC817 de dégivrage | PC817 + interrupteur à glissière (résistance E1) sur GPIO14 |
| Module relais JQC-3FF-S-Z | Grove Relay sur GPIO2 |
| DHT11, OLED SSD1306, DS3231, microSD, SIM800L, buzzer, voyant | mêmes composants, mêmes broches |

## 6. Valeurs vérifiées sur les fiches techniques (28/11/2026)

| Composant | Valeur de la fiche | Source |
|---|---|---|
| ESP32 ADC, atténuation 11 dB | plage de précision 150–2450 mV | [ESP-IDF ADC](https://docs.espressif.com/projects/esp-idf/en/v3.2.2/api-reference/peripherals/adc.html), [FAQ Espressif](https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/adc.html) |
| DS18B20 | ±0,5 °C (−10…+85 °C), −55…+125 °C, 12 bits en 750 ms max, tirage 4,7 kΩ | [fiche Maxim/ADI](https://wcm-cce.cldnet.analog.com/media/cn/technical-documentation/data-sheets/2812.pdf), [miroir](https://www.scribd.com/document/319156803/Temperature-Sensor-Data-Sheet) |
| SIM800L | 3,4–4,4 V (4,0 V recommandé), pics 2 A, UART 2,8 V max, ≥ 1000 µF | [Cirkit Designer](https://docs.cirkitdesigner.com/component/bc24ab86-e515-42a7-8adb-8142536680f5/sim800l), [manuel SIMCom](https://manualshive.com/en/manual/simcom/sim800l/1274849?page=21) |
| Relais JQC-3FF-S-Z 5 V | bobine 69 Ω ±10 %, 71,4 mA, 0,36 W ; contact 10 A 250 VAC | [fiche Tongling](https://datasheetcafe.com/jqc-3ff-s-z-relay-datasheet-pinout/), [Conrad](https://www.conrad.com/en/p/tianbo-electronics-hjr-3ff-s-z-5vdc-pcb-relay-5-v-dc-15-a-1-change-over-1-pc-s-1366512.html) |

Restent à confirmer sur leur fiche : transmetteurs de pression (modèle acheté), SCT-013 (version -030 / -005),
ZMPT101B, HLK-10M05, DHT11, DS3231, SSD1306 — dès que les références exactes achetées sont connues.

## 7. Fluide frigorigène et seuil de sûreté HP

Le fluide se règle dans `firmware/src/main_real.cpp` (constante `FLUIDE`) d'après la **plaque de
l'armoire ou l'étiquette de recharge** (l'étiquette du compresseur indique le fluide d'origine).
Le seuil `hp_max_bar` vaut par défaut la saturation bulle à 57 °C (CoolProp) et doit rester sous le
réglage du pressostat HP ; une valeur réglée par l'admin (NVS) reste prioritaire.

| Fluide | hp_max_bar par défaut (bar relatif) | Transmetteur HP conseillé |
|---|---|---|
| R404A | 26,0 | 0–500 psi (34,5 bar) |
| R507A | 26,6 | 0–500 psi |
| R407C | 24,9 | 0–500 psi |
| R22 | 21,7 | 0–500 psi |
| R290 | 18,9 | 0–500 psi (fluide inflammable : matériel et procédures adaptés) |
| R134a | 14,6 | 0–300 psi (meilleure résolution) |

**Transmetteur BP** : avec un tube capillaire, HP et BP s'équilibrent à l'arrêt. En R404A, la BP
atteint alors ≈ 13,3 bar relatifs à 30 °C et 15,2 bar à 35 °C (CoolProp, 29/11/2026). Un capteur
0–150 psi (10,3 bar) saturerait à chaque arrêt ; on retient donc **0–300 psi (20,7 bar)** côté BP.

## 7 bis. Schémas du rapport (29/11/2026)

Les schémas de circulation du fluide, de puissance et de commande, ainsi que la nomenclature,
sont dans `docs/schemas/` (TikZ/circuitikz, source unique `nomenclature.csv`), compilés par
`python docs/schemas/construire.py`. Point ouvert : la lecture de l'état du bypass S2 (US-C2,
« bypass journalisé ») demande un 2ᵉ pôle TBT et **une GPIO libre, encore à affecter** (aucune n'est
réservée dans le brochage actuel ; à décider avant le schéma KiCad). **Levé le 02/12/2026 : GPIO5.**

## 7 quater. Portail captif et étiquette QR (03/12/2026)

Le point d'accès « CF-DDF » est un portail captif : `DNSServer` répond 192.168.4.1 à tous les noms
et `ddf/web/portail.cpp` redirige les tests de connexion (Android `generate_204`, Apple
`hotspot-detect.html`, Windows `connecttest.txt`, Firefox `success.txt`) vers le tableau de bord.
Les accès par adresse IP (AP ou WiFi du site) et par `cf-ddf(.local)` ne sont jamais redirigés.
Étiquette QR du coffret : `docs/etiquette/gen_etiquette.py` (mot de passe lu dans `secrets.h`).

## 7 ter. Carte électronique (02/12/2026 ; schéma KiCad retiré le 04/12/2026)

La carte est montée sur une **plaque d'essai perforée en
bakélite 10 x 20 cm, très basse tension seule** (mise à jour du 03/12/2026, pas de circuit
imprimé) : ESP32 enfiché, adaptations, borniers à vis pour toutes les arrivées, zones disposées
comme le banc de capteurs velxio.dev (`docs/schemas/plaques/`). Le 230 V
(Q1, F1–F3, RV1, HLK-10M05, KM1, module relais, module opto) reste dans le coffret de l'armoire.
Le schéma KiCad et le générateur du plan de plaque sont retirés pour l'instant (historique git, commit
7ad1d78) : à refaire après validation du câblage par l'encadreur, avec le réseau de l'ILS et le
tirage de l'opto du 04/12/2026. Plan de plaque figé : `docs/schemas/plaques/cablage_plaque.md`.

## 8. Retrait du PCF8574 (29/11/2026)

Le PCF8574 avait été ajouté quand les 5 MAX31865 occupaient 5 broches de sélection SPI. Les DS18B20
partagent un seul fil (GPIO13) : les GPIO libérées suffisent pour le buzzer (25), le voyant (26),
l'ILS (39/VN) et l'opto (14). Un composant de moins à trouver au Cameroun (aucune source datée
trouvée), un câblage plus simple et, en simulation, plus de composant personnalisé.
GPIO39 est une entrée seule sans tirage interne : le 100 kΩ côté carte ramène un câble d'ILS absent à 0 V (invalide).
