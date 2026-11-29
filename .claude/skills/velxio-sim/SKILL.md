---
name: velxio-sim
description: Simule le firmware CF-DDF dans velxio.dev (éditeur en ligne, offre gratuite) avec Playwright MCP - prépare le paquet d'un scénario NORMAL/F1..F10 ou du banc « capteurs » (5 vraies DS18B20, DHT22, potentiomètres HP/BP, ILS, opto, voyants, OLED), l'importe, compile, lance et relève la sortie série. À utiliser pour « simuler », « lancer Velxio », « rejouer le scénario Fx » ou produire les preuves US-G1/US-G2/US-G3.
---

# Simulation velxio.dev du firmware CF-DDF

Depuis le 29/11/2026 : **velxio.dev en ligne** (la version Docker locale n'a pas le DS18B20, réservé
à l'éditeur en ligne ; conteneur et image supprimés, volume `velxio_velxio_cache` conservé).
Offre gratuite : projets **publics** (aucun secret dans le dépôt : `secrets.h`, `sondes.h` ignorés).

## 1. Connexion (par l'utilisateur)
- `browser_navigate` https://velxio.dev/editor ; si « Sign in » est affiché, demander à l'utilisateur
  de se connecter lui-même dans la fenêtre pilotée (Google). Ne jamais saisir d'identifiant.

## 2. Préparer le paquet
```sh
python simulation/preparer_velxio.py <n>        # 0 = NORMAL, 1..10 = F1..F10 (env sim)
python simulation/preparer_velxio.py capteurs   # banc à composants achetables (env sim_capteurs)
```
Carte `board-velxio-esp32-devkit-c-v4` (masses `esp:GND.1/2/3`, GPIO36 = `VP`, GPIO39 = `VN`).
DS18B20 : type `pro-ds18b20` (broches GND / VCC / DQ, propriété `temperature` en °C), 5 sondes sur
GPIO13 avec tirage 4,7 kΩ.

## 3. Importer, compiler, lancer (Playwright MCP)
1. `File` (bouton exact « File ») → menu « Open project… » → `browser_file_upload` du `.zip` → `Load`.
2. Bibliothèques (Velxio n'installe pas `libraries.txt`) : `.playwright-mcp/libs.js`
   (relancer s'il en manque une).
3. Bouton `Run` : compilation ESP-IDF sur le serveur (~3 min la première fois), puis moniteur série.

## Résultats attendus
- Banc capteurs : `DS18B20 trouvees : 5`, `Sondes identifiees par leur temperature`, puis après
  l'inhibition (300 s) `etat=AUCUN` avec T_REF 87,1 / T_LIQ 37,7 / T_EVI -28,8 / T_ASP -22,1 /
  T_AMB -18,2 °C, HP 18,1 bar, BP 1,0 bar, SH ≈ 7,8 K.
  Le simulateur attribue lui-même les adresses ROM : le firmware de simulation range les sondes par
  température (`affecterParTemperature`) ; sur l'armoire, `include/sondes.h` fixe les adresses.
- Défaut provoqué : potentiomètre HP vers 672 → HP ≈ 30 bar → voyant RELAIS (sûreté HP_MAX) ;
  interrupteur porte → `porte=1`.
- Scénarios : NORMAL sans `CONFIRME` ; F1..F10 `CONFIRME` de la bonne classe ≤ 900 s après t = 3600 s ;
  seul F9 allume le voyant RELAIS (U_MIN).
