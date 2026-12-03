# CF-DDF — détection et diagnostic de défauts d'une armoire frigorifique négative par ESP32

Projet de formation, spécialité Froid et climatisation, CFP « La Vocation » (Odza, Yaoundé),
année 2026‑2027. Encadreur : M. Junior. Étudiants : Fokou Arnaud, Naoussi Leonel.

Cible : armoire inox, groupe Electrolux MR22T, R404A, environ −18 °C, détente par capillaire,
dégivrage électrique. Un ESP32 mesure températures, pressions, courants et tension, calcule
surchauffe et sous-refroidissement, reconnaît le défaut probable parmi F1 à F10, alerte sans
internet (SMS, buzzer, OLED, page web locale) et ne coupe le compresseur que sur haute pression,
surintensité ou sous-tension sévère.

## Essayer tout de suite

- **Simulation en ligne (banc de capteurs)** : <https://velxio.dev/fokouarnaud/esp32clim/>
  — cliquer sur **Run**, ouvrir **Serial**, puis tourner le potentiomètre HP au-delà de 26 bar :
  les voyants RELAIS, BUZZER et ALARME s'allument (coupure de sûreté `HP_MAX`).
- **Reproduire toutes les démonstrations et les résultats du rapport** :
  [`docs/reproduire_demos.md`](docs/reproduire_demos.md).

```sh
git clone https://github.com/fokouarnaud/esp32-clim.git && cd esp32-clim
cd firmware && pio test -e native && cd ..          # 345 tests unitaires
python simulation/campagne/lancer_campagne.py        # 200/200 défauts bien classés, 0 fausse alarme
```

## Tester le tableau de bord sur smartphone

Sur l'armoire, l'ESP32 crée son propre WiFi « CF-DDF » (WPA2) et sert le tableau de bord, sans
application ni internet, à portée du WiFi (quelques dizaines de mètres ; au-delà, ce sont les SMS).

**1. Sans matériel : banc sur PC** (vrai contrôleur du firmware, même page, défaut F3 rejoué)

```sh
python simulation/tableau_web/serveur_banc.py 3 3500 1.0
```

- navigateur du PC : <http://localhost:8080> ;
- smartphone sur le **même WiFi que le PC** : `http://<adresse IP du PC>:8080` (`ipconfig` donne
  l'adresse ; autoriser Python dans le pare-feu Windows si la page ne répond pas) ;
- smartphone Android en USB (débogage USB) : `adb reverse tcp:8080 tcp:8080`, puis
  <http://localhost:8080> dans Chrome.

Attendu : « En direct », puis « Défaut suspecté F3 », puis « Défaut confirmé F3 » avec la fiche
« Que faire ? ». Le banc ne reproduit ni le point d'accès ni le portail captif.

**2. Avec un ESP32 : point d'accès, portail captif et étiquette QR**

```sh
cp firmware/include/secrets.example.h firmware/include/secrets.h   # puis y mettre un vrai mot de passe
cd firmware && pio run -e real -t upload && cd ..
python docs/etiquette/gen_etiquette.py        # étiquette QR (non versionnée) dans docs/etiquette/_build/
```

1. Scanner le QR « WiFi » de l'étiquette (ou rejoindre « CF-DDF » avec le mot de passe).
2. Le téléphone propose « Se connecter au réseau » : le tableau de bord s'ouvre seul.
3. Sinon, second QR ou `http://192.168.4.1` ; `http://cf-ddf.local` marche sur les appareils qui
   résolvent les noms mDNS (PC, iPhone, Android 12 et plus), sans garantie avant Android 12.
   Essai réel du 03/12/2026 (ESP32 sans capteurs, Android 14) : les trois accès marchent
   ([preuves](docs/preuves/US-E1/)).

Sans capteurs branchés, les sondes absentes s'affichent « invalide » (jamais 0) et les entrées
analogiques en l'air donnent des valeurs sans signification : c'est attendu, seul l'accès à la page
est testé ici.
**velxio.dev** n'émule pas le point d'accès (l'ESP32 y rejoint seulement un réseau virtuel) : il ne
sert pas à ce test.

## Résultats en simulation (chapitre 5 du rapport)

| Critère | Cible | Simulation |
|---|---|---|
| Bon classement des défauts | ≥ 80 % | 100 % (200/200) |
| Délai de détection | ≤ 15 min | 290 à 380 s (≤ 550 s avec rampe lente) |
| Fausses alarmes en fonctionnement sain | ≤ 1 / semaine | 0 sur 140 jours |
| Coupure seulement sur défaut grave | HP, I, U | seul F9 (`U_MIN`) |

Les essais sur l'armoire réelle restent à réaliser.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `firmware/` | PlatformIO : cœur `lib/ddf_core` (C++14, testé sur PC), envs `native`, `sim`, `sim_capteurs`, `real` |
| `simulation/` | campagne native, paquets velxio.dev (`preparer_velxio.py`), banc du tableau de bord smartphone (`tableau_web/`), banc des alertes SMS (`alertes/`), résultats CSV |
| `rapport/` | rapport LaTeX, article de revue, présentations, outils de génération |
| `docs/` | conception, schémas TikZ, preuves par User Story, index des démos (`demos.md`) |

Cahier des charges, User Stories et Definition of Done : [`AGENTS.md`](AGENTS.md).
Aucun identifiant ni mot de passe n'est versionné (`secrets.h` est ignoré par git).
