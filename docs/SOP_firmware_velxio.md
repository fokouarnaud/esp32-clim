# SOP — Comprendre, tester et simuler le firmware CF‑DDF (dépôt + velxio.dev)

| Rubrique | Valeur |
|---|---|
| Référence | SOP‑FW‑01, version 1.0 du 11/12/2026 |
| Objet | Décrire l'organisation du firmware, lancer les tests unitaires, rejouer chaque défaut (NORMAL, F1 à F10) dans l'ESP32 émulé de velxio.dev et archiver les preuves |
| Public | Étudiants, binôme relecteur, encadreur, jury, technicien qui reprend le projet |
| Exigences couvertes | US‑A1, A2, B1 à B3, C1, C2, G1, G2, G3 ; DoD « Moteur DDF », « Sûreté » et « Simulation Velxio » (PRD‑7) |
| Durée | Tests unitaires : 2 min. Campagne native : < 1 min. Un scénario velxio.dev : 5 à 8 min |
| Documents liés | `AGENTS.md` (GOALS, PRD), `firmware/README.md`, `docs/reproduire_demos.md`, `docs/demos.md`, `.claude/skills/velxio-sim/SKILL.md` |

> **Règles absolues.** Aucun identifiant, mot de passe, numéro de SIM ou de téléphone dans le dépôt ni dans un
> projet velxio.dev (les projets gratuits sont **publics**). `secrets.h` et `sondes.h` restent hors git ; seul
> `secrets.example.h` part dans la simulation. Chacun se connecte **lui‑même** à velxio.dev.
> La simulation ne remplace pas l'essai sur l'armoire : toute intervention 230 V se fait hors tension, par
> l'encadreur, et le câblage relais → contacteur doit être validé par lui avant la mise sous tension.

---

## 1. Prérequis

| Outil | Rôle | Vérification |
|---|---|---|
| Git | cloner le dépôt | `git --version` |
| Python ≥ 3.10 | campagne, génération des projets velxio | `python --version` |
| PlatformIO Core | tests natifs et compilations | `pio --version` |
| Navigateur récent | velxio.dev | Chrome, Edge ou Firefox |
| Compte velxio.dev gratuit | importer et lancer un projet | connexion par l'utilisateur |

```sh
git clone https://github.com/fokouarnaud/esp32-clim.git
cd esp32-clim
git checkout main          # version publiée ; develop = travail en cours
```

**Windows.** Si `pio` n'est pas reconnu : `%USERPROFILE%\.platformio\penv\Scripts\pio.exe`. L'env `native`
a besoin de `gcc`/`g++` : sans eux, tous les tests finissent en `ERRORED`. Avant chaque session :

```powershell
$env:PATH = "$env:USERPROFILE\.platformio\packages\toolchain-gccmingw32\bin;$env:PATH"
```

---

## 2. Organisation du code

### 2.1 Principe

Le firmware est coupé en deux :

- **le cœur `firmware/lib/ddf_core/src/ddf/`**, en C++14 pur, **sans Arduino**. Il contient toute la logique
  (grandeurs, diagnostic, sûreté, alertes, journal, page web). Il compile et se teste sur un PC ;
- **les points d'entrée `firmware/src/`**, un par environnement. Eux seuls connaissent le matériel, à travers
  l'interface `ddf/hal/bus.h`.

Conséquence vérifiable : le cœur est **identique au bit près** entre la simulation et l'armoire
(`sh outils/verifier_ddf_identique.sh`, § 4.1). Seule la **source des mesures** change.

### 2.2 Carte des dossiers

