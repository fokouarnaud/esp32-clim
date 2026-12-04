---
name: velxio-sim
description: Simule le firmware CF-DDF dans velxio.dev (éditeur en ligne, offre gratuite) avec Playwright MCP - génère le projet .vlx du banc complet (scénario NORMAL/F1..F10 rejoué ou banc « capteurs » en direct), l'importe, compile, lance et relève la sortie série. À utiliser pour « simuler », « lancer Velxio », « rejouer le scénario Fx » ou produire les preuves US-G1/US-G2/US-G3.
---

# Simulation velxio.dev du firmware CF-DDF

Depuis le 29/11/2026 : **velxio.dev en ligne** (la version Docker locale n'a pas le DS18B20 ;
conteneur et image supprimés, volume `velxio_velxio_cache` conservé). Offre gratuite : projets
**publics** (aucun secret : `secrets.h`, `sondes.h` ignorés, seul `secrets.example.h` est copié).

## 1. Connexion (par l'utilisateur)
`browser_navigate` https://velxio.dev/editor ; si « Sign in » est affiché, demander à l'utilisateur
de se connecter lui-même dans la fenêtre pilotée. Ne jamais saisir d'identifiant.

## 2. Générer les projets
```sh
cd firmware && pio run -e velxio && cd ..        # obligatoire : fournit AsyncTCP / ESPAsyncWebServer
python simulation/preparer_velxio.py tout        # 12 projets simulation/velxio/*.vlx (ignorés par git)
python simulation/preparer_velxio.py capteurs    # banc en direct (capteurs du banc -> DDF)
python simulation/preparer_velxio.py <n>         # même banc, scénario rejoué (0 = NORMAL, 1..10 = F1..F10)
```
- Un seul banc et un seul firmware : `src/main_real.cpp` (celui de l'armoire) compilé avec
  `CF_DDF_VELXIO`. Composants et rôle : tableau « Banc velxio.dev » du `README.md`.
- velxio.dev compile en arduino-esp32 3.x et ne lit que `boards[].libraries` (pas `libraries.json`,
  versions ignorées). AsyncTCP et ESPAsyncWebServer sont donc **copiées dans le projet** depuis
  `firmware/.pio/libdeps/` avec deux retouches (`RETOUCHES` du générateur : ligne ESP8266
  `<../src/Hash.h>` refusée par le serveur, HTTP 400 ; watchdog AsyncTCP désactivé car velxio.dev
  ne démarre pas le watchdog de tâches). Si une retouche obligatoire ne s'applique plus après une
  mise à jour de bibliothèque, le générateur s'arrête avec un message explicite.
- Le générateur vérifie : aucun chevauchement de composants, aucun fil sur un composant, aucune
  superposition d'étiquettes.

## 3. Importer, compiler, lancer (Playwright MCP)
1. `browser_resize` 1366x630, un seul onglet, fenêtre au premier plan.
2. `.playwright-mcp/prep_velxio_<n>.js` (ou `prep_velxio_capteurs.js`) par `browser_run_code_unsafe` :
   Stop si besoin, import du `.vlx` par `input[type=file][accept*=".vlx"]` (le sélecteur du menu
   File est intercepté par Playwright MCP), `Compile`, attente de « Compilation successful »
   (échec = `error:` / `build stopped` ; ne pas chercher « Error » : c'est le nom d'un onglet).
3. `.playwright-mcp/cadrer_velxio.js` **deux fois** (la vue s'anime après l'import) : moniteur série
   réduit à ~5 lignes, banc entier visible (cadrage mesuré sur les fils `.wire-layer path`).
4. `.playwright-mcp/demo_velxio_<n>.js` : `Run`, lecture des lignes `t=…s`, retour à `CONFIRME`
   (+10 s) ou, pour NORMAL, à t ≥ 1500 s sans alarme.

## Résultats attendus (04/12/2026)
- Démarrage : `DS18B20 trouvees : 5`, WiFi `Velxio-GUEST` connecté (IP 10.13.37.42), serveur web
  démarré. La page web du simulateur n'est pas consultable : la passerelle IoT de velxio.dev est
  payante (HTTP 402) ; le WiFi est testé sur l'ESP32 réel (README, « Essais WiFi »).
- Scénarios : NORMAL sans `CONFIRME` ; F1..F10 `CONFIRME` de la bonne classe (≈ 3900–3970 s,
  défaut injecté à 3600 s) ; seul F9 passe `relais=COUPE` (U_MIN).
- Banc capteurs : après l'inhibition (300 s) `etat=AUCUN`, T_REF 87,1 / T_LIQ 37,7 / T_EVI -28,8 /
  T_ASP -22,1 / T_AMB -18,2 °C, HP ≈ 18,1 bar, BP ≈ 1,0 bar. Potentiomètre HP au-delà de 26 bar →
  `relais=COUPE` (HP_MAX), OLED `COUPURE HP HAUTE` + `Nettoyer condenseur` (fiche de sûreté), buzzer et voyant ; le ramener → `relais=OK`,
  buzzer muet (le buzzer de velxio.dev est passif : le firmware `CF_DDF_VELXIO` le pilote par
  `tone()`/`noTone()`, un simple niveau bas ne l'arrête pas). 3 coupures en 1 h (fréquent en temps
  accéléré) → `relais=COUPE_VERROUILLE` : taper `REARMER` dans le champ « Send » du moniteur série
  (`SILENCE` coupe le buzzer 30 min). Le panneau SIM800L de velxio.dev n'envoie qu'un SMS de test fixe (pas d'acquittement
  « OK » possible). Interrupteur « porte » en position 1 → `porte=1` (ILS lu en tension sur GPIO39) ;
  interrupteur « dégivrage » en position 1 → `degiv=1`. La ligne série affiche `porte=` et `degiv=`
  (-999 = invalide). velxio.dev ne simule pas une entrée en l'air : le test « opto retiré » (tirages
  internes) est désactivé dans l'env `velxio` et couvert par les tests unitaires et la carte réelle.
