# Câblage CF-DDF sur 8 plaques perforées 4 x 6 cm (KAMEU SHOPs)

Trous comptés depuis le coin haut gauche, vue côté composants (C = colonne 0–13, L = ligne 0–19).
Plaque A : chaque broche du support J1 (col. 2) / J2 (col. 12) est reliée par un pont de soudure
à la broche de même numéro de la barrette mâle HA1 (col. 0) / HA2 (col. 13).

## Plaque A — ESP32

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | HA1.1 (C0-L0) → J1.1 (C2-L0) → C11.1 (C5-L0) |
| +5V | HA1.19 (C0-L18) → J1.19 (C2-L18) → C12.1 (C5-L3) |
| BUZ | HA1.9 (C0-L8) → J1.9 (C2-L8) |
| BYPASS | J2.10 (C12-L9) → HA2.10 (C13-L9) |
| DEGIV | HA1.12 (C0-L11) → J1.12 (C2-L11) |
| DHT | J2.13 (C12-L12) → HA2.13 (C13-L12) |
| GND | HA1.14 (C0-L13) → J1.14 (C2-L13) → C12.2 (C6-L3) → C11.2 (C6-L0) → J2.1 (C12-L0) → HA2.1 (C13-L0) → HA2.7 (C13-L6) → J2.7 (C12-L6) |
| I_CMP | HA1.5 (C0-L4) → J1.5 (C2-L4) |
| I_VEV | HA1.6 (C0-L5) → J1.6 (C2-L5) |
| MISO | J2.8 (C12-L7) → HA2.8 (C13-L7) |
| MOSI | J2.2 (C12-L1) → HA2.2 (C13-L1) |
| ONEWIRE | HA1.15 (C0-L14) → J1.15 (C2-L14) |
| PORTE | HA1.4 (C0-L3) → J1.4 (C2-L3) |
| P_BP | HA1.8 (C0-L7) → J1.8 (C2-L7) |
| P_HP | HA1.7 (C0-L6) → J1.7 (C2-L6) |
| RELAIS | J2.15 (C12-L14) → HA2.15 (C13-L14) |
| RX2 | J2.12 (C12-L11) → HA2.12 (C13-L11) |
| SCK | J2.9 (C12-L8) → HA2.9 (C13-L8) |
| SCL | J2.3 (C12-L2) → HA2.3 (C13-L2) |
| SDA | J2.6 (C12-L5) → HA2.6 (C13-L5) |
| SD_CS | HA1.11 (C0-L10) → J1.11 (C2-L10) |
| TX2 | J2.11 (C12-L10) → HA2.11 (C13-L10) |
| U_SEC | HA1.3 (C0-L2) → J1.3 (C2-L2) |
| VOY | HA1.10 (C0-L9) → J1.10 (C2-L9) |
| unconnected-(J1-Pin_13-Pad13) | HA1.13 (C0-L12) → J1.13 (C2-L12) |
| unconnected-(J1-Pin_16-Pad16) | HA1.16 (C0-L15) → J1.16 (C2-L15) |
| unconnected-(J1-Pin_17-Pad17) | HA1.17 (C0-L16) → J1.17 (C2-L16) |
| unconnected-(J1-Pin_18-Pad18) | HA1.18 (C0-L17) → J1.18 (C2-L17) |
| unconnected-(J1-Pin_2-Pad2) | HA1.2 (C0-L1) → J1.2 (C2-L1) |
| unconnected-(J2-Pin_14-Pad14) | J2.14 (C12-L13) → HA2.14 (C13-L13) |
| unconnected-(J2-Pin_16-Pad16) | J2.16 (C12-L15) → HA2.16 (C13-L15) |
| unconnected-(J2-Pin_17-Pad17) | J2.17 (C12-L16) → HA2.17 (C13-L16) |
| unconnected-(J2-Pin_18-Pad18) | J2.18 (C12-L17) → HA2.18 (C13-L17) |
| unconnected-(J2-Pin_19-Pad19) | J2.19 (C12-L18) → HA2.19 (C13-L18) |
| unconnected-(J2-Pin_4-Pad4) | J2.4 (C12-L3) → HA2.4 (C13-L3) |
| unconnected-(J2-Pin_5-Pad5) | J2.5 (C12-L4) → HA2.5 (C13-L4) |

## Plaque B — Pressions HP / BP