| Dossier (`ddf/…`) | Rôle | Fichiers principaux |
|---|---|---|
| `controleur.*` | Orchestration d'un cycle | `ControleurDdf` |
| `hal/` | Interfaces matérielles abstraites (SPI, I2C, UART, ADC, GPIO) | `bus.h`, `adc_banc_velxio.*` |
| `modele/` | Vocabulaire PRD‑4 (voies, défauts), tables de saturation des fluides, paramètres, NVS | `modele.*`, `thermo.*`, `tables_fluides.h`, `parametres.*`, `persistance.*` |
| `acquisition/` | Conversions capteurs, DS18B20, entrées tout‑ou‑rien, sources de mesures | `capteurs.*`, `ds18b20.*`, `tor.*`, `scenario.*`, `source_capteurs.*`, `source_hybride.*` |
| `diagnostic/` | Référence saine, matrice symptômes → défauts, persistance, fiches de dépannage | `reference.*`, `matrice.*`, `diagnostic.*`, `depannage.*` |
| `surete/` | Coupure HP / I / U, anti‑court‑cycle, verrouillage, relais fail‑safe, journal | `surete.*`, `supervision.*`, `journal_surete.*`, `commande_console.*`, `fiche_surete.*` |
| `alertes/` | SMS et appels (SIM800L), buzzer, voyant, OLED, signes de vie, SMS « ETAT » | `alertes.*`, `gsm.*`, `modem.*`, `signalisation.*`, `sms_etat.*`, `vie.*` |
| `journal/` | CSV PRD‑4, historique, export, tampon et surveillance microSD | `journal.*`, `export_csv.*`, `historique.*`, `tampon_sd.*`, `surveillance_sd.*` |
| `web/` | Page du smartphone, routes HTTP, login, audit, JSON d'état, portail captif, WiFi AP/STA | `page_tableau.*`, `routes.*`, `auth.*`, `audit.*`, `etat_json.*`, `portail.*`, `reseau.*` |

| Point d'entrée (`firmware/src/`) | Usage |
|---|---|
| `main_real.cpp` | Armoire réelle ; **aussi** le banc velxio.dev quand il est compilé avec `CF_DDF_VELXIO` |
| `main_sim.cpp` | Scénario rejoué seul (env `sim`, historique) |
| `main_sim_capteurs.cpp` | Ancien banc de capteurs velxio (env `sim_capteurs`) |
| `hal_real/adaptateurs.h` | Implémente `bus.h` avec SPI, Wire, Serial2, `analogRead` |

### 2.3 Environnements PlatformIO (`firmware/platformio.ini`)

| Env | Cible | Commande | Remarque |
|---|---|---|---|
| `native` | PC | `pio test -e native` | Tests Unity, `-Wall -Wextra -Werror` |
| `real` | ESP32 de l'armoire | `pio run -e real` | Pilotes réels, web, SMS, microSD |
| `velxio` | ESP32 émulé de velxio.dev | `pio run -e velxio` | `main_real.cpp` + `CF_DDF_VELXIO` (WiFi « Velxio‑GUEST », temps accéléré) ; ajouter `-DSCENARIO=n` pour rejouer un scénario |
| `sim` | ESP32, scénario seul | `pio run -e sim` | `-DSCENARIO=n` (0 = NORMAL, 1 à 10 = F1 à F10) |
| `sim_capteurs` | ancien banc | `pio run -e sim_capteurs` | Vérification de compilation |

### 2.4 Déroulé d'un cycle (`ControleurDdf`)

```
Source de mesures ──> Mesures (qualité ok / invalide / hors plage, jamais 0)
   (capteurs ou scénario)        │
                                 ▼
                     Grandeurs dérivées (Tsat évap / cond, SH, SC, approche condenseur,
                                         écart refoulement, courant normalisé)
                                 │
            ┌────────────────────┼────────────────────────┐
            ▼                    ▼                        ▼
   Sûreté (HP, I, U seulement)   Diagnostic                Journal CSV, historique,
   relais NF, anti-court-cycle,  1. inhibitions (5 min     page web, OLED
   verrouillage 3 coupures/h        démarrage, dégivrage,
                                     porte : F8 seul)
                                 2. voie invalide → F10 d'abord (US-B3)
                                 3. symptômes ↑ / = / ↓ : écart à la référence
                                    saine > max(k·σ, plancher), k = 3
                                 4. score de chaque défaut = concordance avec sa
                                    ligne de matrice ; meilleur score ≥ seuil
                                 5. persistance 30 cycles (~5 min) → CONFIRME
                                 │
                                 ▼
                     Alertes : SMS, appel si non acquitté, buzzer, voyant
```

La sûreté **ne lit jamais** le diagnostic : un défaut F1 à F8 ou F10 n'ouvre jamais le relais.

