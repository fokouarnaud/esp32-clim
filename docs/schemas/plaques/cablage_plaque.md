# Câblage CF-DDF sur la plaque d'essai en bakélite 10 x 20 cm

Plan figé le 04/12/2026 : le schéma KiCad et son générateur (`construire_plaques.py`) sont retirés
pour l'instant (récupérables dans l'historique git, commit 7ad1d78). **À reporter à la prochaine
révision** : ILS de porte lu en tension (10 k vers 3,3 V et ILS + 10 k vers GND côté ILS, 100 k
vers GND côté carte au lieu du tirage 10 k) et tirage 10 k de l'opto placé côté opto
(`docs/conception/interfaces.md`).

Plaque pastillée 78 x 39 trous (pas 2,54 mm). Trous comptés depuis le coin haut gauche,
vue côté composants (C = colonne 0–77, L = ligne 0–38). L'ESP32-DevKitC s'enfiche dans J1 (C33)
et J2 (C43), lignes 10 à 28.

## Zones et correspondance avec le banc velxio.dev

| Zone | Trous | Composants | Pièces velxio remplacées |
|---|---|---|---|
| Sondes DS18B20 (bus 1-Wire) | C18–C58, L0–L7 | J11, R17, C7 | 5 x pro-ds18b20, r_ow 4,7 k |
| Pressions HP / BP | C0–C16, L0–L25 | J6, J7, R7, R10, R8, R11, R9, R12, C3, C4 | pot_hp, pot_bp |
| DHT11 (air du condenseur) | C18–C29, L12–L25 | J12, R18 | dht_cond (DHT22) |
| Courants et tension secteur | C0–C27, L27–L38 | J8, J9, J10, R13, R14, R15, R16, C5, C6 | hors simulation |
| ESP32-DevKitC V4 (enfiché) | C30–C46, L9–L29 | J1, J2, C11, C12 | esp |
| Arrivée 5 V | C29–C45, L31–L38 | J3, C1, C2 | hors simulation |
| Écran, horloge, microSD (I2C / SPI) | C60–C77, L0–L12 | J15, R26, R27, J16, J17, R28 | oled (horloge et microSD hors simulation) |
| Porte, dégivrage, bypass S2 | C49–C77, L13–L22 | J13, R19, R20, C8, J5, R5, J14, R21, R22, C9 | sw_porte, sw_degiv |
| Relais, buzzer, voyant | C47–C66, L23–L38 | J4, R2, J20, Q4, R23, R24, R25 | led_relais, led_buzzer, led_alarme |
| GSM SIM800L (4,0 V) | C67–C77, L23–L38 | J18, J19, C10, R29, R30 | hors simulation |

## Fils de la plaque

