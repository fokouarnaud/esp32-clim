# Reproduire les résultats des démonstrations CF-DDF

Ce guide permet à quiconque (jury, encadreur, binôme) de refaire les 15 démonstrations de la
soutenance (`docs/demos.md`) et de retrouver les mêmes chiffres que le chapitre 5 du rapport.

- Dépôt : <https://github.com/fokouarnaud/esp32-clim> (branche `main`)
- Projet velxio.dev public (banc de capteurs, démo 15) : <https://velxio.dev/fokouarnaud/esp32clim/>

Aucun identifiant n'est nécessaire pour les démos 1, 2, 14 et 15 (consultation et exécution).
Les démos 3 à 13 importent un paquet dans l'éditeur velxio.dev : il faut un compte velxio.dev
gratuit, sur lequel **chacun se connecte lui-même**.

## 0. Prérequis

| Outil | Rôle | Vérification |
|---|---|---|
| Git | cloner le dépôt | `git --version` |
| Python ≥ 3.10 | scripts de campagne, paquets velxio, figures | `python --version` |
| PlatformIO Core | tests natifs, compilation du firmware et de la campagne | `pio --version` |
| matplotlib, numpy | figures de la campagne | `pip install matplotlib numpy` |
| Navigateur récent | velxio.dev | Chrome, Edge ou Firefox |

```sh
git clone https://github.com/fokouarnaud/esp32-clim.git
cd esp32-clim
```

Sous Windows, si `pio` n'est pas dans le PATH : `%USERPROFILE%\.platformio\penv\Scripts\pio.exe`.
La première commande PlatformIO télécharge les chaînes de compilation (quelques minutes).
Sous Windows, l'env `native` a besoin de `gcc`/`g++` dans le PATH ; sinon tous les tests finissent
en `ERRORED` (« 'gcc' n'est pas reconnu… »). Utiliser celui de PlatformIO :

```powershell
$env:PATH = "$env:USERPROFILE\.platformio\packages\toolchain-gccmingw32\bin;$env:PATH"
```

## 1. Démo 1 — tests unitaires du cœur `ddf_core`

```sh
cd firmware
pio test -e native
```

**Attendu** : `386 test cases: 386 succeeded`. Les tests couvrent les grandeurs dérivées, la
matrice de diagnostic, la persistance, les inhibitions, la sûreté, les alertes et le journal CSV.

## 2. Démo 2 — campagne de simulation native

Depuis la racine du dépôt :

```sh
python simulation/campagne/lancer_campagne.py
```

Faire d'abord la démo 1 : elle installe le g++ de PlatformIO (`toolchain-gccmingw32` sous
Windows) ; à défaut, le script prend le `g++` du PATH (Linux, macOS).
Le script compile `simulation/campagne/campagne.cpp` avec ce g++ (`-std=gnu++14 -Werror`)
et fait tourner le **vrai contrôleur** du firmware sur 11 scénarios × 20 graines, 7 jours sains par
graine et 3 vitesses d'apparition de défaut. Durée : moins d'une minute.

