# Firmware CF-DDF — architecture

```
firmware/
├── platformio.ini            envs native (tests PC), sim, sim_capteurs (Velxio), real (armoire)
├── include/                  secrets.h, sondes.h (ignorés par git ; modèles *.example.h)
├── src/                      points d'entrée Arduino, un par env, + adaptateurs matériels
│   ├── main_real.cpp         armoire : pilotes réels, web, SMS, microSD
│   ├── main_sim.cpp          Velxio : scénario rejoué (NORMAL, F1..F10)
│   ├── main_sim_capteurs.cpp Velxio : banc de capteurs (DS18B20, DHT22, potentiomètres)
│   └── hal_real/adaptateurs.h  implémente ddf/hal/bus.h avec SPI, Wire, Serial2, analogRead
├── lib/ddf_core/src/ddf/     cœur métier en C++14 pur, SANS Arduino, testé sur PC
│   ├── controleur.*          orchestration d'un cycle : mesures → grandeurs → diagnostic → sûreté → journal
│   ├── hal/                  interfaces matérielles abstraites (bus SPI, I2C, UART, ADC, GPIO)
│   ├── modele/               vocabulaire PRD-4, thermodynamique (tables de saturation), paramètres, NVS
│   ├── acquisition/          conversions capteurs, DS18B20, tout-ou-rien, sources de mesures (scénario, capteurs, hybride)
│   ├── diagnostic/           référence saine, matrice symptômes → défauts, persistance, fiches de dépannage
│   ├── surete/               coupure HP / I / U, anti-court-cycle, verrouillage, relais fail-safe, journal de sûreté
│   ├── alertes/              SMS et appels (SIM800L), buzzer / voyant / OLED, signes de vie
│   ├── journal/              CSV PRD-4, historique, export, tampon et surveillance microSD
│   └── web/                  page du smartphone, routes HTTP, authentification, audit, JSON d'état, réseau AP/STA
├── test/test_<module>/       tests Unity (pio test -e native), un dossier par module
└── outils/verifier_ddf_identique.sh   preuve que ddf/ est identique entre sim et real
```

## Règles

- **Le cœur ne dépend pas du matériel.** Tout `lib/ddf_core` compile sur PC (`-Wall -Wextra -Werror`) ;
  il ne connaît le matériel qu'à travers `ddf/hal/bus.h`. Seuls `src/` et `hal_real/` incluent Arduino.
- **Une seule source de mesures change d'un env à l'autre** (`acquisition/source_*`, `scenario`) :
  le diagnostic et la sûreté sont identiques au bit près (`sh outils/verifier_ddf_identique.sh`).
- **Includes depuis la racine du cœur** : `#include "ddf/diagnostic/matrice.h"`. Un seul espace
  de noms `ddf`. Les noms de fichiers restent uniques (Velxio aplatit le projet).
- **La sûreté ne dépend pas du diagnostic** : `surete/` ne lit que les mesures (HP, courant, tension).
- **Un module = un `.h` + un `.cpp` + un dossier de test** `test/test_<module>/`.

## Commandes

```sh
pio test -e native          # 326 tests (Windows : g++ de PlatformIO dans le PATH, voir ../docs/reproduire_demos.md)
pio run -e real             # firmware de l'armoire
pio run -e sim              # scénario pour Velxio (-DSCENARIO=n)
sh outils/verifier_ddf_identique.sh
```
