# Preuve US‑H4.3 — Jeu « Mise en service » (P‑21)

08/12/2026, serveur local, Playwright MCP 360 × 740 et 1366 × 768 (compte local supprimé ensuite).
Tests : `jeu_web/tests/test_mise_en_service.py` (11). Captures : `mise_en_service_erreur_360.png`,
`mise_en_service_fin_360.png`, `mise_en_service_catalogue_1366.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Jeu distinct du catalogue | Accueil : fiche « Mise en service », adresse `/jeux/mise-en-service/` | ✓ |
| Procédure du terrain | Manifold → étanchéité sous azote → vide → charge à la masse → mise en route → tournée de contrôle → dépose du manifold | ✓ |
| Réutilise US‑H3.11 | `jouer_geste` (ordre strict), `intervention_terminee`, `noter_intervention` (1 erreur = 1 étoile) | ✓ (tests) |
| Rien de recopié (NJ13) | « Tirer au vide » et « Recharger en R404A à la masse » référencés (F1, rangs 2 et 3) ; le JSON ne contient pas leur texte | ✓ (test) |
| Erreur expliquée | Charger avant le vide : refusé, « humidité et incondensables… le R404A se charge en phase liquide » | ✓ (Playwright) |
| Ordre caché, double appui | Gestes mélangés par la graine ; un même appui répété ne compte qu'une fois | ✓ |
| FR / EN | `mise_en_service_en.json` porte l'empreinte du français (le test échoue s'il change) | ✓ |
| Aucun terme interne à l'écran | Ni « CF‑DDF » ni « catalogue » dans le jeu | ✓ (test) |

**À valider par l'encadreur** : les gestes rédigés et leur ordre (bandeau affiché). La tournée de contrôle chiffrée
(comparaison à la mise en service, US‑H3.11 CA4) n'est pas rejouée ici : le geste la nomme seulement.
