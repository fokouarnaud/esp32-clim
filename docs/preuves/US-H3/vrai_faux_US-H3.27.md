# Preuve US‑H3.27 — Idées reçues en vrai / faux (P‑28), explication à deux niveaux (P‑29)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_vrai_faux.py` (5) et `test_questions_eclair.py` (type ajouté). Captures :
`vraifaux_question_*.png`, `vraifaux_retour_*.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Chaque idée reçue des fiches devient un vrai / faux | Nouveau type de question éclair « vraifaux » ; les 11 idées reçues (NORMAL, F1–F10) sont toutes posées sur 800 graines | ✓ (test) |
| « Faux » ne se devine pas | Les idées reçues sont toutes fausses : elles sont mêlées à des affirmations tirées de la matrice (« En F5 : courant ventilateur évap. ↑ »), vraies ou fausses (NJ13) | ✓ (test) |
| Correction courte | Première phrase de la correction de la fiche (« Faux : du givre jusqu'au compresseur signale… ») | ✓ (test, capture) |
| « Pourquoi ? » déplie la fiche | `<details>` : suite de la correction + physique de la fiche, replié par défaut | ✓ (test, capture) |
| Sobriété | Pas de « Vous avez choisi » pour une question à deux choix ; libellés FR / EN | ✓ (test) |
| Série et efficacité | Compté comme toute question éclair (US‑H3.20) | ✓ |

**Limite** : les fiches restent « à valider par l'encadreur » (bandeau affiché). Ajouter le type a changé la question
tirée par une graine donnée : sans effet en ligne (US‑H3.19 et suivantes ne sont pas encore déployées).
