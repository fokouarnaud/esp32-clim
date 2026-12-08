# Preuve US‑H3.19 — Questions éclair (P‑02)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768. Tests : `jeu_web/tests/test_questions_eclair.py` (15).
Captures : `eclair_question_{tsat,impossible}_{360,1366}.png`, `eclair_retour_{tsat,impossible}_{360,1366}.png`.

Accès : bouton « ⚡ Questions éclair (20 s) » de la carte → `/eclair/` tire une graine → `/eclair/<graine>/`
(même graine = même question, NJ4 ; rien n'est stocké en base, la vue recalcule la question pour corriger).

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| CA1 : types | `tsat` (Tsat d'une pression), `impossible` (« quelle panne est impossible ? »), `organe` (désigner l'organe où se relève une voie), `air` (sens de l'air : plus chaud / plus froid) — tous tirés sur 400 graines | ✓ (test) |
| CA1 / NJ13 : générées, traçables | `tsat` = nœud de `tables_fluides.h`, recontrôlé par `tsat_appli` (même interpolation que `thermo.cpp`) ; `impossible` = matrice (tendance opposée pour la réponse, même tendance pour les autres) ; `organe` = voies PRD‑4 de `ORGANES` (une seule bonne réponse) ; `air` = signe de APP_CD et de T_AMB − BP dans la référence saine ; champ `source` sur chaque question | ✓ (test) |
| CA2 : 2 à 5 choix | 4 choix (3 pour `air`), distincts, réponse incluse ; `nb_choix` dans `regles_jeu.json` | ✓ (test) |
| CA2 : un appui, retour immédiat | Chaque choix est un bouton ; fragment htmx ✓ / ✗ + texte, réponse attendue, choix de l'élève, explication tracée, « Question suivante » | ✓ (test, captures) |
| 20 s | `eclair.duree_s` = 20 ; chrono côté serveur (session) : au‑delà, « ⏱ Hors délai » ; barre CSS seule, en pause à la réponse, coupée si « réduire les animations » | ✓ (test) |
| NJ12 : ≤ 2 écrans à 360 px | 1,0 écran ; boutons de 48 px ; aucun débordement | ✓ (Playwright) |
| NJ12 / US‑H3.32 : réponse ≤ 300 ms serveur, ≤ 200 ms à l'appui | Serveur 8 ms ; appui → retour affiché 31 à 43 ms (événement `htmx:afterSettle`) ; page < 20 Ko | ✓ (test, Playwright) |
| G19 : compte obligatoire | `/eclair/` sans compte → connexion | ✓ (test) |
| NJ6 : bilingue | Page et retours en anglais sans phrase française (39 graines) | ✓ (test) |

**Limites** : pas de série ni de score cumulé (prévus par US‑H3.20) ; la question n'est pas enregistrée en base
(entité `QuestionEclair` du PRD non créée : la graine suffit à la recalculer). Les énoncés et explications sont à
relire par l'encadreur comme le reste du contenu pédagogique.