**Sorties** (déjà versionnées, régénérées à l'identique) :

- `simulation/resultats/resultats.csv`, `normal_7j.csv`, `resultats_rampe.csv`, `series/` ;
- figures `rapport/img/sim_*.png` et macros `rapport/figures/resultats_simulation.tex`.

**Attendu** : 200/200 défauts bien classés (100 %), 0 alarme sur NORMAL, délais de confirmation
290 à 380 s (moyenne 357 s), 0 fausse alarme sur 140 jours sains, seul F9 coupe le compresseur
(cause `U_MIN`), délai maximal 550 s avec une rampe de 900 s. `git diff simulation/resultats`
doit être vide : la campagne est déterministe.

## 3. Démos 3 à 13 — scénarios NORMAL et F1 à F10 dans l'ESP32 émulé (velxio.dev)

1. Générer les projets (une fois ; `pio run -e velxio` fournit les bibliothèques web copiées
   dans le projet) :

   ```sh
   cd firmware && pio run -e velxio && cd ..
   python simulation/preparer_velxio.py tout     # -> simulation/velxio/cf-ddf-scenario0..10.vlx + cf-ddf-capteurs.vlx
   ```

   Chaque projet contient le **même** banc (ESP32-DevKitC V4, 5 DS18B20, DHT11, capteurs de
   pression, de courant et de tension, ILS, opto, relais, OLED, RTC, microSD, SIM800L, buzzer,
   voyant ; rôle de chaque pièce dans le `README.md`) et le **même** firmware que l'armoire
   (`src/main_real.cpp` compilé avec `CF_DDF_VELXIO`). En mode scénario, les mesures sont rejouées
   depuis le modèle R404A au lieu d'être lues sur les capteurs.
2. Ouvrir <https://velxio.dev/editor> et se connecter avec son propre compte.
3. Menu **File → Import project (.vlx)**, choisir `cf-ddf-scenario<n>.vlx` (0 = NORMAL, 1 à 10 =
   F1 à F10). Les bibliothèques sont déclarées dans le projet : rien à installer.
4. Cliquer sur **Compile** (≈ 1 à 3 min) puis **Run**, et ouvrir le moniteur série. Le temps
   simulé est accéléré : une ligne par cycle de 60 s.

**Attendu** (relevé le 29/11/2026, `simulation/resultats/velxio_dev.csv`, confirmé le 04/12/2026 sur le banc complet) — défaut injecté à
t = 3600 s :

| Scénario | Ligne à observer | Instant |
|---|---|---|
| NORMAL (0) | `etat=AUCUN` jusqu'à la fin, aucun `CONFIRME` | 5400 s |
| F1, F2, F4, F5, F7, F8 | `CONFIRME Fx` | 3970 s |
| F3 | `CONFIRME F3` | 3940 s |
| F6 | `CONFIRME F6` | 3950 s |
| F9 | `relais=COUPE` puis `CONFIRME F9` ; voyant RELAIS allumé | 3900 s / 3940 s |
| F10 | `CONFIRME F10`, mesure BP invalide (`-999`, jamais 0) | 3890 s |

Seul F9 allume le voyant RELAIS : l'ESP32 ne coupe que sur haute pression, surintensité ou
sous-tension sévère.

## 4. Démo 14 — cas de test de sûreté

```sh
cd firmware
pio test -e native -f test_surete -f test_controleur -f test_source_capteurs -v
```

**Attendu** : 12/12 cas `test_surete` et 18/18 cas `test_controleur` réussis (coupure HP,
surintensité, sous-tension, anti-court-cycle de 5 min, verrouillage après 3 coupures en 1 h,
bypass ; relais jamais commandé par F1 à F8 ni F10) et 17/17 cas `test_source_capteurs`
(capteur de tension débranché : voie invalide, F10, jamais de coupure `U_MIN` ; vraie
sous-tension toujours mesurée).

## 5. Démo 15 — banc de capteurs en direct

1. Importer `simulation/velxio/cf-ddf-capteurs.vlx` (même banc ; les capteurs câblés pilotent le
   DDF), **Compile** puis **Run**, moniteur série ouvert.
2. **Attendu au démarrage** : `DS18B20 trouvees : 5`, WiFi `Velxio-GUEST` connecté, puis après
   l'inhibition de 300 s `etat=AUCUN`, T_REF 87,1 / T_LIQ 37,7 / T_EVI −28,8 / T_ASP −22,1 /
   T_AMB −18,2 °C, HP ≈ 18,1 bar, BP ≈ 1,0 bar.
3. **Provoquer une haute pression** : tourner le potentiomètre HP (il remplace le transmetteur
   0–34,5 bar, absent du catalogue velxio.dev) vers la droite. Au-delà du seuil `hp_max_bar` =
   26,0 bar (R404A), `relais=COUPE` : c'est la sûreté (`HP_MAX`) qui coupe, le diagnostic n'y est
   pour rien. L'écran OLED affiche `COUPURE HP`, le buzzer sonne et le voyant reste fixe : c'est une
   alarme de sûreté, même si le diagnostic reste normal. Ramener le potentiomètre : le relais se réarme
   après l'anti-court-cycle (5 min) et le buzzer se tait. Sur l'armoire, l'acquittement (page web
   ou SMS « OK ») fait taire le buzzer 30 min sans éteindre le voyant ; une nouvelle coupure le
   réarme. Dans velxio.dev, le panneau du SIM800L n'envoie qu'un SMS de test fixe : il ne permet pas
   d'acquitter. Le buzzer de velxio.dev est passif : l'env `velxio` le pilote par `tone()`/`noTone()`
   (sur l'armoire, buzzer actif piloté par simple niveau).
   **Verrouillage** : 3 coupures en 1 h (vite atteint en temps accéléré) → la ligne série affiche
   `relais=COUPE_VERROUILLE (3 coupures/h : taper REARMER)` et le relais reste coupé même avec une HP
   redevenue normale (US-C1 CA3). Taper `REARMER` dans le champ « Send » du moniteur série :
   `Rearmement manuel : verrouillage leve`, puis `relais=OK`, buzzer et voyant éteints. Si la HP est
   encore excessive, le réarmement ne réautorise pas le compresseur. `SILENCE` coupe le buzzer
   30 min. Sur l'armoire : même commande par le câble USB, ou bouton admin (`POST /api/rearmer`,
   session obligatoire) ; jamais par SMS.
