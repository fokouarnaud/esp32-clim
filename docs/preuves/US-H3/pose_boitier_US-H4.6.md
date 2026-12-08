# Preuve US‑H4.6 — Jeu « Pose du boîtier » (décision G37)

08/12/2026, serveur local, Playwright MCP 360 × 740 (compte local supprimé ensuite). Tests : `jeu_web/tests/test_montage.py`
(et `test_mise_en_service.py`, inchangés et verts). Captures : `pose_boitier_accueil_360.png`, `pose_boitier_erreur_360.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Jeu distinct | `/jeux/pose-du-boitier/`, fiche « Pose du boîtier » au catalogue | ✓ |
| Même moteur que la Mise en service | `PartieMES.jeu` (`mes` / `montage`), ordre strict, 1 erreur = 1 étoile ; une partie d'un jeu ne s'ouvre pas dans l'autre | ✓ |
| Ordre du terrain | Consigner → fixer le boîtier → poser les capteurs → câbler le relais → faire valider → remettre sous tension → vérifier la sécurité positive → apprentissage | ✓ (test) |
| Erreur expliquée | Remettre sous tension avant la validation : refusé, explication affichée | ✓ |
| Contenu sourcé, bilingue | `donnees/montage.json` (GOALS §2, PRD‑7 DoD Sûreté, US‑B1, `livre.pdf` p. 4‑5), `montage_en.json` à empreinte ; « à valider par l'encadreur », bandeau affiché | ✓ |
| Sans terme interne | Ni « CF‑DDF » ni « firmware » dans les données | ✓ |

Non traité (G37) : assemblage du circuit frigorifique (aucune source dans le dépôt).
