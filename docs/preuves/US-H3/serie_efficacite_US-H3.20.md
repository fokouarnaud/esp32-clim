# Preuve US‑H3.20 — Série et efficacité (P‑03)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_serie_efficacite.py` (12). Captures : `serie_palier_360.png`, `serie_carte_360.png`,
`serie_carte_1366.png`.

Appliquée aux **questions éclair** (US‑H3.19) : c'est là qu'une série de réponses consécutives a un sens immédiat.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Voir sa série de bonnes réponses | Au retour de chaque question et sur la carte : « Série 3 · meilleure 7 · efficacité 72 % sur 25 » | ✓ (test, captures) |
| Efficacité en % | Justes et à temps / total, arrondi au pour cent | ✓ (test) |
| Bonus de série dans `regles_jeu.json` | `eclair.palier_serie` = 5 : « 🔥 Série de 5 ! » à chaque multiple, au moment de la réponse seulement | ✓ (test, capture) |
| Aucun classement entre élèves (§3) | Bilan calculé sur les seules réponses de l'élève ; la carte n'affiche jamais un autre compte | ✓ (test) |
| G19 : progression en SQLite | Table `ReponseEclair` (UUID, une ligne par élève et par graine, migration 0006) ; une question rejouée ne compte pas deux fois | ✓ (test) |
| Hors délai | Une réponse juste mais hors des 20 s ne prolonge pas la série | ✓ (logique, test) |
| « Effacer toutes les étoiles » | Remet aussi la série à zéro | ✓ (test) |
| Revue UX | Pas de répétition (« Série de 5 ! · meilleure 5… ») ; aucun débordement | ✓ (test, Playwright) |

**Limite** : la série ne couvre pas encore les manches (N1–N10, paires) ; à décider si utile. La table
`ReponseEclair` servira à la révision espacée (US‑H3.21).
