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
cd firmware && pio test -e native && cd ..          # 326 tests unitaires
python simulation/campagne/lancer_campagne.py        # 200/200 défauts bien classés, 0 fausse alarme
```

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
