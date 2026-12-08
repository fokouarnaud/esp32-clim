# Preuve US‑H3.26 — Questions inversées et « trouver l'erreur » (P‑27)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_tableau_symptomes.py` (127, dont 119 graines tracées). Captures : `tableau_completer_*.png`,
`tableau_correction_*.png`, `tableau_erreurs_*.png`, `tableau_erreurs_correction_*.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Compléter les tendances d'une panne donnée | « Compléter la ligne » : 5 grandeurs (`tableau.nb_grandeurs`), dont ≥ 2 vrais symptômes, ↑ / = / ↓ en un appui | ✓ (tests, captures) |
| Repérer les erreurs d'un tableau, 0 à 3 par tableau | « Trouver l'erreur » : 0 à `tableau.max_erreurs` (3) tendances changées ; l'élève coche les lignes fausses | ✓ (tests, captures) |
| Générées depuis la matrice du firmware (G3, NJ13) | Chaque attendu = case de `catalogue.json` (généré) ; test sur 119 graines | ✓ (tests) |
| Cases « indifférentes » | Jamais demandées (F9, F10 n'ont pas assez de lignes tranchées et sortent du tirage) ; défaut trouvé pendant les tests (réponse juste refusée), corrigé, test de régression sur 40 graines par la vue | ✓ |
| Déterminisme | Même graine = même exercice, adresse rejouable `/symptomes/<graine>/` | ✓ (test) |
| Accessibilité, 360 px | Icône + texte (✓ / ✕, ↑ haut…), cibles de 44 px, aucun débordement ; aucun terme interne à l'écran | ✓ (tests, Playwright) |

**Limite** : les réponses ne sont pas enregistrées (pas de série ni de révision pour cet exercice) ; à brancher sur US‑H3.20 / .21 si utile.