4. **Porte et dégivrage** : l'interrupteur « porte » (position 1) ouvre la porte (`porte=1`, seul F8
   possible) ; l'interrupteur « dégivrage » (position 1) donne `degiv=1` (diagnostic inhibé, puis
   égouttage). Sur l'armoire, un câble d'ILS absent, un opto retiré ou aucun dégivrage vu en 24 h
   donnent `-999` (invalide) et F10 ; carte nue vérifiée le 04/12/2026 : `porte=-999 degiv=-999`.

La page web de l'ESP32 émulé n'est pas consultable avec l'offre gratuite (passerelle IoT payante) :
le tableau de bord se teste sur l'ESP32 réel (démo 16).

## 6. Démo 16 — tableau de bord sur smartphone (US-E2)

Sur l'armoire, le technicien **scanne le QR « WiFi »** de l'étiquette du coffret (ou rejoint
« CF-DDF » avec le mot de passe WPA2 de `secrets.h`). Le point d'accès est un **portail captif**
(`ddf/web/portail.cpp` + `DNSServer`) : le téléphone affiche « Se connecter au réseau » et ouvre
seul le tableau de bord. Sinon : second QR, ou **`http://192.168.4.1`** ; `http://cf-ddf.local`
marche aussi sur les appareils qui résolvent les noms mDNS (PC, iPhone, Android 12 et plus — non
garanti avant ; essayé le 03/12/2026 sur Android 14 : portail, IP et nom OK, preuves dans
`docs/preuves/US-E1/`). Portée : celle du WiFi de l'ESP32 (quelques dizaines de mètres) ; au-delà, ce sont
les SMS (démo 17).

