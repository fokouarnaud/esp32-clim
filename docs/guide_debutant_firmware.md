# Guide du débutant — du capteur à l'alerte, en simulation puis sur l'armoire

| Rubrique | Valeur |
|---|---|
| Référence | SOP‑FW‑03, version 1.0 du 11/12/2026 |
| Pour qui | Un débutant à qui l'on confie le projet : élève, binôme, technicien, nouvel étudiant |
| Ce qu'il apprend | Ce que mesure chaque équipement et pourquoi il a été choisi ; comment le programme passe d'une mesure à une alerte ; ce qui se passe, défaut par défaut, de la référence saine à la fin de la simulation ; ce qui change sur l'armoire réelle |
| À lire ensuite | `docs/SOP_firmware_velxio.md` (commandes pas à pas), `docs/reproduire_demos.md`, `docs/conception/interfaces.md` (câblage) |

> Vocabulaire : on écrit toutes les températures et tous les écarts de température en **°C**.
> « Bar » veut dire bar relatif, comme sur un manomètre.
> **Sécurité** : sur l'armoire, tout travail sur le 230 V se fait hors tension, par l'encadreur ou sous son
> contrôle ; le câblage relais → contacteur est validé et signé par lui avant la mise sous tension.

---

## 1. L'idée en une page

L'armoire frigorifique fait du froid avec un cycle fermé : le compresseur aspire la vapeur froide, la
comprime (elle devient chaude), le condenseur la refroidit jusqu'à ce qu'elle redevienne liquide, le
capillaire fait chuter la pression, et le liquide bout dans l'évaporateur en prenant la chaleur de
l'enceinte. Quand une pièce se dégrade (fuite, condenseur sale, ventilateur arrêté…), les pressions,
les températures et les courants **s'écartent de leurs valeurs normales**, chacun dans un sens typique.

Le boîtier CF‑DDF fait ce que fait un technicien avec son manifold, mais **en continu** :

1. il **mesure** (sondes, transmetteurs de pression, pinces de courant, tension, porte, dégivrage) ;
2. il **calcule** ce que le technicien calculerait (températures de saturation, surchauffe,
   sous‑refroidissement…) ;
3. il **compare** à ce qu'il a appris quand l'armoire était saine ;
4. il **reconnaît** le défaut dont la « signature » (sens des écarts) ressemble le plus à ce qu'il voit ;
5. il **prévient** (SMS, appel, buzzer, voyant, écran, page web) et donne l'action de dépannage ;
6. il **protège** : il ne coupe le compresseur que dans trois cas graves (haute pression, surintensité,
   sous‑tension sévère).

**Le même programme** tourne en simulation et sur l'armoire. Une seule chose change : d'où viennent les
mesures.

| | Simulation (velxio.dev ou PC) | Armoire réelle |
|---|---|---|
| Source des mesures | un **modèle** de l'armoire R404A rejoue un scénario (NORMAL ou F1 à F10) | les **capteurs** posés sur l'armoire |
| Temps | accéléré : 10 s simulées toutes les 200 ms | réel : acquisition chaque seconde, diagnostic toutes les 10 s |
| Référence saine | calculée au démarrage sur 24 h simulées du modèle sain (quelques secondes) | apprise sur l'armoire pendant 24 à 48 h, lancée par l'administrateur |
| Défauts | les 11 scénarios, injectés à t = 3600 s | ceux qui arrivent ; on n'en **provoque** que cinq (F3, F5, F8, F9, F10), avec l'encadreur |
| Alertes | lignes du moniteur série, OLED, buzzer, voyant ; SMS simulé sur PC | vrais SMS et appels par le SIM800L |
| Ce qui est identique | **le cœur `ddf_core`** : grandeurs, diagnostic, sûreté, alertes, journal (vérifié : 39 fichiers compilés, 0 différence) ||

---

## 2. Les équipements : rôle, choix et solutions écartées

### 2.1 Où sont les points de mesure

```
                 T_REF (refoulement)          T_ACO + HR_LOC (air qui entre dans le condenseur, DHT11)
                        │                          │
   ┌── COMPRESSEUR ──►──┴──── CONDENSEUR ──────────┴──► filtre ──► T_LIQ (ligne liquide) ── P_HP
   │   I_CMP (pince)                                                       │
   │                                                                  CAPILLAIRE
   │                                                                       │
   └──◄── P_BP ── T_ASP (aspiration) ◄── ÉVAPORATEUR ◄── T_EVI (entrée évaporateur)
                                         I_VEV (pince du ventilateur)
   Enceinte : T_AMB · porte : PORTE (ILS) · dégivrage : DEGIV (opto PC817) · secteur : U_SEC (ZMPT101B)
```

### 2.2 Chaque équipement

