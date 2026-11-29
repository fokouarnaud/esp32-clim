# Preuves US-G1 / US-G3 — simulation Velxio avec sondes et capteurs câblés (28/11/2026)

Paquet : `python simulation/preparer_velxio.py capteurs` (env `sim_capteurs`). Mêmes pilotes que
l'env `real` : 5 × MAX31865 (composant personnalisé `max31865`, registres identiques au faux
composant de `test_max31865`), PCF8574 (composant `pcf8574q`), DHT22, potentiomètres HP/BP (tension
après pont diviseur), OLED SSD1306, relais sur GPIO2. Bibliothèques à déclarer dans Velxio :
Adafruit GFX, Adafruit Unified Sensor, Adafruit SSD1306, DHT sensor library, Adafruit BusIO.

| Essai | Sortie série | Voyants | Capture |
|---|---|---|---|
| Réglages sains | `etat=AUCUN HP=18.20 BP=1.02 SH=7.9 T_AMB=-18.0 T_ACO=30.0` (après inhibition de démarrage) | aucun | `velxio_capteurs_sain.png` |
| Potentiomètre HP à 870/1023 | `HP=32.37` > 26 bar | **RELAIS allumé** (sûreté HP_MAX) ; ALARME éteint (pas de signature de défaut complète) | `velxio_capteurs_hp_coupure.png` |
| Sonde PT100 « débranchée » (essai précédent) | `CONFIRME F10` à t = 290 s | — | — |

Limites de la simulation (documentées) :
- I compresseur, I ventilateur, U secteur : valeurs du modèle (pas de SCT-013 / ZMPT101B dans Velxio).
- Porte et dégivrage : valeurs du modèle. Les entrées d'un composant personnalisé Velxio ne voient
  pas le niveau imposé par un interrupteur passif ; la lecture PCF8574 est couverte par
  `test_pcf8574` et sera vérifiée sur la carte réelle.
- Masse de la carte ESP32 Velxio : broche `GND` (pas `GND.1`) ; `analogReadMilliVolts()` sans
  étalonnage sous QEMU (l'adaptateur bascule sur la conversion brute).

Révision du 28/11/2026 : les PT100 + MAX31865 sont remplacées par des DS18B20 (disponibles
localement). Le composant personnalisé `max31865` est retiré ; en simulation, les 5 températures
viennent désormais du modèle (DS18B20 en option payante dans Velxio). Les essais ci-dessus
restent valables pour les pressions, le DHT, l'OLED et le relais.

## Révision du 29/11/2026 — carte ESP32-DevKitC V4

Le diagramme utilise désormais la carte réelle du projet : type Velxio
`board-velxio-esp32-devkit-c-v4` (« ESP32 DevKit C V4 » ; masses `GND.1/2/3`, GPIO36 = `VP`).
Essai refait (paquet `capteurs`, 6 bibliothèques dont OneWire) : « Compiling for ESP32 DevKit C V4…
✓ Compilation successful », puis `t=480s etat=AUCUN defaut=- T_AMB=-18.2 T_ASP=-22.0 HP=18.15
BP=1.01 T_ACO=30.0 porte=0 degiv=0 SH=8.0` ; OLED « Etat OK / Aucun defaut ».
`velxio_capteurs_sain.png` est remplacée par cette capture (sans MAX31865).
`velxio_capteurs_hp_coupure.png` date de l'ancienne carte et de l'ancien pont (0,66) : à refaire.

## Révision du 29/11/2026 — velxio.dev en ligne, composants achetables uniquement

Banc `capteurs` sans PCF8574 ni composant personnalisé : 5 DS18B20 réels (`pro-ds18b20`, gratuit
dans l'éditeur en ligne) sur GPIO13 + 4,7 kΩ, DHT22, potentiomètres HP/BP, ILS (GPIO39) et opto
(GPIO14) en interrupteurs, buzzer / voyant / relais sur GPIO25 / 26 / 2, OLED. Sortie série :
`DS18B20 trouvees : 5 (attendu 5)`, `Sondes identifiees par leur temperature`, puis
`t=360s etat=AUCUN defaut=- T_REF=87.1 T_LIQ=37.7 T_EVI=-28.8 T_ASP=-22.1 T_AMB=-18.2 HP=18.14
BP=1.01 T_ACO=30.0 porte=0 degiv=0 SH=7.8`. Capture : `velxio_dev_ds18b20_sain.png`.
Coupure HP (sûreté US-C1) sur le même banc : potentiomètre HP à 672 → `HP=30.00` > 26 bar →
voyants RELAIS, BUZZER et ALARME allumés ; diagnostic `etat=AUCUN` (la coupure relève de la
sûreté, pas d'un défaut F1–F10). Capture : `velxio_dev_coupure_hp.png` (remplace
`velxio_capteurs_hp_coupure.png`, ancienne carte et ancien pont).