| Réseau | Chaîne de câblage |
|---|---|
| +5V | HB.1 (C0-L19) → J7.1 (C1-L9) → J6.1 (C1-L2) |
| GND | C3.2 (C1-L14) → HB.2 (C1-L19) → J7.3 (C5-L9) → R8.2 (C9-L7) → R11.2 (C12-L7) → C4.2 (C13-L14) → J6.3 (C5-L2) |
| P_BP | HB.4 (C3-L19) → R12.2 (C9-L14) → C4.1 (C12-L14) |
| P_BP_DIV | R12.1 (C9-L18) → R11.1 (C12-L11) → R10.2 (C12-L0) |
| P_BP_IN | J7.2 (C3-L9) → R10.1 (C12-L4) |
| P_HP | C3.1 (C0-L14) → R9.2 (C6-L14) → HB.3 (C2-L19) |
| P_HP_DIV | R9.1 (C6-L18) → R8.1 (C9-L11) → R7.2 (C9-L0) |
| P_HP_IN | J6.2 (C3-L2) → R7.1 (C9-L4) |

## Plaque C — Courants et tension secteur

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | HC.1 (C0-L19) → R15.1 (C13-L11) → R13.1 (C13-L4) → J10.1 (C10-L0) |
| GND | R16.2 (C0-L10) → C5.2 (C4-L11) → C6.2 (C8-L13) → R14.2 (C10-L5) → J10.3 (C10-L2) → HC.2 (C1-L19) |
| I_CMP | J8.T (C2-L3) → HC.3 (C2-L19) |
| I_VEV | HC.4 (C3-L19) → J9.T (C7-L3) |
| MID1 | J8.S (C1-L2) → C5.1 (C3-L11) → R14.1 (C10-L9) → R13.2 (C13-L0) |
| MID2 | R16.1 (C0-L14) → C6.1 (C7-L13) → J9.S (C6-L2) → R15.2 (C13-L7) |
| U_SEC | HC.5 (C4-L19) → J10.2 (C10-L1) |

## Plaque D — Arrivée 5 V, relais, opto dégivrage

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | HD.2 (C1-L19) → R5.1 (C7-L18) → J5.1 (C2-L12) |
| +5V | HD.1 (C0-L19) → C1.1 (C7-L10) → C2.1 (C11-L9) → J4.1 (C9-L5) → J3.1 (C2-L3) |
| DEGIV | J5.3 (C2-L8) → R5.2 (C7-L14) → HD.5 (C4-L19) |
| GND | J3.2 (C2-L1) → J5.2 (C2-L10) → C1.2 (C8-L10) → C2.2 (C12-L9) → R2.2 (C11-L12) → J4.2 (C9-L3) → HD.3 (C2-L19) |
| RELAIS | HD.4 (C3-L19) → R2.1 (C11-L16) → J4.3 (C9-L1) |

## Plaque E — Bus I2C / SPI : écran, horloge, microSD

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | J15.2 (C0-L1) → J16.5 (C3-L4) → R26.1 (C9-L4) → R27.1 (C12-L4) → R28.1 (C0-L10) → HE.2 (C1-L19) |
| +5V | HE.1 (C0-L19) → J17.2 (C6-L1) |
| GND | J15.1 (C0-L0) → J17.1 (C6-L0) → J16.6 (C3-L5) → HE.3 (C2-L19) |
| MISO | J17.3 (C6-L2) → HE.7 (C6-L19) |
| MOSI | HE.6 (C5-L19) → J17.4 (C6-L3) |
| SCK | J17.5 (C6-L4) → HE.8 (C7-L19) |
| SCL | J15.3 (C0-L2) → J16.3 (C3-L2) → R27.2 (C12-L0) → HE.5 (C4-L19) |
| SDA | J15.4 (C0-L3) → J16.4 (C3-L3) → R26.2 (C9-L0) → HE.4 (C3-L19) |
| SD_CS | R28.2 (C0-L6) → J17.6 (C6-L5) → HE.9 (C8-L19) |

## Plaque F — Porte, bypass S2

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | R19.1 (C0-L11) → HF.1 (C0-L19) → R21.1 (C10-L11) |
| BYPASS | HF.4 (C3-L19) → C9.1 (C6-L10) → R22.2 (C13-L7) |
| BYPASS_IN | J14.1 (C9-L3) → R21.2 (C10-L7) → R22.1 (C13-L11) |
| GND | HF.2 (C1-L19) → C9.2 (C7-L10) → C8.2 (C7-L7) → J14.2 (C9-L1) → J13.2 (C2-L1) |
| PORTE | HF.3 (C2-L19) → R20.2 (C3-L7) → C8.1 (C6-L7) |
| PORTE_IN | R19.2 (C0-L7) → J13.1 (C2-L3) → R20.1 (C3-L11) |

