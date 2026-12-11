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

Manche N0 à 390 px, processeur ralenti ×4 (CDP), observateur `longtask` : 2 tâches longues pendant le
chargement (68 ms et 215 ms), **aucune** après le chargement sur 53 s avec défilements et survols de la
figure. Figure fixe par défaut (« Animer la figure » proposé). La mesure de 5 min avec profil 4G lent prévue
au DoD n'a pas été faite : à refaire sur le téléphone Infinix.

## Restes à faire

- **Essai avec un vrai débutant** (DoD PRD‑8.12 n° 5) : non fait. Le parcours ci‑dessus est rejoué par
  l'assistant, il ne remplace pas un élève ; à faire avec `docs/relecture/questionnaires/eleve_jeu.pdf`.
- Fond décoratif (`_decor.html`) : un disque gris isolé à droite du haut de page sur bureau, sans gêne ; à
  revoir lors d'une prochaine passe.
- N1–N10 : même modèle de cartes d'organe (JD5), non vérifié visuellement ici.
