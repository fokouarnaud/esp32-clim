---
name: critique-ux-niveau
description: Critique UX/UI et pédagogique d'un niveau du jeu de dépannage jeu_web (N0 à N10, P1 à P5, EX) - parcours d'un élève débutant au téléphone (390 px, clair et sombre) avec Playwright MCP sur le serveur local, test de la réponse « à l'aveugle », contrôle physique contre la matrice firmware, textes FR/EN, accessibilité, puis rapport de constats classés et décision à consigner (ligne G du registre). À utiliser pour « critique le niveau Nx », « parcours UX de P2 », « est-ce que l'élève comprend / apprend en EX », ou avant de modifier les règles d'un niveau.
---

# Critique UX/UI d'un niveau du jeu (US-H3)

Méthode issue de l'audit de N0 du 05/12/2026 (décision G22). Ce jeu **évalue des compétences** de
technicien frigoriste : un niveau est raté s'il se gagne sans la compétence qu'il prétend mesurer, ou
s'il livre la réponse (formule, valeur calculée, symptôme) avant que l'élève l'ait produite.

Contraintes du projet, toujours en vigueur :
- Ne rien coder pendant la critique. Une règle de niveau qui change se consigne d'abord dans `AGENTS.md`
  (nouvelle ligne G du registre « jeu de dépannage »), ensuite seulement on code, en TDD.
- La matrice firmware fait foi : un écart entre le jeu et la physique se **signale**, on ne modifie jamais
  `matrice.cpp` pour le jeu. Les indices terrain restent « à valider par l'encadreur ».
- Aucun identifiant dans les fichiers ou les messages ; comptes de test **locaux** uniquement. Ne pas
  jouer de manches sur le site en ligne avec le compte de l'utilisateur.
- Français dans le rapport ; une seule unité de température : °C (écarts compris).

## 1. Préparer

1. Serveur local : `cd jeu_web && .venv/Scripts/python manage.py runserver 127.0.0.1:8765` (en arrière-plan),
   `migrate` au préalable. Vérifier `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8765/` → 200.
2. Compte local neuf, créé par le shell Django (jamais écrit dans un fichier du dépôt), par exemple
   `critique_<niveau>`. Pour ouvrir un niveau verrouillé, créer en base les `ResultatNiveau` prérequis
   (2 étoiles) plutôt que de jouer les niveaux précédents.
3. Lire ce que le niveau doit enseigner : `NIVEAUX` dans `jeu_web/enquetes/logique/modele.py`
   (type, `cas_possibles`, prérequis), PRD-8 et le registre G d'`AGENTS.md`, la fiche du cas dans
   `jeu_web/donnees/fiches.json`, les symptômes dans `catalogue.json`.

## 2. Parcours de l'élève (Playwright MCP)

Fenêtre 390 × 844, `emulateMedia({ colorScheme: 'light' })` puis `'dark'`. Captures pleine page dans
`.playwright-mcp/` (seul dossier où Playwright écrit), nommées `<niveau>-<etape>-<theme>.png`, et
**lire chaque capture**. Étapes : carte → entrée dans le niveau → première vue de la manche → chaque famille
d'indice ouverte une fois → réponse → résultat et fiche. Recommencer en anglais (sélecteur EN).

Pour chaque écran, répondre par écrit, en se mettant à la place d'un élève APC qui découvre :

| Question | Ce qu'on regarde |
|---|---|
| **Comprend-il le but ?** | La consigne dit-elle quoi trouver, comment on est noté, quand s'arrêter ? |
| **Sait-il manipuler ?** | Où cliquer, ce que coûte un indice, comment répondre ; cibles ≥ 44 px ; clavier ; rien de caché sous la figure au téléphone. |
| **Qu'apprend-il vraiment ?** | La compétence visée (lire une Tsat, croiser SH/SC, repérer la voie invalide, trancher une paire, gérer le temps) est-elle **exercée** ou **donnée toute faite** ? |
| **La physique est-elle juste ?** | Valeurs, tendances ↑/=/↓, teintes au toucher, givre, figure : conformes à la matrice et à la série ; écart à signaler, pas à corriger dans le firmware. |

## 3. Tests de robustesse de la notation

À faire avec le client de test Django (`pytest`, ou `manage.py shell`) plutôt qu'à la main :
- **Réponse à l'aveugle** : répondre sans ouvrir aucun indice, avec le cas le plus probable du niveau
  (le seul cas en N1–N10, NORMAL en EX). Combien d'étoiles ? Plus d'une étoile sans indice = le niveau ne
  mesure pas la compétence (défaut principal de l'ancien N0 : 3 ★ sans rien regarder).
- **Indices minimaux** : quel est le plus petit ensemble d'indices qui permet de trancher ? Est-il
  rentable dans le barème (`regles_jeu.json`) face à « tout ouvrir » ?
- **Mauvaise action, bon défaut** et **bon défaut, temps dépassé** : la note baisse-t-elle comme annoncé ?
- **Paires (P1–P5)** : l'indice qui tranche (fiche, bloc « Comment trancher ») est-il disponible, et
  distinct dans la série tirée (tendances différentes entre les deux cas) ? Tirer plusieurs graines.
- **EX** : NORMAL apparaît-il, l'ordre change-t-il, le chronomètre et la matrice de confusion sont-ils
  justes, l'export CSV respecte-t-il `date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s` ?
- **F10** dans le niveau : répondre F1–F9 sans avoir ouvert la voie invalide doit coûter toutes les étoiles.

## 4. Textes, langues, accessibilité

- Libellés du firmware affichés : accents, majuscules, termes du métier (manifold, Tsat, SH, SC) ; une
  coquille dans le C++ se signale (le catalogue est généré, pas retouché à la main).
- Aucune phrase française en anglais (et inversement) ; formats de nombres de la langue (virgule en FR).
- État jamais codé par la couleur seule (icône + texte) ; contraste ≥ 4,5:1 dans les deux thèmes ;
  `prefers-reduced-motion` respecté ; parcours complet au clavier (Tab, Entrée).
- Éléments inutiles ou nuisibles au niveau (graine, chronomètre, points) : les relever.

## 5. Rapport

Rédiger dans la réponse (pas de fichier sauf demande) :

1. **Verdict en trois lignes** : l'élève comprend-il le but, sait-il manipuler, qu'apprend-il.
2. **Constats classés** : `BLOQUANT` (le niveau se gagne sans la compétence, physique fausse, accessibilité
   cassée), `À CORRIGER` (confusion, texte, mise en page), `NOTE`. Chaque constat : écran, preuve
   (capture, valeur, résultat de test), effet sur l'élève.
3. **Proposition de refonte**, s'il y a lieu, sur le modèle de l'atelier N0 (G22) : ce que l'élève
   produit lui-même, d'où viennent les valeurs attendues (firmware, jamais un second modèle), tolérances
   dans `regles_jeu.json`, barème.
4. **Décision à consigner** : texte prêt pour une ligne G d'`AGENTS.md` si les règles du niveau changent,
   à valider par l'utilisateur avant tout code.
5. Ce qui n'a pas pu être vérifié (téléphone réel, relecture de l'encadreur) : le dire.

Pour la vérification sur le téléphone réel (adb + CDP), elle se fait **après** déploiement et sur
demande de l'utilisateur seulement.
