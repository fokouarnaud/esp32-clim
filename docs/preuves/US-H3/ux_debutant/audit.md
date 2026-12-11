# Audit du parcours débutant (G45, JD1) — 11/12/2026

Skill `design-taste-frontend`, mode « redesign, préserver ». Parcours rejoué avec Playwright MCP sur le
serveur local (compte d'essai local, base non versionnée), à 390 × 844 (clair et sombre), 360 × 740 et
1366 × 768.

**Lecture du besoin** : outil d'apprentissage pour élèves APC sur Android d'entrée de gamme, langage sobre
et rassurant (public « accessibilité d'abord »), CSS natif existant (`jeu.css`, variables, deux thèmes).
Réglages : variété 3, mouvement 2 (figure fixe par défaut), densité 4.

## Constats et corrections

| # | Écran | Constat | Correction | Preuve |
|---|-------|---------|------------|--------|
| 1 | Accueil 390 px | Les trois gestes en pastilles bordées avec emoji (👁 ✋ 🌡) ressemblent à des boutons qu'on ne peut pas appuyer ; emoji rendus différemment selon le téléphone ; ils passent sur deux lignes | Étapes numérotées 1 → 2 → 3 sur une ligne (taille fluide, flèche muette pour les lecteurs d'écran), sans emoji ni bordure | `01`/`02` avant, `03` après |
| 2 | Accueil | Trop de textes dans le haut de page : phrase + « jusqu'à 3 étoiles » + deux boutons + note longue sur le compte | Une phrase courte, un bouton principal « Jouer », une note d'une ligne ; « Se connecter » retiré (déjà dans l'en‑tête) | `03`, `11` |
| 3 | Accueil 1366 px | La même vignette apparaît deux fois à l'écran (haut de page + première carte du catalogue) | Image du haut retirée : le catalogue remonte au‑dessus de la ligne de flottaison | `11` |
| 4 | N0, étape Regarder | Bouton « Regarder » et choix de constat au même poids visuel : on ne sait pas par quoi commencer | Bouton « Regarder / Toucher » en couleur d'accent ; choix en retrait (opacité 0,7) tant que l'organe n'est pas regardé ; filet entre deux organes | `05` |
| 5 | N0 | Observation et constat | Conformes : l'observation s'ouvre dans la carte, les choix juste dessous, la page ne bouge pas (NJ20) | `06`, `09` |
| 6 | N0, validation | Retour en haut de l'étape suivante avec la correction visible (US‑H3.36 CA4) | Conforme | `07` |
| 7 | N0 au téléphone | Figure haute qui repousse la tournée | Hauteur limitée à 42 vh sous 720 px | `04` |
| 8 | Carte | Une seule action « Commencer : Le cycle sain : Tsat, SH, SC (N0) », aide non ouverte d'office | Conforme | `10` |
| 9 | Thème sombre | Contrastes des cartes, boutons d'accent et pastille de température lisibles | Conforme | `08`, `09` |

## Fluidité (US‑H3.33 CA4, NJ18)

Manche N0 à 390 px, processeur ralenti ×4 (CDP), observateur `longtask` :

| Essai | Durée | Tâches longues après chargement | Remarque |
|-------|-------|---------------------------------|----------|
| 1 | 53 s, défilements et survols | aucune | chargement : 68 ms et 215 ms |
| 2 | 289 s, 15 gestes (≈ 5 min) | **une, 209 ms** | juste au‑dessus du budget de 200 ms ; aucun gel (un gel se compte en secondes) |

Le profil « 4G lente » (CDP, 562 ms de latence) n'a pas d'effet mesurable ici : le service worker hors ligne
(US‑H3.31) sert la page depuis son cache. Le budget réseau reste à mesurer sur le téléphone Infinix, cache vidé.

### Animation laissée tournante (question de l'utilisateur, 11/12/2026)

Déjà en place (G20) : pause hors écran (`IntersectionObserver`), onglet caché, pendant un défilement ou un doigt
posé, animations réduites ; horloge unique à ~12 pas/s ; listes mises en cache, aucune allocation par pas ;
gouverneur qui fige la figure sous 40 images/s. Ajouté :

- **gouverneur aussi après « Animer la figure »** : il était désactivé par le choix manuel, c'était le cas qui
  pouvait figer un téléphone lent ; message « ce téléphone ne la suit pas » ;
- **arrêt après 60 s de temps animé** (`regles_jeu.json`, `figure.duree_max_animation_s`), pauses non comptées ;
- **reprise à la même phase** : horloge propre à l'animation (vérifié : 3,5 s hors écran à −1,02, reprise à −1,02) ;
- **à l'arrêt, styles posés libérés et listes vidées** (`liberer()`).

## Essai débutant simulé (rejoué par l'assistant, ce n'est pas un élève)

Parcours aveugle à 390 px : accueil → « Jouer » visible sans défiler → N0 en 10 s jusqu'à l'étape Calculer.

| Étape | Constat | Suite |
|-------|---------|-------|
| Regarder, Toucher | Observation et constat dans la même carte, aucun aller‑retour | conforme |
| **Mesurer** | Revenait à l'ancien modèle : « onglet Mesures » au‑dessus, puis un bouton « Mes mesures sont faites » qu'un débutant appuie sans rien mesurer | **corrigé** : une carte par instrument, « Mesurer » affiche la valeur et l'instrument dessiné dans la carte, panneau caché (N0 à N10) ; captures `16`, `17` |
| Calculer | Appli P/T et 4 saisies : c'est la compétence évaluée | aide « Bulle » reformulée dans le sens du condenseur (la dernière bulle se condense) |
| Inscription | Le mail de confirmation part souvent en spam | avertissement avant l'envoi, marche à suivre (dossier Spam, objet du mail, « Non‑spam ») et message clair à la connexion d'un compte non activé, sans échec compté ; captures `13` à `15` |

## Restes à faire

- **Essai avec un vrai débutant** (DoD PRD‑8.12 n° 5) : **non fait**, l'assistant ne peut pas le remplacer ; à faire
  avec `docs/relecture/questionnaires/eleve_jeu.pdf`.
- Tâche longue de 209 ms : à profiler sur le téléphone.
- Paires (P1–P5) et examen (EX) : hors de ce lot (G45, hors‑scope) ; ils profitent du correctif de la figure,
  pas des cartes d'organe.
- Fond décoratif (`_decor.html`) : disque gris isolé à droite du haut de page sur bureau.