| Équipement | Mesure (code PRD‑4) | Sert à calculer | Aide à reconnaître | Pourquoi ce choix | Solutions écartées, et pourquoi | En simulation |
|---|---|---|---|---|---|---|
| **ESP32‑DevKitC V4** (clone 38 broches) | — | tout | — | déjà possédé ; WiFi intégré pour la page web ; assez de broches | carte avec écran ou ordinateur : plus cher ; application mobile native : hors périmètre, la page web suffit | même carte émulée par velxio.dev |
| **5 sondes DS18B20 étanches** sur un seul fil (GPIO13) | T_REF, T_LIQ, T_EVI, T_ASP, T_AMB | surchauffe (T_ASP), sous‑refroidissement (T_LIQ), écart refoulement (T_REF) | F1, F2, F6, F7, F8 et la température de l'enceinte | disponibles localement, numériques (pas d'erreur de câble analogique), étanches, un seul fil pour les cinq, ±0,5 °C entre −10 et +85 °C | **PT100 + MAX31865** (prévues au départ) : non trouvées au Cameroun, et 5 lignes de sélection qui obligeaient à ajouter un **PCF8574** (retiré le 29/11/2026) ; **sondes d'origine de l'armoire** : type inconnu, à identifier à l'ohmmètre avant toute réutilisation | `pro-ds18b20`, vrai bus 1‑Wire |
| **DHT11** (GPIO4) | T_ACO, HR_LOC | approche condenseur (Tsat cond − T_ACO) | F3 (mauvaise condensation) | déjà possédé | **dans l'enceinte : interdit**, il ne descend pas sous 0 °C (plage 0 à 50 °C) ; il ne mesure donc que l'air du local | DHT11 du catalogue |
| **2 transmetteurs de pression 0,5–4,5 V** sur les vannes Schrader existantes | P_HP, P_BP | Tsat condensation (point de bulle), Tsat évaporation (point de rosée) par la table du fluide | presque tous les défauts ; P_HP déclenche la coupure de sûreté | pose sans brasure ; signal simple ; le pont 10 k / 12 k ramène 4,5 V à 2,45 V, dans la zone précise de l'ADC | **BP 0–150 psi** : saturerait à chaque arrêt (au repos, HP et BP s'égalisent, ≈ 13 bar à 30 °C en R404A) → on prend **0–300 psi** ; **manomètre seul** : pas de surveillance continue | HP : potentiomètre (aucun capteur > 10 bar dans velxio.dev) ; BP : DFRobot SEN0257 derrière le même pont |
| **2 pinces SCT‑013** (compresseur 30 A, ventilateur 5 A) | I_CMP, I_VEV | courant normalisé du compresseur | F1, F2, F3, F6, F7 ; **I_VEV tranche F4 / F5** ; surintensité = coupure | non invasives : on referme la pince sur un fil, sans ouvrir le circuit 230 V | capteur à insérer dans le circuit : il faudrait couper le fil de puissance | DFRobot SEN0098, adaptés par `adc_banc_velxio` |
| **ZMPT101B** | U_SEC | — | F9 ; sous‑tension sévère = coupure | isolé du secteur, courant dans les boutiques | mesure directe du 230 V : dangereuse pour la carte | Grove AC Voltage Sensor |
| **ILS de porte** + aimant (GPIO39, lu en tension) | PORTE | — | porte ouverte : seul F8 reste possible | contact sec simple ; le réseau 10 k / 10 k / 100 k donne trois niveaux : fermée, ouverte, **câble absent** (→ F10) | simple contact tout‑ou‑rien : un câble coupé passerait pour une porte fermée | interrupteur à glissière + mêmes résistances |
| **Optocoupleur PC817** sur la résistance de dégivrage (GPIO14) | DEGIV | — | dégivrage en cours : diagnostic suspendu | sépare le 230 V de la carte | lire la minuterie directement : 230 V sur la carte, interdit | PC817 + interrupteur |
| **Module relais 5 V à contact NF** (GPIO2) | — | — | **coupe** le compresseur | **sécurité positive** : ESP32 éteint, planté ou en redémarrage = relais au repos = compresseur autorisé ; le relais commande la **bobine du contacteur**, jamais le compresseur | relais en direct sur le compresseur : courant de démarrage trop fort ; contact NO : un ESP32 en panne couperait le froid | Grove Relay |
| **SIM800L** (UART2) | — | — | prévient sans internet | SMS et appel sur le réseau GSM, même un téléphone basique les reçoit | WiFi ou cloud : il n'y a pas toujours internet, et la data coûte cher | composant velxio (SMS de test seulement) ; banc SMS sur PC |
| **OLED SSD1306**, **buzzer**, **voyant** | — | — | alerte sur place | voir le défaut sans téléphone | — | mêmes composants |
| **DS3231** (horloge) + **microSD** | — | — | journal CSV toutes les 10 s | horodatage même après une coupure ; historique pour la phase 2 | mémoire interne : trop petite pour des semaines de mesures | mêmes composants |
| **HLK‑10M05** (230 V → 5 V) + buck 4 V pour le SIM800L | — | — | — | modules fermés, isolés | alimentation bricolée : risque électrique | — |
| **Plaque perforée bakélite 10 × 20 cm** | — | — | — | simple à souder et à réparer ; zones disposées comme le banc velxio.dev | circuit imprimé (KiCad) : retiré le 04/12/2026, à refaire après validation du câblage par l'encadreur | — |

