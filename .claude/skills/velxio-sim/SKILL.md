---
name: velxio-sim
description: Simule le firmware CF-DDF (coeur ddf_core + main_sim) dans Velxio en local - prépare le paquet d'un scénario NORMAL/F1..F10, l'importe dans http://localhost:3080/editor avec Playwright MCP, compile, lance et relève la sortie série et les voyants. À utiliser pour « simuler », « lancer Velxio », « rejouer le scénario Fx » ou produire les preuves US-G1/US-G2.
---

# Simulation Velxio du firmware CF-DDF

Contexte : Velxio tourne dans le conteneur `velxio` (`C:\Docker\velxio\docker-compose.yml`, port 3080).
Ne jamais supprimer le volume `velxio_velxio_cache` (pas de `down -v`). Pour tout arrêter : `/velxio-stop`.

## 1. Démarrer l'environnement
```powershell
docker desktop start
docker compose -f C:\Docker\velxio\docker-compose.yml up -d
```
Au démarrage, le conteneur réinstalle des cœurs Arduino : attendre que `http://localhost:3080/` réponde 200
(boucle `curl` en arrière-plan, plusieurs minutes possibles).

## 2. Préparer le paquet du scénario
```sh
python simulation/preparer_velxio.py <n>   # 0 = NORMAL, 1..10 = F1..F10
```
Produit `simulation/velxio/cf-ddf-scenario<n>.zip` : `sketch.ino` (main_sim), les `.h/.cpp` de `ddf_core`
à plat (seuls les `#include "ddf/x.h"` deviennent `"x.h"`) et `diagram.json` (carte `board-velxio-esp32-devkit-c-v4` = ESP32-DevKitC V4 du projet,
voyant ALARME sur GPIO2, voyant RELAIS sur GPIO26). Ne pas fusionner en un seul fichier : des fonctions
internes de même nom existent dans plusieurs `.cpp`.

## 3. Importer et lancer (Playwright MCP)
1. `browser_navigate` http://localhost:3080/editor ; fermer les dialogues (« Got it », « Cancel »).
2. Menu `File` → `Open project…` → `browser_file_upload` du `.zip` → bouton `Load`.
3. Bouton `Run` (compile ESP-IDF dans le conteneur ; 1re fois plusieurs minutes, suivre `docker logs velxio`
   jusqu'à « QEMU started »), puis ouvrir le moniteur série.
4. Attendre dans le texte de la page : `Apprentissage 24 h : reference apprise`, puis
   `etat=CONFIRME defaut=F<n>` (≈ t = 3900–4000 s simulées, soit ~40 s réelles après le démarrage).
5. Capture d'écran → `docs/preuves/US-G1/` ; bouton `Stop` à la fin.

## Mode capteurs câblés (`python simulation/preparer_velxio.py capteurs`)
- Après `Load`, déclarer les bibliothèques dans le Library Manager (Velxio n'installe pas
  `libraries.txt`) : Adafruit GFX Library, Adafruit Unified Sensor, Adafruit SSD1306,
  DHT sensor library, Adafruit BusIO (script : `.playwright-mcp/libs.js`).
- Pour modifier un fichier sans perdre les bibliothèques : `monaco.editor.getEditors()[0].getModel().setValue(...)`.
- Carte : type `board-velxio-esp32-devkit-c-v4` (forme Velxio `board-velxio-<carte>`) ; masses `esp:GND.1/2/3`
  (pas `GND`), GPIO36 = `VP`. Potentiomètre : `value` 0–1023 (DOM `wokwi-potentiometer`).
- Défaut provoqué : potentiomètre HP à 672 -> HP ≈ 30 bar -> voyant RELAIS (sûreté HP_MAX).
  (pont 0,545 : au-delà de ~760 la tension dépasse 4,6 V et la voie passe en « court-circuit » -> F10).

## Résultats attendus
- NORMAL : aucun `CONFIRME` ; F1..F10 : `CONFIRME` de la bonne classe ≤ 900 s après t = 3600 s.
- Seul F9 (175 V < 180 V) allume le voyant RELAIS (`relais=COUPE`), par la sûreté U_MIN.