Étiquette à imprimer : `python docs/etiquette/gen_etiquette.py` (lit `CF_MDP_AP` dans
`firmware/include/secrets.h` → `docs/etiquette/_build/etiquette_coffret.png`, jamais versionnée ;
sans `secrets.h`, produit l'exemple `docs/etiquette/etiquette_exemple.png`). La page (`ddf/web/page_tableau.cpp`) affiche en
temps réel (WebSocket `/ws`, une mise à jour par seconde ; repli sur `/api/etat` toutes les 2 s)
l'état du diagnostic, la fiche « Que faire ? », HP/BP avec leurs Tsat, surchauffe,
sous-refroidissement, approche condenseur, températures, courants, tension, porte et dégivrage.
Aucune application à installer, aucun internet : c'est le navigateur du téléphone.

Sans ESP32, le PC joue l'armoire avec le **même cœur** (vrai `ControleurDdf`, même page) :

```sh
python simulation/tableau_web/serveur_banc.py 3 3500 1.0   # F3 rejoué dès t = 3500 s, 1 cycle/s
```

- navigateur du PC : <http://localhost:8080> ;
- smartphone Android en USB (débogage USB activé) : `adb reverse tcp:8080 tcp:8080`, puis
  `http://localhost:8080` dans Chrome ; ou, sur le même WiFi que le PC, `http://<IP du PC>:8080`.

**Attendu** : « En direct » en haut à droite ; « Fonctionnement normal » (HP ≈ 18,2 bar,
approche ≈ 12 °C), puis vers t = 3 700 s « Défaut suspecté F3 », puis vers t = 3 940 s
« Défaut confirmé F3 · Mauvaise condensation » avec la fiche de dépannage, HP ≈ 23 bar,
approche condenseur ≈ 22 °C. Captures : `docs/preuves/US-E2/smartphone_*.png` (Infinix
X6525D, Android 14, thème clair, 04/12/2026).

Par **SMS** (sans internet, SIM800L) : le firmware `real` envoie l'alerte au défaut confirmé puis
appelle si elle n'est pas acquittée (US-D1) ; à vérifier sur site avec la carte SIM.

## 7. Démo 17 — alertes et interrogation par SMS, sans internet (US-D1, US-D3)

L'alerte à distance passe par le réseau GSM (SIM800L), jamais par internet :

```
Armoire -> ESP32 -> (UART) -> SIM800L ~~ réseau GSM ~~> téléphone du contact (même basique)
```

Sur PC, le banc fait tourner le **vrai** contrôleur, la **vraie** gestion des notifications et le
**vrai** pilote AT du modem ; seul le module SIM800L est simulé (numéros factices) :

```sh
python simulation/alertes/lancer_banc_alertes.py 3 600   # F3, appel si non acquitté après 600 s
```

**Attendu** (sortie archivée : `docs/preuves/US-D3/banc_alertes_F3.txt`) :

| t simulé | Événement |
|---|---|
| 3 300 s | le Technicien envoie « ETAT » : réponse `CF-01 ETAT NORMAL Tenc=-17.9C HP=18.1b BP=1.01b SH=8.1C SC=4.2C APP=12.1C U=218V CMP=OK` |
| 3 360 s | un numéro hors liste envoie « ETAT » : ignoré (aucune mesure ne fuit) |
| 3 940 s | F3 confirmé : SMS `CF-01 ALERTE F3 Mauvaise condensation. T=-12.8C. Nettoyer le condenseur…` au contact 1 |
| 4 060 s | l'Exploitant envoie « Etat » : `CF-01 ETAT CONFIRME F3 … HP=23.1b … APP=22.1C …` |
| 4 540 s | pas d'acquittement : appel au contact 1 (sonne 25 s puis `ATH`), SMS au contact 2 |
| 5 140 s | toujours rien : appel au contact 2, SMS au contact 3 |
| 5 260 s | l'Exploitant répond « OK » : acquitté, fin des appels et rappels |

Sur site, il reste à insérer une SIM réelle, renseigner les contacts (NVS, jamais dans le dépôt)
et chronométrer la réception du SMS (critère : ≤ 2 min après la confirmation).

## 8. Rapport et présentations

```sh
cd rapport
latexmk -pdf main.tex                       # rapport (PDF non versionné)
python outils/build_demos.py                # presentation_demonstrations.pptx (vidéos requises)
```

Les vidéos `rapport/videos/*.mp4` ne sont pas versionnées (volume) : elles se réenregistrent avec
OBS Studio par `rapport/outils/enregistrer_demos.py` (voir `.claude/skills/enregistrer-demos`).
Le mot de passe du WebSocket OBS est lu dans un fichier désigné par la variable
`OBS_WS_PASSWORD_FILE`, jamais dans le dépôt.

## Limites à garder en tête

Ces démonstrations valident la chaîne logicielle en simulation. Les signatures de défaut du
générateur ont été choisies avec la même connaissance experte que la matrice : les essais sur
l'armoire (F3, F5, F8, F9, F10 provoqués, 7 jours sains, délai des SMS) restent nécessaires
(chapitre 5, § « Discussion et limites »).
