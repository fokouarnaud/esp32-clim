---
name: enregistrer-demos
description: Enregistre avec OBS Studio des vidéos d'écran des démonstrations CF-DDF (tests unitaires, campagne de simulation, scénarios velxio.dev, plus tard essais sur site) et les classe dans une présentation PowerPoint pour la soutenance. À utiliser pour « faire des vidéos », « filmer les tests », « enregistrer l'écran avec OBS » ou mettre à jour les démonstrations.
---

# Enregistrer les démonstrations CF-DDF avec OBS Studio

## 0. Prérequis (une fois)
- OBS Studio ≥ 30 (WebSocket 5 intégré), ffmpeg, `python -m pip install --user obsws-python python-pptx`.
- Serveur WebSocket : `%APPDATA%\obs-studio\plugin_config\obs-websocket\config.json`
  (`server_enabled: true`, port 4455, mot de passe). Modifier **OBS fermé**. Le mot de passe reste
  hors du dépôt : fichier pointé par `OBS_WS_PASSWORD_FILE` (ou variable `OBS_WS_PASSWORD`).
- Fermer OBS par `CloseMainWindow()` ; s'il est réduit dans la zone de notification et ne répond pas,
  un arrêt forcé déclenche au redémarrage la boîte « Détection d'un crash » : choisir
  **Démarrer en mode normal** (le mode sans échec désactive le WebSocket).
- Lancer OBS : `obs64.exe --minimize-to-tray --disable-shutdown-check` (répertoire de travail = `bin\64bit`).

## 1. Préparer
```powershell
$env:OBS_WS_PASSWORD_FILE = "<fichier du mot de passe, hors dépôt>"
python rapport/outils/enregistrer_demos.py preparer   # bandeau de titre, micro et son coupés
```
Vérifier le cadrage par une capture de la scène (`get_source_screenshot`) avant de filmer.

## 2. Filmer
- Démarrer : `python rapport/outils/enregistrer_demos.py debut <NN_nom> "<titre du bandeau>"`
- Arrêter : `python rapport/outils/enregistrer_demos.py fin <NN_nom>` → `rapport/videos/<NN_nom>.mp4`
- Console (tests, campagne) : `rapport/outils/demos/demo_console.ps1 -Demo tests|campagne -Fin <témoin>`
  dans une fenêtre `powershell -WindowStyle Maximized` lancée par `Start-Process -PassThru`, puis
  **`rapport/outils/demos/premier_plan.ps1 -ProcId <id>` AVANT `debut`** (sinon la console s'ouvre
  derrière VS Code et OBS filme l'éditeur) ; attendre le fichier témoin puis `fin`. Toujours
  contrôler une image extraite (`ffmpeg -ss <t> -frames:v 1`) avant de valider une prise.
  Script en UTF-8 **avec BOM** (PowerShell 5.1) et couleurs PlatformIO désactivées (console classique).
- velxio.dev : skill `velxio-sim`. Navigateur Playwright au premier plan et maximisé (un seul onglet,
  `browser_resize 1366x630`, thème clair). Hors film : `.playwright-mcp/prep_velxio_<n>.js` (import du
  `.vlx` + compilation) puis `.playwright-mcp/cadrer_velxio.js` deux fois (banc entier au-dessus d'un
  moniteur série de ~5 lignes) ; contrôler le cadrage par `get_source_screenshot`. Filmé : `debut`,
  `.playwright-mcp/demo_velxio_<n>.js` (`Run`, attente de `CONFIRME` + 10 s, ou t ≥ 1500 s pour
  NORMAL), `fin`.

## 3. Classer pour la soutenance
```powershell
python rapport/outils/build_demos.py
```
→ `rapport/presentation_demonstrations.pptx` (une diapositive par vidéo intégrée, vignette au moment du
résultat, « à observer » / « résultat attendu ») et `docs/demos.md` (index versionné). Contrôler avec
les scripts du skill `thesis-defense-pptx` (export PNG, `inspect_pptx_overflow.ps1`). Les vidéos et la
présentation qui les embarque sont ignorées par git (volumineuses, régénérables).

## Ordre actuel
01 tests unitaires (avec l'arborescence du cœur par couche) · 02 campagne de simulation · 03 NORMAL ·
04–13 F1 à F10 sur velxio.dev · 14 tests de sûreté · 15 banc de capteurs (coupure HP) ·
16 tableau de bord smartphone (banc `serveur_banc.py` + adb) · 17 alertes SMS (mode console `alertes`).
Arrêter l'enregistrement AVANT que la console ne se ferme, sinon couper la fin (`ffmpeg -t … -c copy`).
Après une modification du code, refaire 01, 02 et 14 ; les vidéos velxio ne sont à refaire que si
le contenu des projets `simulation/velxio/*.vlx` change (firmware, banc ou bibliothèques).
À ajouter après la mise en service : essais provoqués sur l'armoire (F3, F5, F8, F9, F10).
