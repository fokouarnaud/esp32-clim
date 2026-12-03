# Vérification des schémas et de la carte CF-DDF (2026-12-02)

Vérification des schémas de puissance et de commande (`docs/schemas/schema_puissance.tex`,
`schema_commande.tex`) contre la photo 07 du coffret, puis audit de la carte électronique KiCad
(`docs/schemas/kicad/`). Rappel : **toute intervention 230 V se fait hors tension, par ou sous le
contrôle de l'encadreur ; le schéma relais → KM1 est validé et signé avant mise sous tension.**

## 1. Schéma de puissance

| # | Constat (photo 07 / bonne pratique) | Statut | Action |
|---|---|---|---|
| P1 | Q1 est un disjoncteur **3 pôles** (Merlin Gerin Multi 9) alors que le schéma le dessinait en 1P+N | corrigé | libellé « 3P, 2 pôles utilisés (L, N) » ; vérifier sur site que le neutre est bien coupé (sectionnement omnipolaire) |
| P2 | Aucun dispositif différentiel 30 mA visible dans le coffret | à vérifier | contrôler sa présence au tableau en amont (protection des personnes) ; sinon le signaler à l'exploitant |
| P3 | Le « sectionneur » du coffret est un **sectionneur porte-fusibles 2 pôles** (F1) : il protège et sectionne le circuit de commande | corrigé | libellé de F1 précisé sur les deux schémas |
| P4 | Q2 (GV2) alimente M1 et, derrière KM1, les ventilateurs M2 et M3 : le réglage thermique du GV2 est celui du compresseur | à relever | relever le câblage réel ; si M2/M3 sont derrière Q2, leur courant s'ajoute à celui de M1 |
| P5 | TA1/TA2 (pinces SCT-013) sur les conducteurs, sans coupure de fil | conforme | pince autour d'**un seul** conducteur (phase), jamais du câble complet |
| P6 | TV1 (ZMPT101B) protégé par F2 0,5 A ; HLK-10M05 par F3 1 A + RV1 (fusible en amont de la varistance) | conforme | F2, F3, RV1, HLK et le module opto restent **dans le coffret**, hors de la carte |
| P7 | PE : masses de M1–M3, E1, coffret et boîtiers reliés | conforme | la carte TBT n'a pas de PE (alimentation isolée) |

## 2. Schéma de commande

| # | Point vérifié | Statut |
|---|---|---|
| C1 | Chaîne KT froid → B1 thermostat → B2 pressostat HP (NF) → B3 pressostat BP (ouvert au repos, se ferme à la mise en pression) → **contact NF de K1** → bobine KM1 | conforme : thermostat et pressostats restent maîtres, K1 ne fait qu'ouvrir |
| C2 | Fail-safe : ESP32 éteint, en reset ou planté → entrée du module relais au niveau bas (R2 10 kΩ) → K1 au repos → contact NF fermé → froid autorisé | conforme |
| C3 | Bypass S2 en parallèle sur le contact NF de K1, 2ᵉ pôle TBT lu par l'ESP32 | conforme ; **GPIO5 affectée** (point ouvert de `interfaces.md` levé), tirage R21 10 kΩ |
| C4 | RC1 en parallèle sur la bobine KM1 : protège le contact de K1 à l'ouverture | conforme |
| C5 | Pouvoir de coupure : K1 (10 A 250 VAC) coupe une bobine de contacteur (≈ 0,3 A appel à 230 V) | conforme, large marge |
| C6 | KM2 (dégivrage) commandé par KT dégivrage + B4 fin de dégivrage ; moteur KT alimenté en permanence | conforme (câblage exact de KT à relever) |
| C7 | **Point à confirmer** : le relais possédé est-il un relais nu ou un **module** ? La carte suppose un module VCC/GND/IN **à déclenchement haut** (« high level trigger »). Un module à déclenchement bas inverserait la logique | à vérifier avant câblage ; sinon `LogiqueRelais::ACTIF_BAS` dans le firmware |

Aucun défaut de sûreté n'a été trouvé dans le principe de coupure.

## 3. Carte électronique (KiCad 9)

**Choix d'architecture (2026-12-02, demande de l'équipe)** : la plaque pastillée ne porte que la
**très basse tension** — ESP32 enfiché, adaptations (ponts, filtres, tirages), modules sur supports,
borniers à vis pour toutes les arrivées. Disjoncteur, sectionneur porte-fusibles, contacteurs,
HLK-10M05, fusibles, module relais et module opto restent dans le coffret. But : plus aucun fil
volant comme sur la plaque d'essai.

| Contrôle | Résultat | Preuve |
|---|---|---|
| ERC (Gate 1) | 0 erreur, 0 avertissement | `erc.rpt` |
| DRC + parité schéma (Gate 2) | 0 violation, 0 pastille non connectée, 0 écart schéma/carte | `drc.rpt` |
| Routage Freerouting | 0 non routé ; côté soudure (B.Cu) = fil étamé, côté composants (F.Cu) = fil isolé | `_build/freerouting.log` |

