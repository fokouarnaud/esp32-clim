# Preuve US‑H3.18 — Libellés accentués (P‑13)

08/12/2026, serveur local, captures Playwright MCP 360 × 740 et 1366 × 768.
Tests : `jeu_web/tests/test_libelles_accentues.py` (8). Captures : `accents_conclusion_paire_360.png`,
`accents_conclusion_paire_1366.png`, `accents_intervention_360.png`, `accents_intervention_1366.png`.

**Solution tranchée** : table d'affichage à empreinte (`jeu_web/donnees/catalogue_fr.json`), sur le modèle de
`catalogue_en.json`. Les accents ne sont pas ajoutés dans `modele.cpp` : le DoD du jeu (PRD‑8.7, point 5) exige un
diff `firmware/` vide. À confirmer par le binôme ; l'autre option reste possible plus tard (il suffirait alors de
supprimer `catalogue_fr.json`).

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Libellés français corrects | Libellé, causes, conséquences et actions des 10 défauts accentués (« Évaporateur givré ou encrassé », « Recharger en R404A à la masse ») | ✓ (test, captures) |
| Test qui échoue si le texte firmware change | Empreinte FNV‑1a du texte firmware (même fonction que `catalogue_en.json`) | ✓ (test) |
| Aucune copie qui dérive du firmware | Accents retirés, chaque texte affiché est **identique** au texte firmware | ✓ (test, 4 champs × 10 défauts) |
| Notation inchangée | La valeur des boutons et `action_choisie` restent le texte firmware ; la manche P1 jouée par Playwright est notée « Bien vu » | ✓ (test, capture) |
| Partout en français | Conclusion, résultat, fiche, gestes de l'intervention ; balayage du texte visible de N1, N6, N10, P1, P2 : plus aucun mot du firmware sans accent | ✓ |
| Anglais inchangé | `catalogue_en.json` reste utilisé en anglais | ✓ (test) |

Corrigé au passage : fiche F6, « le filtre devient très froid ou givré ».
Firmware non modifié : `git diff firmware/` vide ; `extraire_catalogue.py --verifier` vert ; `pytest` : 526 tests verts.
