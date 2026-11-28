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