Grille d'audit (kicad-happy) :

| Point | Vérification | Statut |
|---|---|---|
| Ponts diviseurs pressions | 10 k / 12 k : 4,5 V → 2,45 V (limite de précision ADC 11 dB) ; capteur en défaut 5 V → 2,73 V < 3,3 V ; 0,2 mA | conforme |
| Points milieux SCT-013 | 15 k / 10 k : 1,32 V ; compresseur à 15 A (démarrage) → 0,62–2,02 V, dans la plage | conforme |
| RXD du SIM800L | pont 1 k / 2 k : 3,3 V → 2,2 V (< 2,8 V max) ; TXD 2,8 V lu par l'ESP32 (VIH 2,5 V) | conforme |
| Broches de démarrage | GPIO2 tirée bas (R2), GPIO5 tirée haut (R21), GPIO0/12/15 non utilisées | conforme |
| Polarités | C1, C5, C6, C10 : broche 1 = + ; buzzer en façade : + sur J20.1 | conforme |
| Broches inutilisées | 18 marqueurs « non connecté » (flash, UART0, 32K/SQW, NET/RST, bague des jacks) | conforme |
| Découplage | 100 nF sur +5V (C2, C12), +3V3 (C11), bus 1-Wire (C7) ; 470 µF arrivée 5 V ; 1000 µF au SIM800L | conforme |
| Tirages I2C | 4,7 kΩ (R26, R27) : retirer si les modules OLED/RTC ont déjà les leurs en parallèle (< 2 kΩ total) | à vérifier sur les modules achetés |
| Module microSD | alimenté en 5 V (régulateur + adaptation 3,3 V sur le module) | à vérifier sur le module acheté |
| Hors grille 2,54 mm | jacks J8/J9 (CUI SJ1-3533NG), C10 (pas 5,00 mm) : pattes à cambrer ou trous à percer | signalé dans la liste de câblage (`*`) |

## 3 bis. Prototype sur plaques perforées KAMEU (2026-12-03)

Avant le circuit imprimé, le montage se fait sur plaques perforées du commerce local
(KAMEU SHOPs, Yaoundé : 4 x 6 cm à 400 FCFA). Une seule 4 x 6 ne porte que l'ESP32 : le montage
est réparti en **8 plaques 4 x 6** reliées par câbles Dupont (A ESP32, B pressions,
C courants/tension, D arrivée 5 V/relais/opto, E bus I2C/SPI, F porte/bypass, G sondes/DHT11/façade,
H GSM), soit 3 200 FCFA de plaques. Dessins et liste des fils : `docs/schemas/plaques/` (générés depuis la
netlist du schéma par `construire_plaques.py`). Le schéma de commande montre désormais le
**module relais K1** dans le coffret, IN sur GPIO2, R2 10 kΩ sur la plaque D.

## 4. Montage dans le coffret (photo 07)

- **Emplacement** : partie droite de la platine, sur le rail DIN libre en haut à droite (à côté de F1)
  ou en dessous ; côté opposé aux contacteurs pour éloigner la carte des bobines qui commutent.
- **Fixation** : 4 entretoises nylon M3 de 10 mm minimum (trous H1–H4) sur la platine, ou support de
  carte pour rail DIN ; jamais la plaque posée sur le métal.
- **Câblage** : TBT dans une goulotte séparée du 230 V ; câbles des sondes et des transmetteurs
  entrant par des presse-étoupes ; câbles SCT et pressions torsadés ou blindés.
- **Façade** : buzzer et voyant sur la porte du coffret (bornier J20), écran OLED en façade si possible.
- **Antenne GSM** : hors des parties métalliques (coffret plastique ou antenne déportée).
- **Alimentation 5 V** : HLK-10M05 avec F3 et RV1 dans le coffret (ou alimentation pour rail DIN
  5 V équivalente), sortie vers le bornier J3 de la carte.

## 5. Fichiers

| Fichier | Rôle |
|---|---|
| `cf-ddf.kicad_sch` / `cf-ddf.kicad_pcb` | schéma et carte (KiCad 9) |
| `construire_carte.py` | placement automatique sur la grille 2,54 mm depuis la netlist |
| `construire_tout.sh` | chaîne complète : ERC, netlist, placement, routage, DRC |
| `liste_cablage.py` | liste de câblage point à point (trous colonne-ligne) |
| `compat_kicad9.py`, `nettoyer_orphelins.py` | outils (format KiCad 9, fils orphelins) |
| `production/` | schéma PDF, plan d'implantation, côté soudure en miroir, rendu 3D, liste de câblage, nomenclature de la carte |