Règle du projet : **uniquement des composants réels et achetables**, disponibilité au Cameroun vérifiée
(sinon « à vérifier en boutique ») ; aucun composant imaginaire en simulation.

---

## 3. Le déroulé d'un cycle, du capteur à l'alerte

Le programme de l'armoire est `firmware/src/main_real.cpp` (le même fichier sert au banc velxio.dev).
Toute la logique est dans `firmware/lib/ddf_core/src/ddf/`. À chaque cycle (10 s réelles, 200 ms en
simulation), `ControleurDdf` (`ddf/controleur.cpp`) enchaîne :

| Étape | Ce qui se passe | Fichier | Simulation | Armoire |
|---|---|---|---|---|
| 1. Lire | une valeur par voie, avec sa **qualité** : `ok`, `invalide` (affichée `-999`, **jamais 0**) ou hors plage | `acquisition/capteurs.cpp`, `ds18b20.cpp`, `tor.cpp` ; `scenario.cpp` en simulation | le modèle donne la valeur | les capteurs la donnent |
| 2. Calculer | Tsat évap (rosée à P_BP), Tsat cond (bulle à P_HP), SH = T_ASP − Tsat évap, SC = Tsat cond − T_LIQ, approche = Tsat cond − T_ACO, écart refoulement = T_REF − Tsat cond, courant normalisé | `modele/thermo.cpp`, `tables_fluides.h` | identique | identique |
| 3. Protéger | HP > 26,0 bar (R404A), surintensité ou sous‑tension sévère **confirmées** → relais ouvert ; anti‑court‑cycle 5 min ; 3 coupures en 1 h → verrouillage | `surete/surete.cpp` | identique | identique |
| 4. Mettre en pause le diagnostic | 5 min après le démarrage du compresseur ; pendant le dégivrage et 10 min d'égouttage ; porte ouverte → seul F8 possible | `diagnostic/diagnostic.cpp` | les 300 premières secondes | à chaque démarrage, dégivrage, ouverture |
| 5. Vérifier les capteurs | une voie invalide désactive les règles qui l'utilisent et lève **F10 d'abord** | `diagnostic/diagnostic.cpp` | scénario F10 | sonde ou câble débranché |
| 6. Coder les symptômes | pour chaque grandeur : ↑, = ou ↓ si l'écart à la référence dépasse max(3 × écart‑type, plancher) | `diagnostic/matrice.cpp` | identique | identique |
| 7. Reconnaître | chaque défaut reçoit un score : combien de symptômes vus concordent avec sa ligne de matrice ; le meilleur, s'il dépasse le seuil, devient **suspect** | `diagnostic/matrice.cpp` | identique | identique |
| 8. Confirmer | suspect pendant **30 cycles** (≈ 5 min) → **CONFIRME** ; disparu pendant 30 cycles → acquitté seul | `diagnostic/diagnostic.cpp` | ≈ 300 s simulées | ≈ 5 min réelles |
| 9. Prévenir | SMS au contact 1, appel s'il n'acquitte pas, puis contacts 2 et 3 ; buzzer, voyant, OLED, page web avec la fiche « Que faire ? » | `alertes/alertes.cpp`, `gsm.cpp`, `modem.cpp`, `signalisation.cpp`, `web/` | ligne série `CONFIRME Fx`, OLED, buzzer | vrai SMS ≤ 2 min après la confirmation |
| 10. Garder la trace | ligne CSV toutes les 10 s (mesures, état, défaut, étiquette) | `journal/journal.cpp` | carte microSD émulée | carte microSD |

**Deux chaînes séparées** : la sûreté (étape 3) ne lit que la pression HP, le courant et la tension. Un
défaut F1 à F8 ou F10 **ne coupe jamais** le compresseur : il donne une alerte. Seul F9 peut couper,
parce qu'une sous‑tension sévère est aussi une condition de sûreté.

---

## 3 bis. Comment le code est organisé (HAL, couches, fichiers)

### Le mot « firmware »
Le **firmware** est le programme qu'on « flashe » (écrit) dans la mémoire de l'ESP32. Il démarre seul à la
mise sous tension et tourne en boucle sans écran ni clavier. Il est écrit en **C++** et compilé avec
**PlatformIO** (`pio run`). Une **cible** (ou « env ») est une variante de compilation déclarée dans
`firmware/platformio.ini`.

### HAL : la couche d'abstraction du matériel
**HAL** veut dire *Hardware Abstraction Layer*, en français **couche d'abstraction du matériel**.

Image : une **prise électrique murale**. La lampe ne sait pas si le courant vient d'ENEO, d'un groupe
électrogène ou d'un onduleur. Elle a juste besoin d'une prise au bon format. La HAL est cette « prise »
pour le programme : elle décrit **ce qu'on demande** au matériel (« lis-moi la tension sur la broche 32 »,
« envoie ces octets sur le bus I2C »), sans dire **comment** c'est fait.

Dans le code, la HAL est un ensemble de **classes abstraites** (des « contrats »), surtout dans
`lib/ddf_core/src/ddf/hal/bus.h` (`Stockage` est dans `modele/persistance.h`) :