### 2.5 La matrice (`ddf/diagnostic/matrice.cpp`, source unique)

Colonnes : BP, HP, SH, SC, approche condenseur, écart refoulement, I_CMP, I_VEV, T_AMB, U_SEC.
↑ hausse, ↓ baisse, = normal, · indifférent.

| Défaut | BP | HP | SH | SC | APP | ΔT_REF | I_CMP | I_VEV | T_AMB | U_SEC |
|--------|--|--|--|--|--|---|---|---|---|---|
| F1 manque de fluide / fuite | ↓ | ↓ | ↑ | ↓ | ↓ | ↑ | ↓ | = | ↑ | = |
| F2 surcharge | ↑ | ↑ | ↓ | ↑ | ↑ | ↓ | ↑ | = | · | = |
| F3 mauvaise condensation | ↑ | ↑ | · | · | ↑ | ↑ | ↑ | = | ↑ | = |
| F4 évaporateur givré | ↓ | ↓ | ↓ | · | · | ↓ | ↓ | = | ↑ | = |
| F5 ventilateur évaporateur HS | ↓ | ↓ | ↓ | · | · | ↓ | ↓ | ↓ | ↑ | = |
| F6 capillaire obstrué | ↓ | · | ↑ | ↑ | · | ↑ | ↓ | = | ↑ | = |
| F7 compresseur inefficace | ↑ | ↓ | · | ↓ | ↓ | ↑ | ↓ | = | ↑ | = |
| F8 isolation / porte / joint | ↑ | · | ↑ | · | · | · | · | = | ↑ | = |
| F9 sous‑tension | · | · | · | · | · | · | ↑ | · | · | ↓ |
| F10 défaut capteur | · | · | · | · | · | · | · | · | · | · |

F10 ne se lit pas sur une tendance : il est levé dès qu'une voie est `invalide`, avant tout autre défaut (US‑B3).

Ce tableau est une **lecture** du C++ pour ce document ; la matrice ne se recopie jamais ailleurs (le jeu et le
rapport la régénèrent par `jeu_web/outils/extraire_catalogue.py`). Modifier la matrice = modifier
`matrice.cpp`, puis relancer les tests (§ 3) et la campagne (§ 4).

### 2.6 Conventions

- Un module = un `.h` + un `.cpp` + un dossier `test/test_<module>/`.
- Includes depuis la racine du cœur : `#include "ddf/diagnostic/matrice.h"` ; un seul espace de noms `ddf`.
- Noms de fichiers uniques (velxio.dev aplatit le projet).
- Aucune valeur magique : seuils dans `Parametre` ou le catalogue (`diagnostic.h` : `kSigma = 3`,
  `persistanceCycles = 30`, `inhibitionDemarrageS = 300`).
- Commits : citer l'US (`feat(ddf): … (US-B2)`), travail sur `develop`.

---

## 3. Procédure A — tests unitaires (sur PC)

| Étape | Action | Résultat attendu |
|---|---|---|
| A1 | `cd firmware` | — |
| A2 | `pio test -e native` | `386 test cases: 386 succeeded` (relevé le 11/12/2026, ≈ 1 min 40 s) |
| A3 | En cas d'échec, relancer un module : `pio test -e native -f test_matrice -v` | La ligne `FAIL` donne le fichier, la ligne et la valeur |
| A4 | Tests de sûreté (démo 14) : `pio test -e native -f test_surete -f test_controleur -f test_source_capteurs -v` | `test_surete` 12/12, `test_controleur` 21/21, `test_source_capteurs` 20/20 (relevé le 11/12/2026) |
| A5 | Compilations : `pio run -e real` puis `pio run -e velxio` | `SUCCESS`, aucun avertissement |

**Un test par module** (`firmware/test/`) : `test_thermo` (Tsat, ≤ 0,5 °C de CoolProp), `test_matrice`
(codage ↑/=/↓, scores), `test_diagnostic` (persistance, inhibitions, F10 prioritaire), `test_reference`
(apprentissage refusé si défaut actif ou < 80 % de valeurs valides), `test_surete` (coupure HP / I / U
seulement, anti‑court‑cycle 5 min, verrouillage), `test_scenarios` (11 scénarios), `test_journal`
(format CSV PRD‑4), `test_alertes`, `test_gsm`, `test_modem`, `test_sms_etat`, `test_routes`, `test_auth`…