| Réseau | Chaîne de câblage |
|---|---|
| +3V3 | J10.1 (C10-L27) → R13.1 (C13-L27) → R15.1 (C13-L30) → J12.1 (C18-L12) → R18.1 (C21-L12) → J11.1 (C19-L2) → R17.1 (C27-L0) → C7.1 (C34-L0) → J1.1 (C33-L10) → C11.1 (C36-L9) → R5.1 (C49-L20) → R21.1 (C56-L20) → J5.1 (C57-L15) → J15.2 (C60-L1) → J16.5 (C63-L4) → R27.1 (C69-L3) → R26.1 (C69-L0) → R28.1 (C69-L6) → R19.1 (C72-L13) |
| +4V_GSM | J18.4 (C67-L26) → J19.2 (C70-L24) → C10.1 (C74-L25) |
| +5V | J6.1 (C1-L2) → J7.1 (C10-L2) → C12.1 (C36-L12) → J1.19 (C33-L28) → C1.1 (C36-L32) → C2.1 (C40-L31) → J3.1 (C30-L33) → J4.1 (C48-L25) → J20.1 (C57-L25) → J18.1 (C67-L23) → J17.2 (C66-L1) |
| BUZ | J1.9 (C33-L18) → R23.1 (C59-L30) |
| BUZ_C | Q4.3 (C56-L31) → J20.2 (C59-L25) |
| BYPASS | J2.10 (C43-L19) → R22.2 (C67-L20) → C9.1 (C76-L19) |
| BYPASS_IN | R21.2 (C60-L20) → R22.1 (C63-L20) → J14.1 (C66-L15) |
| DEGIV | J1.12 (C33-L21) → R5.2 (C53-L20) → J5.3 (C61-L15) |
| DHT | J12.2 (C18-L13) → R18.2 (C25-L12) → J2.13 (C43-L22) |
| GND | R8.2 (C4-L10) → R11.2 (C11-L10) → C4.2 (C15-L10) → C3.2 (C15-L7) → J7.3 (C14-L2) → J6.3 (C5-L2) → J11.3 (C23-L2) → C7.2 (C35-L0) → C11.2 (C37-L9) → C12.2 (C37-L12) → J2.1 (C43-L10) → J2.7 (C43-L16) → J13.2 (C52-L15) → J5.2 (C59-L15) → J14.2 (C68-L15) → C8.2 (C73-L19) → C9.2 (C77-L19) → C10.2 (C76-L25) → J18.3 (C67-L25) → J18.2 (C67-L24) → J20.4 (C63-L25) → J19.6 (C70-L28) → R30.2 (C71-L33) → Q4.1 (C54-L31) → R2.2 (C51-L30) → R24.2 (C51-L33) → J4.2 (C50-L25) → C2.2 (C41-L31) → C1.2 (C37-L32) → J3.2 (C32-L33) → R16.2 (C24-L30) → R14.2 (C24-L27) → J1.14 (C33-L23) → J12.3 (C18-L14) → J10.3 (C10-L29) → C5.2 (C11-L34) → C6.2 (C15-L34) → J16.6 (C63-L5) → J15.1 (C60-L0) → J17.1 (C66-L0) |
| GSM_RXD | R30.1 (C67-L33) → J19.4 (C70-L26) → R29.2 (C77-L30) |
| I_CMP | J8.T (C2-L30) → J1.5 (C33-L14) |
| I_VEV | J9.T (C7-L30) → J1.6 (C33-L15) |
| MID1 | J8.S (C1-L29) → C5.1 (C10-L34) → R13.2 (C17-L27) → R14.1 (C20-L27) |
| MID2 | J9.S (C6-L29) → R15.2 (C17-L30) → R16.1 (C20-L30) → C6.1 (C14-L34) |
| MISO | J2.8 (C43-L17) → J17.3 (C66-L2) |
| MOSI | J2.2 (C43-L11) → J17.4 (C66-L3) |
| ONEWIRE | J11.2 (C21-L2) → R17.2 (C31-L0) → J1.15 (C33-L24) |
| PORTE | J1.4 (C33-L13) → C8.1 (C72-L19) → R20.2 (C76-L16) |
| PORTE_IN | J13.1 (C50-L15) → R20.1 (C72-L16) → R19.2 (C76-L13) |
| P_BP | R12.2 (C11-L13) → C4.1 (C14-L10) → J1.8 (C33-L17) |
| P_BP_DIV | R11.1 (C7-L10) → R12.1 (C7-L13) → R10.2 (C11-L7) |
| P_BP_IN | R10.1 (C7-L7) → J7.2 (C12-L2) |
| P_HP | R9.2 (C4-L13) → C3.1 (C14-L7) → J1.7 (C33-L16) |
| P_HP_DIV | R8.1 (C0-L10) → R9.1 (C0-L13) → R7.2 (C4-L7) |
| P_HP_IN | R7.1 (C0-L7) → J6.2 (C3-L2) |
| Q4_B | R24.1 (C47-L33) → Q4.2 (C55-L31) → R23.2 (C63-L30) |
| RELAIS | J2.15 (C43-L24) → R2.1 (C47-L30) → J4.3 (C52-L25) |
| RX2 | J2.12 (C43-L21) → J19.5 (C70-L27) |
| SCK | J2.9 (C43-L18) → J17.5 (C66-L4) |
| SCL | J2.3 (C43-L12) → J15.3 (C60-L2) → J16.3 (C63-L2) → R27.2 (C73-L3) |
| SDA | J2.6 (C43-L15) → J15.4 (C60-L3) → J16.4 (C63-L3) → R26.2 (C73-L0) |
| SD_CS | J1.11 (C33-L20) → J17.6 (C66-L5) → R28.2 (C73-L6) |
| TX2 | J2.11 (C43-L20) → R29.1 (C73-L30) |
| U_SEC | J10.2 (C10-L28) → J1.3 (C33-L12) |
| VOY | J1.10 (C33-L19) → R25.1 (C59-L33) |
| VOY_A | J20.3 (C61-L25) → R25.2 (C63-L33) |
