# Questionnaires d'évaluation (PRD‑9, US‑H7.1 à H7.5, G45)

Quatre questionnaires papier, imprimables et modifiables au téléphone, pour recueillir les vraies réactions des
utilisateurs et alimenter le Ch5. **Version provisoire** tant que l'encadreur ne les a pas relus (DoD PRD‑9, critère 7).

| Fichier | Qui le remplit | Quand | Durée visée |
|---------|----------------|-------|-------------|
| `eleve_jeu.docx` / `eleve_jeu.pdf` | Élève APC | Juste après une séance de jeu (première séance, puis après entraînement) | ≤ 10 min |
| `formateur_jeu.docx` / `formateur_jeu.pdf` | Formateur, encadreur | Après avoir joué N0 à N10 | ≤ 20 min |
| `technicien_firmware.docx` / `technicien_firmware.pdf` | Encadreur, technicien, jury | Partie A après la démonstration velxio.dev ; partie B après l'essai réel sur l'armoire (dates différentes) | ≤ 20 min par partie |
| `exploitant.docx` / `exploitant.pdf` | Exploitant de l'armoire | Après au moins une semaine de surveillance réelle | ≤ 10 min |

## Règles

- **Aucun nom réel, aucun numéro de téléphone** sur les questionnaires : l'élève écrit son **identifiant** de jeu, rien
  d'autre (G18, NJ7, NQ4). Les feuilles remplies restent chez l'encadreur, **jamais dans le dépôt**.
- Pas de consigne orale qui souffle la réponse ; laisser l'élève découvrir le site seul (c'est ce que mesure la section I).

## Régénérer

Les sources sont les JSON de `sources/` (format du skill `questionnaire-enquete-word`). Après toute modification :
chaîne du skill (`3_construire.py colonnes <docx> <json> --final`, puis `4_finaliser.ps1` dans Word pour les champs et le
PDF), contrôle `6_controle_final.py` → `TOUT OK`, relecture visuelle de chaque page. Le pied de page prend le lieu
dans le champ `lieu` du JSON. Tests : `jeu_web/tests/test_questionnaires.py`.

## Dépouillement

- **Score SUS** (section « Facilité d'utilisation », 10 affirmations de 1 à 5) : pour les affirmations impaires (1, 3, 5,
  7, 9), note − 1 ; pour les paires (2, 4, 6, 8, 10), 5 − note ; somme des 10 résultats **× 2,5** → score de 0 à 100
  (repère usuel : 68 = moyen). Les questions 11 à 20 du questionnaire élève et 19 à 28 du questionnaire formateur.
- **Élève** : temps pour savoir quoi faire (cible < 30 s, NJ19), part de pages figées ou plantées (cible 0, NJ18),
  « jeu » ou « exercice », niveau atteint ; comparer première séance et après entraînement.
- **Technicien** : scénarios bien diagnostiqués en simulation (cible 10/10 défauts + NORMAL sans alarme) ; défauts
  provoqués F3, F5, F8, F9, F10 reconnus (cible ≥ 80 %), fausses alarmes (≤ 1 par semaine), SMS ≤ 2 min, sécurité positive.
- **Exploitant** : alertes comprises, délai ressenti, fausses alertes, confiance.
- **Ch5** : un tableau par questionnaire (effectifs, répartition des réponses, score SUS moyen et médian), les réponses
  ouvertes regroupées par thème, et les limites (petit effectif, pas de groupe témoin, répondants connus des auteurs).