| Contrat (interface) | Ce qu'il promet | Matériel réel derrière |
|---|---|---|
| `BusOneWire` | réinitialiser le bus, lire et écrire des octets | les 5 DS18B20 sur GPIO13 |
| `BusI2c` | écrire, lire à une adresse | écran OLED, horloge DS3231 |
| `BusSpi` | transférer des octets | carte microSD |
| `LiaisonSerie` | écrire un texte, lire un octet sans bloquer | SIM800L, moniteur série |
| `EntreeAnalogique` | lire une broche en volts | transmetteurs, pinces, ZMPT101B, ILS |
| `BrochesNumeriques`, `LecteurDht`, `Stockage` | broches tout‑ou‑rien, DHT11, mémoire NVS | relais, buzzer, voyant, opto, DHT11, réglages |

Chaque contrat a ensuite **plusieurs implémentations** (les « adaptateurs ») :

- **sur l'ESP32** : `firmware/src/hal_real/adaptateurs.h` (`OneWireArduino`, `I2cArduino`, `AdcArduino`,
  `StockageNvs`…), qui appellent les bibliothèques Arduino ;
- **dans les tests sur PC** : de **faux** matériels écrits dans les tests (`firmware/test/…`) qui renvoient
  des valeurs choisies, par exemple « la sonde T_ASP répond −22 °C » ou « la sonde ne répond plus » ;
- **pour le banc velxio.dev** : `hal/adc_banc_velxio` corrige l'échelle des capteurs du simulateur, qui
  ne sont pas exactement les mêmes modèles que ceux de l'armoire.

**Pourquoi c'est utile** :

1. **Tester sans carte** : les 386 tests tournent sur le PC en moins de 2 minutes, avec du faux matériel.
2. **Même logique partout** : le diagnostic et la sûreté ne changent pas d'un bit entre simulation et
   armoire (contrôle « 39 fichiers comparés, 0 différent »).
3. **Changer un composant sans tout casser** : remplacer un capteur ne touche que son adaptateur.

### Les couches, du bas vers le haut

```
 ┌───────────────────────────────────────────────────────────────┐
 │ src/main_real.cpp · main_sim.cpp · main_sim_capteurs.cpp      │  points d'entrée : câblent tout
 ├───────────────────────────────────────────────────────────────┤
 │ controleur  (le chef d'orchestre d'un cycle)                  │
 ├──────────┬──────────┬──────────┬──────────┬─────────┬─────────┤
 │diagnostic│ surete   │ alertes  │ journal  │  web    │         │  ce que fait le système
 ├──────────┴──────────┴──────────┴──────────┴─────────┤         │
 │ acquisition (capteurs → valeurs + qualité)          │ modele  │  données et physique
 ├─────────────────────────────────────────────────────┤ (thermo,│
 │ hal  (contrats : OneWire, I2C, SPI, série, ADC…)     │ fluides)│
 ├─────────────────────────────────────────────────────┴─────────┤
 │ src/hal_real/adaptateurs.h  ↔  ESP32 + bibliothèques Arduino   │  seule partie qui « touche » la carte
 └───────────────────────────────────────────────────────────────┘
```

Règle d'or : **tout ce qui est dans `lib/ddf_core/src/ddf/` est du C++ pur, sans Arduino**. Seuls
`src/main_*.cpp` et `src/hal_real/` connaissent la carte.

