# Preuve US‑H3.22 — Mesure de l'apprentissage (P‑17), côté élève

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite ; post-test joué
par le client de test Django, les réponses justes n'étant pas lisibles dans le navigateur).
Tests : `jeu_web/tests/test_pre_post_test.py` (12). Captures : `tests_carte_avant_360.png`, `tests_manche_360.png`,
`tests_carte_apres_360.png` / `_1366.png`, `tests_bilan_post_360.png` / `_1366.png`.

**Option retenue (proposée le 08/12/2026, à confirmer par l'utilisateur)** : chaque élève ne voit et n'exporte que ses
propres tests. Aucun export formateur tant que l'encadreur n'a pas validé le suivi de groupe (US‑H3.14).

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Pré-test puis post-test | Examen court (`apprentissage.nb_manches_test` = 6) marqué `pre` / `post` ; pré-test une seule fois ; post-test après le pré-test, repassable ; un test en cours reprend | ✓ (tests) |
| Daté, sous identifiant seulement | Date du test, identifiant du compte ; aucun nom réel | ✓ (test) |
| Export CSV (`;`, décimale `.`) | `/tests.csv` : `date;profil;type;score_pct;bonnes;total;duree_s`, ses seuls tests | ✓ (test, Playwright) |
| Gain affiché | Carte : « Pré-test : 0 % · post-test : 83 % (+83 points) » ; bilan du post-test : « Progrès : +83 points » | ✓ (captures) |
| Distinct de l'examen EX | Pas d'étoiles d'examen ; titre « Pré-test : manche 1 sur 6 » (corrigé pendant la vérification, affichait « Examen ») | ✓ (tests) |
| Stockage SQLite (G19) | Champ `Examen.test`, migration 0008 | ✓ |

**Limites** : le Ch5 exige un essai réel avec ≥ 5 élèves ; sans lui, les chiffres de gain n'existent pas (US‑H3 non Done).
« Effacer toutes les étoiles » ne supprime pas les tests (ce sont des mesures, pas de la progression).