**Écrire un nouveau test (TDD)** : créer `test/test_<module>/test_main.cpp` (Unity : `setUp`, `tearDown`,
`RUN_TEST`), le voir échouer, puis écrire le code. Toute modification de la sûreté (EPIC C) commence par
un test.

---

## 4. Procédure B — campagne de simulation native (sur PC)

Elle fait tourner le **vrai contrôleur** sur 11 scénarios × 20 graines, 7 jours sains par graine et
3 vitesses d'apparition du défaut. Faire la procédure A d'abord (elle installe le g++).

| Étape | Action | Résultat attendu |
|---|---|---|
| B1 | Depuis la racine : `python simulation/campagne/lancer_campagne.py` | Moins d'une minute |
| B2 | Lire la synthèse | 200/200 défauts bien classés, 0 alarme sur NORMAL, confirmation entre 290 et 380 s, 0 fausse alarme sur 140 jours sains, seul F9 coupe (`U_MIN`), délai maximal 550 s avec une rampe de 900 s |
| B3 | `git diff simulation/resultats` | Vide : la campagne est déterministe |

Sorties : `simulation/resultats/resultats.csv`, `normal_7j.csv`, `resultats_rampe.csv`, `series/`, figures
`rapport/img/sim_*.png`, macros `rapport/figures/resultats_simulation.tex`.

### 4.1 Cœur identique entre simulation et armoire

```sh
cd firmware && sh outils/verifier_ddf_identique.sh
```

Attendu : aucune ligne `DIFFERENT`, puis `39 objets compares, 0 differents` (relevé le 11/12/2026) (DoD Simulation n° 3).

---

## 5. Procédure C — rejouer chaque défaut dans velxio.dev

### 5.1 Générer les projets (une fois, ou après toute modification du firmware)

```sh
cd firmware && pio run -e velxio && cd ..      # fournit AsyncTCP / ESPAsyncWebServer
python simulation/preparer_velxio.py tout       # 11 scénarios + banc capteurs
python simulation/preparer_velxio.py 3          # ou un seul : 0 = NORMAL, 1..10 = F1..F10
```

Sortie : `simulation/velxio/cf-ddf-scenario<n>.vlx` et `cf-ddf-capteurs.vlx`. Chaque projet contient **le
même banc** (ESP32‑DevKitC V4, 5 DS18B20, DHT11, pressions, courants, tension, ILS, opto, relais, OLED, RTC,
microSD, SIM800L, buzzer, voyant) et **le même firmware** que l'armoire. En mode scénario, les mesures sont
rejouées depuis le modèle R404A au lieu d'être lues sur les capteurs. Le générateur s'arrête avec un message
clair si une retouche de bibliothèque ne s'applique plus.

### 5.2 Lancer un scénario

| Étape | Action | Contrôle |
|---|---|---|
| C1 | Ouvrir <https://velxio.dev/editor> et **se connecter soi‑même** | Nom du compte en haut à droite |
| C2 | **File → Import project (.vlx)**, choisir `cf-ddf-scenario<n>.vlx` | Le banc s'affiche, bibliothèques déjà déclarées |
| C3 | **Compile** | « Compilation successful » en 1 à 3 min (un échec affiche `error:` ou `build stopped`) |
| C4 | **Run**, ouvrir le moniteur série | `DS18B20 trouvees : 5`, WiFi `Velxio-GUEST` connecté, serveur web démarré |
| C5 | Suivre les lignes `t=…s etat=… defaut=… T_AMB=… HP=… BP=… SH=… I=… U=… porte=… degiv=… relais=…` | Temps accéléré : 10 s simulées toutes les 200 ms |
| C6 | Attendre la ligne attendue (§ 5.3), puis 10 s de plus | Classe et instant conformes |
| C7 | Capture d'écran (banc + moniteur), relevé dans la fiche (§ 6) | Fichier `docs/preuves/US-G2/velxio_dev_scenario_<n>.png` |
| C8 | **Stop** avant d'importer le scénario suivant | — |