| Dossier (`lib/ddf_core/src/ddf/…`) | Rôle, en une phrase | Fichiers principaux |
|---|---|---|
| `hal/` | les contrats du matériel (voir plus haut) | `bus.h`, `adc_banc_velxio` |
| `modele/` | le **vocabulaire** commun (codes de voies T_ASP, P_BP…, codes F1–F10, catalogue des défauts avec causes et actions), les **tables du fluide** et le calcul de Tsat, SH, SC… ; les **paramètres** réglables et leur sauvegarde | `modele.cpp`, `thermo.cpp`, `tables_fluides.h`, `parametres.cpp`, `persistance.cpp` |
| `acquisition/` | transforme le matériel en **mesures** avec leur qualité (`ok` / `invalide`) ; contient aussi le **générateur de scénarios** (le modèle de l'armoire pour la simulation) | `capteurs.cpp`, `ds18b20.cpp`, `tor.cpp`, `source_capteurs.cpp`, `scenario.cpp`, `source_hybride.cpp` |
| `diagnostic/` | référence saine, **matrice** symptômes → défauts, persistance, inhibitions, fiche de dépannage | `reference.cpp`, `matrice.cpp`, `diagnostic.cpp`, `depannage.cpp` |
| `surete/` | décide seul d'ouvrir le relais (HP, I, U), anti‑court‑cycle, verrouillage, bypass ; commandes console (`REARMER`) | `surete.cpp`, `supervision.cpp`, `journal_surete.cpp` |
| `alertes/` | SMS, appels, escalade des contacts, anti‑spam ; buzzer, voyant, OLED ; SMS « ETAT » ; signe de vie | `alertes.cpp`, `gsm.cpp`, `modem.cpp`, `signalisation.cpp`, `sms_etat.cpp` |
| `journal/` | CSV toutes les 10 s, historique des alarmes, export, surveillance de la carte SD | `journal.cpp`, `historique.cpp`, `export_csv.cpp` |
| `web/` | page du smartphone, routes `/api/…`, login admin, portail captif, WiFi | `page_tableau.cpp`, `routes.cpp`, `auth.cpp`, `portail.cpp` |
| `controleur.h/.cpp` | enchaîne les 10 étapes du § 3 à chaque cycle | `ControleurDdf` |

### D'où viennent les mesures : la « source »
Le contrôleur ne lit pas les capteurs lui‑même : il demande un échantillon à une **source** (`SourceMesures`
dans `controleur.h`, une seule fonction : `lire(t)`). Trois sources existent, et c'est ce qui distingue les
cibles :

| Cible PlatformIO | Programme | Source des mesures | Usage |
|---|---|---|---|
| `native` | les tests (`firmware/test/test_*`) | faux matériel | `pio test -e native` sur PC |
| `sim` | `main_sim.cpp` | `GenerateurScenario` (modèle) | rejouer un scénario sur une carte, sans capteurs |
| `sim_capteurs` | `main_sim_capteurs.cpp` | capteurs du banc | banc de capteurs |
| `velxio` | `main_real.cpp` + `CF_DDF_VELXIO` | modèle (`-DSCENARIO=n`) ou capteurs du banc | velxio.dev |
| `real` | `main_real.cpp` | `SourceCapteurs` (vrais capteurs via `hal_real`) | l'armoire |

### Lire le code dans le bon ordre (débutant)
1. `modele/modele.h` : les noms (voies, défauts) et le catalogue.
2. `modele/thermo.cpp` : comment on calcule Tsat, SH et SC (c'est la physique du manifold).
3. `diagnostic/matrice.cpp` : la matrice, ligne par ligne, avec le tableau du § 6 sous les yeux.
4. `controleur.cpp` : le cycle complet.
5. `surete/surete.cpp` : les trois cas de coupure.
6. `src/main_real.cpp` : comment tout est branché, puis `src/hal_real/adaptateurs.h`.
7. Un test, par exemple `test/test_matrice/` : chaque test décrit un comportement attendu en une phrase.

### Autres mots du code
| Mot | Signification |
|---|---|
| **NVS** | petite mémoire de l'ESP32 qui garde les réglages après une coupure (seuils, contacts, étalonnage) |
| **1‑Wire, I2C, SPI, UART** | façons de parler à un composant : un fil partagé (DS18B20), deux fils avec adresses (OLED, horloge), quatre fils rapides (microSD), émission/réception série (SIM800L) |
| **ADC** | convertisseur qui transforme une tension (0 à 3,3 V) en nombre ; on n'utilise que l'**ADC1**, l'ADC2 ne marche pas avec le WiFi |
| **GPIO** | broche numérotée de l'ESP32 |
| **TOR** | tout‑ou‑rien : porte ouverte / fermée, dégivrage oui / non |
| **Watchdog** | minuterie qui redémarre l'ESP32 s'il se bloque plus de 8 s |
| **Sécurité positive (fail‑safe)** | en cas de panne de l'ESP32, l'état de repos est l'état sûr : relais au repos = compresseur autorisé |
| **Inhibition** | pause volontaire du diagnostic (démarrage, dégivrage, porte) pour éviter les fausses alarmes |
| **Persistance** | un défaut doit rester 30 cycles avant d'être confirmé |
| **Scénario** | série de mesures fabriquée par le modèle : NORMAL ou un défaut F1–F10 |
| **`-999`** | valeur affichée pour une voie invalide ; jamais 0, pour ne pas faire croire à une vraie mesure |

---

## 4. La référence saine : ce que « normal » veut dire

Un symptôme n'a de sens que par rapport à **cette** armoire quand elle va bien. Le programme garde, pour
chaque grandeur, une moyenne et un écart‑type (`diagnostic/reference.cpp`).

| | Simulation | Armoire réelle |
|---|---|---|
| Avant l'apprentissage | — | **mode par défaut** : seuils de la littérature (armoire négative R404A), affiché « mode par défaut » à l'écran |
| Comment | au démarrage, le programme calcule 24 h simulées du **modèle sain** (une valeur toutes les 10 s, hors 5 premières minutes) | l'administrateur lance l'apprentissage depuis la page web (`POST /api/apprentissage`, connecté) quand l'armoire est **saine** |
| Durée | quelques secondes de calcul | 24 à 48 h de fonctionnement |
| Refus | — | si un défaut est actif pendant l'apprentissage, si moins de 80 % des valeurs sont valides, ou si la durée est trop courte |
| Valeurs saines | Tsat évap −30 °C, Tsat cond 42 °C, SH 8 °C, SC 4 °C, écart refoulement 45 °C, courant 3 A (nominal), ventilateur 0,3 A, enceinte −18 °C, secteur 220 V, air du local 30 °C | celles de l'armoire, mesurées |

Sur l'armoire, refaire l'apprentissage après toute intervention qui change le fonctionnement normal
(recharge, remplacement de compresseur, déplacement de l'armoire).

---

## 5. Chronologie d'une simulation, du démarrage à la fin

```
t = 0 s       démarrage : « DS18B20 trouvees : 5 », WiFi Velxio-GUEST, référence saine calculée
0 → 300 s     diagnostic en pause (démarrage du compresseur)            etat=AUCUN
300 → 3600 s  armoire saine : aucun symptôme                             etat=AUCUN
3600 s        le défaut du scénario apparaît (progressivement, sur 300 s)
≈ 3650 s      les premiers symptômes dépassent leur seuil                etat=SUSPECT
3600 → 3900 s le défaut s'installe complètement
3890–3970 s   30 cycles de suite au même défaut                          CONFIRME Fx  → alertes
              (F9 : relais=COUPE dès 3900 s, par la sûreté)
5400 s        fin de l'observation (NORMAL : toujours etat=AUCUN)
```

Ligne série à lire : `t=…s etat=… defaut=… T_AMB=… HP=… BP=… SH=… I=… U=… porte=… degiv=… relais=…`.

---

## 6. Chaque défaut, de la simulation à l'armoire

Pour chaque scénario : ce qui se passe physiquement, ce que le modèle change (écart au point sain, défaut
installé), ce qu'on lit, ce que fait le système, ce que fait le technicien (catalogue du firmware), et
l'équivalent sur l'armoire réelle. « Provoquer » un défaut sur l'armoire se fait **seulement avec
l'encadreur** ; F1, F2, F6 et F7 ne se provoquent **jamais** sur l'armoire (simulation uniquement).

### NORMAL (scénario 0)
- **Modèle** : point sain, aucun écart.
- **On lit** : `etat=AUCUN` jusqu'à 5400 s ; HP ≈ 18,1 bar, BP ≈ 1,0 bar, enceinte −18 °C.
- **Système** : rien. C'est le test le plus important : **aucune fausse alarme**.
- **Armoire** : 7 jours de fonctionnement sain journalisés, au plus 1 fausse alarme.

### F1 — manque de fluide / fuite (scénario 1)
- **Physique** : il manque du fluide ; l'évaporateur est mal alimenté, la vapeur sort très surchauffée.
- **Modèle** : Tsat évap −6 °C, Tsat cond −6 °C, SH +8 °C, SC −3 °C, écart refoulement +15 °C, courant −20 %, enceinte +6 °C.
- **Capteurs qui le voient** : P_BP et P_HP (baissent), T_ASP (SH monte), T_LIQ (SC baisse), pince I_CMP.
- **On lit** : `CONFIRME F1` à 3970 s (370 s après l'apparition). Relais `OK`.
- **Technicien** : rechercher la fuite (détecteur, eau savonneuse), réparer, tirer au vide, recharger en R404A à la masse.
- **Armoire** : **jamais provoqué** (perte de fluide, réglementation) ; simulation seulement.

### F2 — surcharge de fluide (scénario 2)
- **Physique** : trop de fluide après un appoint ; le condenseur se remplit de liquide.
- **Modèle** : Tsat évap +4 °C, Tsat cond +6 °C, SH −4 °C, SC +4 °C, écart refoulement −10 °C, courant +25 %.
- **Capteurs** : P_HP et P_BP (montent), T_LIQ (SC monte), T_ASP (SH baisse), I_CMP.
- **On lit** : `CONFIRME F2` à 3970 s. Relais `OK` (une HP au‑delà de 26,0 bar couperait par la sûreté).
- **Technicien** : récupérer l'excédent et ajuster la charge à la masse du constructeur.
- **Armoire** : jamais provoqué ; simulation seulement.

### F3 — mauvaise condensation (scénario 3)
- **Physique** : condenseur encrassé ou ventilateur du condenseur arrêté ; la chaleur ne sort plus.
- **Modèle** : Tsat cond +10 °C (HP ≈ 23 bar), Tsat évap +4 °C, écart refoulement +15 °C, courant +30 %, enceinte +5 °C ; l'air du local ne change pas, donc l'**approche condenseur** monte.
- **Capteurs** : P_HP, DHT11 (T_ACO, pour l'approche), T_REF, I_CMP.
- **On lit** : `CONFIRME F3` à 3940 s.
- **Technicien** : nettoyer le condenseur, vérifier son ventilateur, dégager la circulation d'air.
- **Armoire** : **provoqué avec l'encadreur** (≥ 3 essais), par exemple en gênant le passage d'air du condenseur ; surveiller la HP (la sûreté coupe à 26,0 bar).

### F4 — évaporateur givré (scénario 4)
- **Physique** : la glace isole l'évaporateur ; il prend moins de chaleur.
- **Modèle** : Tsat évap −6 °C, Tsat cond −4 °C, SH −4 °C, écart refoulement −10 °C, courant −20 %, enceinte +6 °C ; **ventilateur normal**.
- **Capteurs** : P_BP, T_ASP, T_AMB, I_CMP ; **I_VEV reste normal**.
- **On lit** : `CONFIRME F4` à 3970 s.
- **Technicien** : dégivrage manuel, contrôler résistance et minuterie, nettoyer l'évaporateur.
- **Armoire** : pas dans la liste des défauts provoqués ; reconnu s'il arrive.

### F5 — ventilateur de l'évaporateur arrêté (scénario 5)
- **Physique** : l'air de l'enceinte ne passe plus sur l'évaporateur ; mêmes effets que F4.
- **Modèle** : comme F4, **plus** courant du ventilateur −0,28 A (il tombe presque à 0).
- **Capteurs** : les mêmes que F4, et surtout la **pince I_VEV** : c'est elle qui sépare F5 de F4.
- **On lit** : `CONFIRME F5` à 3970 s.
- **Technicien** : contrôler l'alimentation et le bobinage du moteur, libérer l'hélice, remplacer le moteur.
- **Armoire** : **provoqué avec l'encadreur** (ventilateur débranché hors tension, puis remise sous tension).

### F6 — capillaire obstrué (scénario 6)
- **Physique** : un bouchon (humidité, impuretés) freine le passage ; le liquide s'accumule avant, l'évaporateur manque de fluide.
- **Modèle** : Tsat évap −8 °C, SH +10 °C, **SC +5 °C**, écart refoulement +15 °C, courant −25 %, enceinte +6 °C.
- **Capteurs** : P_BP, T_ASP, **T_LIQ** (SC monte : c'est ce qui le sépare de F1, où SC baisse).
- **On lit** : `CONFIRME F6` à 3950 s.
- **Technicien** : remplacer le filtre déshydrateur, souffler ou remplacer le capillaire, tirer au vide, recharger.
- **Armoire** : jamais provoqué ; simulation seulement.

### F7 — compresseur inefficace (scénario 7)
- **Physique** : clapets usés ; le compresseur ne crée plus assez d'écart entre BP et HP.
- **Modèle** : Tsat évap **+4 °C**, Tsat cond **−6 °C**, SC −3 °C, écart refoulement +15 °C, courant −30 %, enceinte +6 °C.
- **Capteurs** : P_BP (monte) et P_HP (baisse) en même temps, I_CMP.
- **On lit** : `CONFIRME F7` à 3970 s.
- **Technicien** : contrôler le taux de compression et le courant, remplacer le compresseur si c'est confirmé.
- **Armoire** : jamais provoqué ; simulation seulement.

### F8 — isolation, porte ou joint (scénario 8)
- **Physique** : de l'air chaud entre ; l'armoire n'arrive plus à rester froide.
- **Modèle** : Tsat évap +4 °C, SH +5 °C, enceinte +6 °C.
- **Capteurs** : T_AMB, P_BP, T_ASP ; et l'**ILS** quand la porte est vraiment ouverte (alors seul F8 reste possible).
- **On lit** : `CONFIRME F8` à 3970 s.
- **Technicien** : fermer la porte, contrôler et remplacer le joint, inspecter l'isolation.
- **Armoire** : **provoqué avec l'encadreur** (porte entrouverte ou joint décollé, temps limité pour ne pas abîmer les produits).

### F9 — sous‑tension (scénario 9)
- **Physique** : le secteur baisse (175 V) ; le moteur force et chauffe.
- **Modèle** : tension −45 V, courant +30 %.
- **Capteurs** : ZMPT101B (U_SEC), pince I_CMP.
- **On lit** : `relais=COUPE` à 3900 s (**sûreté** `U_MIN`), puis `CONFIRME F9` à 3940 s ; voyant RELAIS allumé. Le relais se réarme quand la tension revient, après l'anti‑court‑cycle de 5 min.
- **Technicien** : vérifier la tension, installer un régulateur ou une protection, prévoir un secours.
- **Armoire** : **provoqué avec l'encadreur uniquement**, avec un matériel de réglage de tension adapté et approuvé par lui (230 V).

### F10 — défaut de capteur (scénario 10)
- **Physique** : le circuit est sain, mais le transmetteur BP est débranché.
- **Modèle** : aucune dérive ; la voie P_BP devient **invalide**.
- **On lit** : BP = `-999` (jamais 0), `CONFIRME F10` à 3890 s. Les règles qui utilisent la BP sont désactivées : pas de faux F1.
- **Technicien** : contrôler le câblage et la sonde signalée, remplacer si besoin.
- **Armoire** : **provoqué avec l'encadreur** (connecteur d'un capteur basse tension débranché). Même logique pour le câble d'ILS absent ou l'opto retiré : la voie passe invalide.

### Les paires qu'un débutant confond

| Paire | Ce qui tranche |
|---|---|
| F1 / F6 | sous‑refroidissement : **baisse** en F1, **monte** en F6 |
| F4 / F5 | courant du ventilateur de l'évaporateur : normal en F4, **presque nul** en F5 |
| F2 / F3 | sous‑refroidissement et surchauffe : SC ↑ et SH ↓ en F2 ; approche condenseur ↑ en F3 |
| F7 / F1 | BP : **monte** en F7, baisse en F1 |
| F8 / F4 | porte (ILS) et Tsat évap : BP ↑ en F8, ↓ en F4 |

---

## 7. Qui doit comprendre quoi

| Personne | Ce qu'elle doit comprendre | À lire | À faire |
|---|---|---|---|
| **Élève, débutant** | le cycle, ce que mesure chaque capteur, les signatures des défauts | §§ 1, 2, 6 de ce guide ; le jeu « Enquêtes au capillaire » | rejouer NORMAL, F1, F3, F5, F9, F10 dans velxio.dev |
| **Étudiant qui modifie le code** | le cycle du § 3, le rôle de chaque dossier, la règle « le cœur ne connaît pas le matériel » | `firmware/README.md`, `docs/SOP_firmware_velxio.md` | tests d'abord (`pio test -e native`), puis campagne native, puis velxio.dev |
| **Technicien de pose** | brochage, adaptations électriques, pose sur Schrader et sondes, séparation 230 V / basse tension | `docs/conception/interfaces.md`, `docs/schemas/` | poser, vérifier les voies (aucune à `-999`), lancer l'apprentissage |
| **Encadreur** | sûreté (relais NF, contacteur, 3 cas de coupure), justesse des signatures | ce guide § 3 et § 6, `surete/`, `matrice.cpp` | valider le câblage, conduire les défauts provoqués, remplir le questionnaire technicien |
| **Exploitant** | ce que dit un SMS, quoi faire, comment acquitter (« OK ») | fiche « Que faire ? » de la page web | répondre « OK », appeler le technicien |

---

## 8. Les liens : capteur → code → grandeur → défaut → action

| Capteur | Voie | Pilote (code) | Grandeur | Défauts | Si invalide | Action liée |
|---|---|---|---|---|---|---|
| Transmetteur BP | P_BP | `acquisition/capteurs.cpp` | Tsat évap | F1, F2, F4–F8 | F10, règles BP désactivées | contrôler le transmetteur |
| Transmetteur HP | P_HP | `acquisition/capteurs.cpp` | Tsat cond, approche, SC, écart refoulement | F1–F7 ; **coupure HP** | F10 | nettoyer le condenseur si F3 |
| DS18B20 aspiration | T_ASP | `acquisition/ds18b20.cpp` | surchauffe | F1, F2, F4–F6, F8 | F10 | — |
| DS18B20 ligne liquide | T_LIQ | `ds18b20.cpp` | sous‑refroidissement | F1, F2, F6, F7 | F10 | — |
| DS18B20 refoulement | T_REF | `ds18b20.cpp` | écart refoulement | F1–F7 | F10 | — |
| DS18B20 enceinte | T_AMB | `ds18b20.cpp` | température enceinte (SMS, OLED) | F1, F3–F8 | F10 | — |
| DS18B20 entrée évaporateur | T_EVI | `ds18b20.cpp` | affichée et journalisée | — | F10 | — |
| DHT11 | T_ACO, HR_LOC | `main_real.cpp` (bibliothèque DHT) | approche condenseur | F3, F2 | F10 | — |
| Pince compresseur | I_CMP | `acquisition/capteurs.cpp` | courant normalisé | F1–F7, F9 ; **coupure I** | F10 | — |
| Pince ventilateur | I_VEV | `capteurs.cpp` | courant ventilateur | **F5** | F10 | contrôler le moteur |
| ZMPT101B | U_SEC | `capteurs.cpp` | tension | **F9** ; **coupure U** | F10, jamais de coupure U sur capteur débranché | protection de tension |
| ILS | PORTE | `acquisition/tor.cpp` | mode porte | F8 seul pendant l'ouverture | F10 | fermer la porte |
| PC817 | DEGIV | `tor.cpp` | mode dégivrage | diagnostic en pause | F10 (aussi : aucun dégivrage en 24 h) | contrôler l'opto et la minuterie |
| Relais NF | — | `surete/surete.cpp` | — | HP, I, U seulement | — | réarmement auto après 5 min ; `REARMER` après verrouillage |

---

## 9. Votre premier parcours (environ 1 h)

1. Lire les §§ 1 et 2 de ce guide (15 min).
2. Lancer les tests sur PC : `cd firmware` puis `pio test -e native` → `386 test cases: 386 succeeded`
   (détail : `docs/SOP_firmware_velxio.md`, procédure A).
3. Générer les projets velxio.dev et lancer **NORMAL** : vérifier qu'aucun `CONFIRME` n'apparaît.
4. Lancer **F3**, puis **F5**, puis **F10** : noter pour chacun l'instant de `CONFIRME`, les grandeurs qui
   ont bougé, et les comparer au § 6.
5. Lancer **F9** : vérifier que le relais coupe **avant** la confirmation (c'est la sûreté, pas le diagnostic).
6. Expliquer à quelqu'un, avec le tableau des paires (§ 6), pourquoi F4 et F5 ne se confondent pas.

Ce que ce parcours ne prouve pas : que l'armoire réelle se comporte comme le modèle. Les signatures du
modèle ont été écrites avec la même connaissance que la matrice ; seuls les essais sur l'armoire, avec
l'encadreur, le montreront.