## Plaque G — Sondes DS18B20, DHT11, façade (buzzer, voyant)

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | HG.2 (C1-L19) → J11.1 (C2-L12) → R17.1 (C7-L11) → C7.1 (C10-L9) → R18.1 (C10-L16) → J12.1 (C11-L0) |
| +5V | HG.1 (C0-L19) → J20.1 (C1-L2) |
| BUZ | HG.6 (C5-L19) → R23.1 (C13-L16) |
| BUZ_C | J20.2 (C3-L2) → Q4.3 (C13-L6) |
| DHT | HG.5 (C4-L19) → R18.2 (C10-L12) → J12.2 (C11-L1) |
| GND | J11.3 (C2-L8) → C7.2 (C11-L9) → Q4.1 (C11-L6) → J12.3 (C11-L2) → J20.4 (C7-L2) → R24.2 (C4-L16) → HG.3 (C2-L19) |
| ONEWIRE | J11.2 (C2-L10) → R17.2 (C7-L7) → HG.4 (C3-L19) |
| Q4_B | R24.1 (C0-L16) → R23.2 (C13-L12) → Q4.2 (C12-L6) |
| VOY | HG.7 (C6-L19) → R25.1 (C9-L19) |
| VOY_A | J20.3 (C5-L2) → R25.2 (C13-L19) |

## Plaque H — GSM SIM800L (alimentation 4,0 V, pont RXD)

| Réseau | Chaîne de câblage |
|---|---|
| +4V_GSM | J18.4 (C0-L3) → J19.2 (C3-L1) → C10.1 (C7-L2) |
| +5V | J18.1 (C0-L0) → HH.1 (C0-L19) |
| GND | J18.2 (C0-L1) → J18.3 (C0-L2) → J19.6 (C3-L5) → C10.2 (C9-L2) → R30.2 (C13-L0) → HH.2 (C1-L19) |
| GSM_RXD | J19.4 (C3-L3) → R29.2 (C10-L7) → R30.1 (C13-L4) |
| RX2 | J19.5 (C3-L4) → HH.4 (C3-L19) |
| TX2 | HH.3 (C2-L19) → R29.1 (C6-L7) |

## Câbles Dupont entre plaques

| Plaque | Broche H | Signal | Depuis la plaque A |
|---|---|---|---|
| B | HB.1 | +5V | HA1.19 |
| B | HB.2 | GND | HA1.14, HA2.1 |
| B | HB.3 | P_HP | HA1.7 |
| B | HB.4 | P_BP | HA1.8 |
| C | HC.1 | +3V3 | HA1.1 |
| C | HC.2 | GND | HA1.14, HA2.1 |
| C | HC.3 | I_CMP | HA1.5 |
| C | HC.4 | I_VEV | HA1.6 |
| C | HC.5 | U_SEC | HA1.3 |
| D | HD.1 | +5V | HA1.19 |
| D | HD.2 | +3V3 | HA1.1 |
| D | HD.3 | GND | HA1.14, HA2.1 |
| D | HD.4 | RELAIS | HA2.15 |
| D | HD.5 | DEGIV | HA1.12 |
| E | HE.1 | +5V | HA1.19 |
| E | HE.2 | +3V3 | HA1.1 |
| E | HE.3 | GND | HA1.14, HA2.1 |
| E | HE.4 | SDA | HA2.6 |
| E | HE.5 | SCL | HA2.3 |
| E | HE.6 | MOSI | HA2.2 |
| E | HE.7 | MISO | HA2.8 |
| E | HE.8 | SCK | HA2.9 |
| E | HE.9 | SD_CS | HA1.11 |
| F | HF.1 | +3V3 | HA1.1 |
| F | HF.2 | GND | HA1.14, HA2.1 |
| F | HF.3 | PORTE | HA1.4 |
| F | HF.4 | BYPASS | HA2.10 |
| G | HG.1 | +5V | HA1.19 |
| G | HG.2 | +3V3 | HA1.1 |
| G | HG.3 | GND | HA1.14, HA2.1 |
| G | HG.4 | ONEWIRE | HA1.15 |
| G | HG.5 | DHT | HA2.13 |
| G | HG.6 | BUZ | HA1.9 |
| G | HG.7 | VOY | HA1.10 |
| H | HH.1 | +5V | HA1.19 |
| H | HH.2 | GND | HA1.14, HA2.1 |
| H | HH.3 | TX2 | HA2.11 |
| H | HH.4 | RX2 | HA2.12 |
