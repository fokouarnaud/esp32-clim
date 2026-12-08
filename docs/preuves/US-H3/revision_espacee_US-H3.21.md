# Preuve US‑H3.21 — Révision espacée (P‑05), CA1

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_revision_espacee.py` (14). Captures : `revision_carte_360.png`, `revision_carte_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| CA1 : file « À revoir aujourd'hui » sur la carte | Pannes dues, la plus en retard d'abord, chacune avec « Rejouer Nk » (un appui ; NORMAL → N0) | ✓ (test, captures) |
| CA1 : J+1, J+3, J+7 | Ratée → J+1 ; réussie à l'échéance → J+3 puis J+7, puis sort de la file ; ratée de nouveau → J+1 ; rejouée avant l'échéance → inchangée | ✓ (logique, 6 tests) |
| Intervalles dans `regles_jeu.json` | `revision.intervalles_j` = [1, 3, 7] | ✓ (test) |
| Stockage SQLite (G19) | Table `Revision` (une ligne par élève et par cas, migration 0007) ; niveaux et examen l'alimentent | ✓ (test) |
| Ne pas dévoiler la réponse | Le bouton dit « Panne n° 6 », jamais le défaut (même règle que la carte, G26) | ✓ (test) |
| « Effacer toutes les étoiles » | Vide aussi la file | ✓ (test) |
| 360 px | Cibles de 44 px, aucun débordement (corrigé pendant la vérification) | ✓ (Playwright) |

**Non couvert** : CA2, « tournée surprise » après N10 (priorité C), non codé. Un niveau encore verrouillé n'apparaît
pas dans la file (le serveur refuserait de le lancer) : la panne y entre dès que le niveau s'ouvre.
