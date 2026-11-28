# Interfaces électriques CF-DDF — ESP32-DevKitC V4 (clone 38 broches, WROOM-32)

Document de conception pour le schéma KiCad et le chapitre 3 du rapport.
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
| 21 / 22 | I2C SDA / SCL (PCF8574 0x20, DS3231 0x68, SSD1306 0x3C) | **une seule** paire de tirages 4,7 kΩ vers 3,3 V |
| 16 / 17 | UART2 RX / TX ↔ SIM800L TXD / RXD | diviseur sur RXD du SIM800L (voir §3) |
| 32 / 33 | ADC1 : pression HP / BP | après pont diviseur + filtre RC |
| 34 / 35 | ADC1 : courant compresseur / ventilateur évaporateur | entrée seule ; point milieu 1,65 V |
| 36 (VP) | ADC1 : tension secteur (ZMPT101B) | entrée seule |
| à éviter | 0, 12, 15 (démarrage), 6–11 (flash), ADC2 (inutilisable avec le WiFi) | |

## 2. Capteurs : ce qu'ils fournissent et l'adaptation vers 3,3 V

| Capteur | Signal fourni | Adaptation | Composants |
|---|---|---|---|
| DS18B20 étanche (×5) | numérique 1-Wire, 0,0625 °C, ±0,5 °C (−10…+85 °C), ±2 °C au-delà | **un seul bus** GPIO13, **tirage 4,7 kΩ** vers 3,3 V, alimentation 3 fils ; câble ≤ 10–20 m en étoile courte ; sondes identifiées par leur adresse ROM (`include/sondes.h`) | 5 sondes inox étanches, 4,7 kΩ, 100 nF près du connecteur |
| Transmetteur de pression HP/BP | 0,5–4,5 V, alimenté en 5 V | **pont diviseur** 10 kΩ (haut) / 20 kΩ (bas), rapport 0,667 → max 3,0 V ; **filtre RC** 1 kΩ + 100 nF ; diode de protection vers 3,3 V conseillée | 2 × 10 kΩ + 20 kΩ (1 %), 1 kΩ, 100 nF |
| DHT11 | numérique 1 fil, 3,3–5 V | **tirage 4,7–10 kΩ** vers 3,3 V (vérifier s'il est déjà sur le module) | 10 kΩ |
| SCT-013-030 (30 A/1 V) | tension alternative ±1,41 V crête | **point milieu** : 2 × 10 kΩ entre 3,3 V et masse + 10 µF → signal centré sur 1,65 V | 2 × 10 kΩ, 10 µF, prise jack 3,5 mm |
| SCT-013-005 (ventilateur) | idem, 5 A/1 V | idem | idem |
| ZMPT101B | alternatif centré sur Vcc/2 | **alimenter le module en 3,3 V** ; régler le gain pour rester dans 0,2–3,1 V | module ZMPT101B |
| ILS de porte | contact sec | **tirage 10 kΩ** vers 3,3 V + anti-rebond 10 kΩ / 100 nF → PCF8574 P3 | ILS + aimant, 10 kΩ, 100 nF |
| PC817 dégivrage | côté 230 V | entrée : **2 × 47 kΩ 1 W en série + 1N4007 antiparallèle** ; sortie : collecteur → P4 avec **tirage 10 kΩ** | PC817, 2 × 47 kΩ 1 W, 1N4007, 10 kΩ |

## 3. Actionneurs, communication, alimentation

| Élément | Interface | Bonne pratique |
|---|---|---|
| **Relais de coupure** (JQC-3FF-S-Z 5 V) | GPIO2 → 1 kΩ → base **NPN** (2N2222 / BC547) ; **10 kΩ base-masse** ; **diode 1N4007** en roue libre sur la bobine | fail-safe matériel : au reset la GPIO est en haute impédance, la résistance base-masse bloque le transistor → relais au repos → compresseur autorisé |
| **Contact NF du relais** | en série dans le circuit de commande de **KM1** : thermostat → pressostats HP/BP → **NF relais** → bobine KM1 | ne jamais couper la puissance compresseur directement ; **varistance ou RC** sur la bobine KM1 ; fusible sur le circuit de commande |
| Buzzer, voyant | PCF8574 P1, P2 (actifs bas) | buzzer actif 5 V via transistor si > 20 mA |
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
| PCF8574 (module « I/O expansion » ou adaptateur I2C de LCD 1602/2004, qui est une carte PCF8574) | courant dans les kits Arduino | à vérifier en boutique ; **« pcf8574q » = nom du modèle de simulation Velxio, pas une référence commerciale** |
| SCT-013, ZMPT101B, DS3231, SSD1306, microSD, PC817, 2N2222, 1N4007, résistances, condensateurs | courants dans les boutiques Arduino | à vérifier en boutique (Mokolo, marché Central) |
| HLK-10M05, boîtier IP65, buck 4 V | à vérifier | — |

## 5. Équivalences en simulation (Velxio)

| Réel | Simulation |
|---|---|
| DS18B20 | valeurs du modèle (DS18B20 en option payante dans Velxio) |
| Transmetteur + pont diviseur | potentiomètre (tension après le pont, 0–3,3 V) |
| DHT11 | DHT22 (seul modèle disponible ; même bibliothèque) |
| PCF8574 (sorties buzzer/voyant) | composant personnalisé `pcf8574q` |
| ILS de porte, opto dégivrage | valeurs du modèle (entrées des composants personnalisés non pilotables par un interrupteur passif dans Velxio) |
| NPN + relais | voyant sur GPIO2 (actif haut) |
| SCT-013, ZMPT101B | valeurs du modèle (pas d'équivalent dans Velxio) |
