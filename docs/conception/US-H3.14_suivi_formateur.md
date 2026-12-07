# US‑H3.14 Suivi par le formateur : dossier de validation

**Statut : en attente de la validation écrite de l'encadreur (M. Junior). Aucun code n'est écrit.**
PRD‑8.8, US‑H3.14, CA4 : « ne pas coder avant la validation de l'encadreur (rôle nouveau, données d'élèves) ».
DoD PRD‑8.8, point 6 : « validation écrite de l'encadreur avant tout code, puis test d'autorisation par groupe ».

Ce document décrit ce qui serait construit, à partir des données que le jeu enregistre déjà. L'encadreur
y répond aux questions de la section 6 et signe la section 8. Le code ne commence qu'ensuite, en TDD.

## 1. Besoin

> En tant que formateur, je veux voir la progression de mon groupe, afin de cibler les pannes mal comprises.

Le formateur fait jouer sa classe. Il veut savoir, sans regarder chaque téléphone :
- quels niveaux sont acquis (étoiles) et lesquels bloquent ;
- quelles pannes sont confondues à l'examen (F1 avec F6, F4 avec F5…) ;
- combien de temps les élèves y passent.

## 2. Ce que le formateur verrait (données déjà en base)

Le jeu enregistre déjà, par compte, tout ce qu'il faut. Rien de nouveau n'est collecté sur les élèves.

| Vue du formateur | Source en base (SQLite) | Détail affiché |
|------------------|-------------------------|----------------|
| Tableau du groupe | `ResultatNiveau` (meilleures_etoiles, tentatives, derniere_date) | Une ligne par élève (identifiant seulement), une colonne par niveau N0 à N10, P1 à P5, EX : étoiles 0 à 3 |
| Niveaux qui bloquent | `ResultatNiveau` | Par niveau : nombre d'élèves à moins de 2 étoiles (seuil de déblocage `etoiles_deblocage`) |
| Confusions de l'examen | `Examen`, `Manche` (defaut_choisi ; cas réel recalculé depuis la graine, comme aujourd'hui pour le bilan) | Matrice de confusion du **groupe** (cas réel en ligne, cas choisi en colonne), cumulée sur les examens terminés |
| Temps | `Manche.duree_s`, `Examen.debut` / `fin` | Temps médian par niveau et par examen |
| Interventions (US‑H3.11) | `Intervention`, `GesteJoue` | Taux de procédures complètes dans le bon ordre, par panne |
| Export | les mêmes données | CSV `;`, décimale `.` : `identifiant;niveau;etoiles;tentatives;derniere_date` et `identifiant;date;cas_reel;cas_choisi;action_ok;etoiles;duree_s` |

## 3. Ce que le formateur ne verrait jamais

- **Aucun nom réel** : seul l'identifiant choisi par l'élève (GOALS §3, NJ7).
- **Aucune adresse e‑mail** des élèves (elle sert uniquement au compte, G18).
- **Aucun classement entre élèves**, ni tri par score, ni « meilleur élève » (US‑H3.14 CA3, hors‑scope §3).
- **Aucun autre groupe** que le sien, ni par l'interface ni par l'export (NJ10).
- Un élève ne voit **jamais** les résultats d'un autre (CA3).

## 4. Modèle de données proposé (PRD‑8.8)

```
Groupe 1──* Adhesion *──1 Utilisateur (eleve)
Groupe *──1 Utilisateur (formateur)
```

| Entité | Attributs | Règles |
|--------|-----------|--------|
| **Groupe** | `id` UUID PK, nom (ex. « Froid 2e année 2026 »), code_adhesion (8 caractères, unique, régénérable), `formateur_id` FK, actif, cree_le | Créé par le formateur ; le code se donne en classe, jamais par e‑mail |
| **Adhesion** | (`groupe_id`, `eleve_id`) PK, rejoint_le | Un élève rejoint par le code et peut quitter le groupe à tout moment ; quitter retire immédiatement l'accès du formateur à ses résultats |
| **Utilisateur** (ajout) | rôle `formateur` = groupe Django « formateurs », attribué par l'administrateur seulement | Personne ne peut se déclarer formateur |

Les résultats eux-mêmes ne changent pas : le formateur les **lit**, il ne les modifie jamais.

## 5. Parcours

1. L'administrateur (l'utilisateur du projet) donne le rôle formateur à un compte existant.
2. Le formateur crée un groupe ; le jeu affiche un code d'adhésion.
3. L'élève, connecté, saisit le code dans « Mon groupe » ; le jeu affiche le nom du groupe et ce que le formateur
   verra (section 2) **avant** qu'il confirme.
4. Le formateur ouvre le tableau de son groupe et exporte le CSV.
5. L'élève peut quitter le groupe ; le formateur peut retirer un élève ou régénérer le code.

## 6. Questions à trancher par l'encadreur

| # | Question | Proposition |
|---|----------|-------------|
| Q1 | Le rôle formateur est-il retenu pour le projet ? | Oui, priorité C, après US‑H3.11 à .13 (livrées) |
| Q2 | Un élève peut-il être dans plusieurs groupes ? | Non, un seul groupe à la fois (plus simple à expliquer) |
| Q3 | Le formateur voit-il chaque manche en détail (indices ouverts, réponses) ou seulement les synthèses ? | Synthèses (section 2) ; pas le détail des indices |
| Q4 | Les résultats d'avant l'adhésion sont-ils visibles ? | Oui, la progression complète du compte (l'élève est prévenu à l'étape 3) |
| Q5 | Combien de temps garder un groupe ? | Fin de l'année de formation, puis archivage : le groupe est fermé, les comptes élèves restent |
| Q6 | Qui peut être formateur ? | Les formateurs du CFP La Vocation désignés par l'encadreur, rôle donné par l'administrateur |
| Q7 | L'export CSV est-il nécessaire dès la première version ? | Oui, pour l'essai élèves du Ch5 (US‑H3.10) |

## 7. Plan de réalisation une fois validé (TDD, `pytest`)

Tests écrits avant le code, dans `jeu_web/tests/test_formateur.py` :
1. Un compte sans le rôle formateur reçoit 403 sur toutes les pages du formateur.
2. Un formateur ne lit que son groupe : 404 sur le groupe d'un autre formateur, export compris (NJ10).
3. Le tableau ne contient ni e‑mail ni nom réel, et n'est trié que par identifiant (aucun classement).
4. Adhésion par code : code faux refusé ; quitter le groupe retire l'élève du tableau et de l'export.
5. Un élève ne voit jamais les résultats d'un autre élève (vues élève inchangées).
6. Matrice de confusion du groupe = somme des matrices des examens terminés des élèves du groupe.
7. CSV : séparateur `;`, décimale `.`, en-têtes fixes ; i18n FR/EN des pages (test `test_i18n.py`).
8. Cibles ≥ 44 px, tableau défilant à 360 px, captures Playwright dans `docs/preuves/US-H3/`.

Jalon JJ8 (PRD‑8.8). Commit attendu : `feat(jeu): suivi par le formateur (US-H3.14)`.

## 8. Validation

| Décision | Réponse de l'encadreur |
|----------|------------------------|
| Rôle formateur retenu (Q1) | |
| Réponses aux questions Q2 à Q7 | |
| Remarques | |

Nom : M. Junior Date : ____ / ____ / 2026 Signature : ____________________
