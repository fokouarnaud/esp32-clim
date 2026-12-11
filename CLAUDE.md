# CLAUDE.md

@AGENTS.md

La section **GOALS** d'`AGENTS.md` (objectifs prioritaires, contraintes techniques, hors‑scope)
fait foi. Toute proposition qui sort du périmètre doit être signalée, pas implémentée.

## Travailler avec le PRD

- Toute tâche se rattache à une User Story (`US-xx`) du **PRD‑3** ; la citer dans le commit
  (ex. `feat(ddf): matrice symptômes F1-F10 (US-B2)`). Pas d'US → demander avant de coder.
- Respecter l'ordre des jalons **PRD‑6** : pas d'EPIC I/J (IA, cloud) tant que `v1.0.0` n'est pas Done.
- Les noms d'entités, d'attributs et de codes de voies du **PRD‑4** sont le vocabulaire imposé
  (structures C++, colonnes CSV, topics MQTT, tableaux du rapport). Ne pas en inventer d'autres.
- Le catalogue `Defaut` et la matrice `Symptome` ont **une seule source** (fichier de données
  partagé firmware + génération du tableau du rapport).
- Ne jamais déclarer une tâche terminée sans cocher la **Definition of Done (PRD‑7)** du niveau
  concerné et sans fournir la preuve (sortie `pio test`, capture Velxio, log, PDF compilé).
  Si un critère n'est pas vérifiable maintenant, le dire explicitement.
- Toute modification touchant la sûreté (EPIC C) : tests unitaires d'abord (skill
  `test-driven-development`), et rappeler que le câblage doit être validé par l'encadreur.

## Consignes propres à Claude Code

- Langue : français dans le code commenté, le rapport et les échanges.
- Ordre de travail : P1 (rapport v1 + firmware v1.0.0 + simulation Velxio) avant toute IA ou cloud.
- Rapport : partir de `tex_export_src/` (futur `rapport/`) avec le skill `latex-pdf-soutenance` ;
  remplacer les données « Plomberie sanitaire » de `config/infos.tex` ; ne pas versionner
  `.aux/.log/.pdf/.synctex.gz` etc.
- Simulation : **velxio.dev en ligne** (offre gratuite, compte de l'utilisateur, projets publics),
  pilotée par **Playwright MCP** avec le skill `velxio-sim`. Depuis le 29/11/2026 la version Docker
  locale est abandonnée (conteneur et image supprimés) : elle n'a pas le DS18B20, réservé à l'éditeur
  en ligne (`pro-ds18b20`, gratuit). L'utilisateur se connecte lui-même ; aucun identifiant ne
  transite par Claude. Le volume Docker `velxio_velxio_cache` est conservé (ne pas le supprimer).
- Composants : uniquement des pièces réelles et achetables (firmware comme simulation) ; pas de
  composant personnalisé de simulation sans équivalent commercial.
- Firmware : `pio run -e sim` / `pio run -e real` ; le moteur DDF ne dépend que de la HAL.
- Site de cours ESP32 : identifiants demandés en session, **jamais** écrits dans un fichier.
- Jeu de dépannage (US‑H3, **PRD‑8** et registre G1–G21 d'`AGENTS.md` ; citer `US-H3.x` dans les
  commits, DoD PRD‑8.7) : **on n'évolue plus que `jeu_web/`** (Django + SQLite + htmx, `pytest` en TDD,
  i18n `locale/en/` : `makemessages` puis `compilemessages`, tests `tests/test_i18n.py`), déployé sur
  PythonAnywhere (`fokouelectronic`) avec `jeu_web/deploy.sh` via Playwright MCP ; l'utilisateur se connecte
  lui‑même, la `SECRET_KEY` est générée sur le serveur (`.env`), jamais dans le dépôt. L'ancienne version
  statique `jeu/` et sa page GitHub Pages sont **supprimées** (05/12/2026, G21) ; `jeu_web/donnees/` est la
  source des données du jeu. **Ne jamais recopier** la matrice ni le
  catalogue : regénérer `jeu_web/donnees/catalogue.json` avec `jeu_web/outils/extraire_catalogue.py` après
  toute modification de `matrice.cpp`, `modele.cpp` ou `depannage.cpp`. La matrice firmware fait foi :
  on ne la modifie pas pour le jeu. Figures avec le skill `anatomy`. Les indices terrain restent
  « à valider par l'encadreur » tant qu'il ne les a pas relus. Le jeu ne passe jamais devant les US **M** de `v1.0.0`.
- Parcours débutant du jeu (G45) : auditer avec le skill `design-taste-frontend`, vérifier avec
  `critique-ux-niveau` (390 px, clair et sombre) ; **plus aucun gel** avant toute autre amélioration ;
  une étape par écran, constat dans la carte de l'organe ; tests `pytest` d'abord ; N0 puis N1–N10.
- Questionnaires d'évaluation (G45) : skill `questionnaire-enquete-word`, scripts copiés dans le scratchpad ;
  sources JSON + `.docx` + `.pdf` dans `docs/relecture/questionnaires/` ; quatre publics (élève, formateur,
  encadreur / technicien firmware en **simulation velxio.dev** puis **réel**, exploitant) ; aucun nom réel ni
  numéro de téléphone ; pas de formulaire en ligne.
- Git : travailler sur `develop` ; ne committer / taguer que sur demande explicite.
