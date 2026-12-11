# Protocole d'essai avec les élèves — jeu de dépannage (US‑H3.22, DoD US‑H3 critère 7)

À conduire par l'encadreur, ou par les étudiants avec son accord. Objectif : chiffrer pour le Ch5 l'effet du jeu sur
la reconnaissance des pannes. Sans cet essai, US‑H3 n'est pas Done : le Ch5 doit alors le dire explicitement.

## Participants et éthique

- Au moins **5 élèves** APC Froid et climatisation, volontaires.
- Chaque élève crée son compte avec un **identifiant** et une adresse e‑mail ; aucun nom réel n'est saisi dans le jeu
  (G18, NJ7). La correspondance identifiant ↔ élève, si elle existe, reste sur papier chez l'encadreur.
- Aucun classement entre élèves n'est affiché ni publié (hors‑scope §3).

## Matériel

- Le site en ligne (`fokouelectronic.pythonanywhere.com`, déployé avec les migrations à jour) ou un poste local.
- Un smartphone ou un poste par élève ; réseau nécessaire pour jouer (le mode hors ligne ne fait que relire).

## Déroulé (deux séances)

| Étape | Durée | Ce que fait l'élève | Ce qui est enregistré |
|-------|-------|---------------------|-----------------------|
| 1. Pré‑test | ≈ 15 min | Carte du jeu → « Pré‑test » : `nb_manches_test` manches tirées (6, `regles_jeu.json`) | Score %, bonnes réponses, durée (SQLite) |
| 2. Entraînement | 2 × 45 min | N0 → N10, paires P1–P5, révisions « À revoir aujourd'hui » ; jeux P/T éclair et Électricité au choix | Étoiles, manches, révisions |
| 3. Post‑test | ≈ 15 min | « Post‑test », même format que le pré‑test | Score %, bonnes réponses, durée |
| 4. Examen (facultatif) | ≈ 20 min | Examen chronométré (11 cas, NORMAL compris) | Matrice de confusion, export CSV |

Laisser au moins **un jour** entre l'entraînement et le post‑test (révision espacée, US‑H3.21).

## Collecte

- Chaque élève télécharge son fichier `tests.csv` (lien sous la carte) : `date;profil;type;score_pct;bonnes;total;duree_s`.
  Le suivi par le formateur (US‑H3.14) n'existant pas encore, les fichiers sont remis à l'encadreur (clé USB ou e‑mail).
- Après chaque séance, chaque élève remplit le questionnaire d'avis `questionnaires/eleve_jeu.pdf` (identifiant
  seulement, jamais le nom) ; dépouillement et score SUS : `questionnaires/README.md` (PRD‑9, G45).
- Si l'examen est joué : export CSV du bilan (`date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s`).

## Ce qui va au Ch5

1. Nombre d'élèves, dates des séances, durée d'entraînement réelle.
2. Score moyen et médian au pré‑test et au post‑test ; gain (points de %) par élève ; nombre d'élèves en progrès.
3. Matrice de confusion de l'examen : paires encore confondues (F1/F6, F4/F5, F2/F3…).
4. Avis des élèves (3 questions ouvertes : ce qui aide, ce qui gêne, ce qui manque) et de l'encadreur.
5. **Limites** : petit effectif, pas de groupe témoin, même jeu de cas au pré‑test et au post‑test, effet
   d'apprentissage du test lui‑même, contenus pas encore tous relus au moment de l'essai (le dire si c'est le cas).