Avec Claude Code, le skill `velxio-sim` enchaîne C2 à C7 par Playwright MCP ; la connexion (C1) reste faite
par l'utilisateur.

### 5.3 Résultats attendus par scénario

Le défaut est injecté à **t = 3600 s**. Avant, le régime est sain ; l'inhibition de démarrage dure 300 s.
Référence : `simulation/resultats/velxio_dev.csv` (relevé du 29/11/2026, confirmé le 04/12/2026).

| n | Scénario | Ce qui doit bouger sur la ligne série | Ligne attendue | Instant (délai) | Relais |
|---|---|---|---|---|---|
| 0 | NORMAL | Rien : HP ≈ 18,1 bar, BP ≈ 1,0 bar, T_AMB ≈ −18 °C | `etat=AUCUN` jusqu'à t ≥ 5400 s, aucun `CONFIRME` | — | `OK` |
| 1 | F1 manque de fluide | BP ↓, HP ↓, SH ↑, I ↓, T_AMB ↑ | `CONFIRME F1` | 3970 s (370 s) | `OK` |
| 2 | F2 surcharge | BP ↑, HP ↑, SH ↓, I ↑ | `CONFIRME F2` | 3970 s (370 s) | `OK` |
| 3 | F3 mauvaise condensation | HP ↑ (≈ 23 bar), BP ↑, I ↑, T_AMB ↑ | `CONFIRME F3` | 3940 s (340 s) | `OK` |
| 4 | F4 évaporateur givré | BP ↓, HP ↓, SH ↓, I ↓, T_AMB ↑ | `CONFIRME F4` | 3970 s (370 s) | `OK` |
| 5 | F5 ventilateur évaporateur HS | comme F4, **plus courant du ventilateur ↓** (c'est lui qui tranche) | `CONFIRME F5` | 3970 s (370 s) | `OK` |
| 6 | F6 capillaire obstrué | BP ↓, SH ↑, SC ↑, I ↓ | `CONFIRME F6` | 3950 s (350 s) | `OK` |
| 7 | F7 compresseur inefficace | BP ↑, HP ↓, I ↓, T_AMB ↑ | `CONFIRME F7` | 3970 s (370 s) | `OK` |
| 8 | F8 isolation / porte | BP ↑, SH ↑, T_AMB ↑ | `CONFIRME F8` | 3970 s (370 s) | `OK` |
| 9 | F9 sous‑tension | U ↓, I ↑ | `relais=COUPE` (sûreté `U_MIN`) **puis** `CONFIRME F9` ; voyant RELAIS allumé | coupure 3900 s, confirmation 3940 s (340 s) | `COUPE` |
| 10 | F10 défaut capteur | BP = `-999` (invalide, **jamais 0**) | `CONFIRME F10` | 3890 s (290 s) | `OK` |

Critères d'acceptation (GOALS, PRD‑7) : bonne classe pour 10/10 défauts, aucune alarme sur NORMAL, délai
≤ 15 min (900 s), **seul F9 ouvre le relais**. Un écart sur l'un d'eux = non‑conformité (§ 7).

### 5.4 Banc de capteurs en direct (US‑G3, sûreté)

Importer `cf-ddf-capteurs.vlx`, Compile, Run.

| Essai | Geste | Attendu |
|---|---|---|
| Démarrage | — | Après 300 s : `etat=AUCUN`, T_REF 87,1 / T_LIQ 37,7 / T_EVI −28,8 / T_ASP −22,1 / T_AMB −18,2 °C, HP ≈ 18,1 bar, BP ≈ 1,0 bar |
| Haute pression | Potentiomètre HP vers la droite, au‑delà de 26,0 bar (R404A) | `relais=COUPE` (`HP_MAX`), OLED `COUPURE HP`, buzzer, voyant ; le diagnostic peut rester normal |
| Réarmement | Ramener le potentiomètre | `relais=OK` après l'anti‑court‑cycle de 5 min, buzzer muet |
| Verrouillage | 3 coupures en 1 h | `relais=COUPE_VERROUILLE` ; taper `REARMER` dans « Send » → `Rearmement manuel : verrouillage leve`. `SILENCE` coupe le buzzer 30 min |
| Porte | Interrupteur « porte » en position 1 | `porte=1`, seul F8 reste possible |
| Dégivrage | Interrupteur « dégivrage » en position 1 | `degiv=1`, diagnostic inhibé puis égouttage |

Limites de l'offre gratuite : la page web de l'ESP32 émulé n'est pas consultable (passerelle payante), le
panneau SIM800L n'envoie qu'un SMS de test fixe. Le tableau de bord se teste sur PC
(`python simulation/tableau_web/serveur_banc.py 3 3500 1.0`, puis <http://localhost:8080>) et les SMS par
`python simulation/alertes/lancer_banc_alertes.py 3 600` (voir `docs/reproduire_demos.md`, démos 16 et 17).

---

## 6. Enregistrements (fiche à remplir à chaque campagne)

| Date | Opérateur (identifiant, pas de nom réel requis) | Commit (`git log --oneline -1`) |
|---|---|---|
| | | |

| Contrôle | Résultat | Preuve |
|---|---|---|
| Tests unitaires (A2) | … / 386 | sortie `pio test` |
| Compilation `real` et `velxio` (A5) | OK / KO | sortie `pio run` |
| Campagne native (B2, B3) | … / 200, diff vide ? | `resultats.csv` |
| Cœur identique (4.1) | … différents | sortie du script |
| Scénarios velxio 0 à 10 | classe, instant, relais pour chacun | `velxio_dev.csv` + captures |
| Banc capteurs (5.4) | coupure HP, réarmement, verrouillage | captures |

Ranger les preuves dans `docs/preuves/US-G1/`, `US-G2/`, `US-G3/` (et `US-C1/` pour la sûreté) ; mettre à jour
`simulation/resultats/velxio_dev.csv`. Ne commiter que sur demande, sur `develop`, en citant l'US.

---

## 7. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| Tous les tests `ERRORED`, « 'gcc' n'est pas reconnu » | g++ absent du PATH (Windows) | Commande PowerShell du § 1 |
| `pio` introuvable | PlatformIO hors du PATH | `%USERPROFILE%\.platformio\penv\Scripts\pio.exe` |
| `preparer_velxio.py` : bibliothèque introuvable | `pio run -e velxio` pas lancé | Le lancer, puis régénérer |
| `preparer_velxio.py` : retouche non appliquée | Bibliothèque mise à jour | Lire le message, adapter `RETOUCHES` dans le générateur |
| Compilation velxio : HTTP 400 | Fichier refusé par le serveur (ex. `Hash.h` ESP8266) | Régénérer le projet (la retouche le retire) |
| Rien sur le moniteur série | Run pas lancé ou mauvais débit | 115200 bauds, relancer Run |
| `DS18B20 trouvees : 0` | Projet importé d'une ancienne version | Régénérer et réimporter le `.vlx` |
| Mauvaise classe confirmée | Matrice, modèle ou référence modifiés | Rejouer la campagne native (§ 4) ; si elle échoue aussi, revenir aux tests `test_matrice` et `test_scenarios` |
| Relais `COUPE` sur un autre défaut que F9 | Régression de sûreté | **Bloquant** : `pio test -e native -f test_surete -f test_controleur`, ne rien publier |
| F10 affiche `0` au lieu de `-999` | Voie invalide mal propagée | Bloquant (US‑A1 CA4) : `test_capteurs`, `test_source_capteurs` |

---

## 8. Ce que cette procédure ne prouve pas

Les signatures de défaut du générateur ont été écrites avec la même connaissance que la matrice : la
simulation valide la chaîne logicielle, pas la physique de l'armoire. Restent à faire sur site, avec
l'encadreur : défauts provoqués F3, F5, F8, F9, F10 (≥ 3 essais chacun, ≥ 80 % bien classés, ≤ 15 min),
7 jours sains (≤ 1 fausse alarme), délai du SMS (≤ 2 min), sécurité positive (ESP32 débranché = compresseur
autorisé, preuve vidéo). Le questionnaire `docs/relecture/questionnaires/technicien_firmware.pdf` (parties A
simulation et B réel) sert à recueillir l'avis de l'encadreur ou du technicien sur ces essais.
