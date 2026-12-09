# Preuve US‑H5.9 (G41) — Banc de sélection du compresseur

09/12/2026, serveur local, Playwright MCP, compte local supprimé après l'essai. Tests : `jeu_web/tests/test_banc_selection.py`
(76 tests) ; suite complète 2049 tests verts. Captures : `banc_H5.9_1366_clair.png` (R404A, huile minérale, LBP, 1 CV),
`banc_H5.9_390_essai.png` (R134a, POE, LBP, 1/2 CV, sombre), `banc_H5.9_390_sombre.png` (groupe d'origine, partie finie).

| CA | Vérification | Résultat |
|----|--------------|----------|
| CA1 figure `anatomy` | Banc : condenseur et ventilateur, compresseur (plaque, voyant d'huile, bornes, câble), filtre, capillaire en spirale, armoire en coupe (évaporateur, ventilateur, bac), manifold BP / HP sur Schrader, pince, boîtier. Calque vivant : aiguilles, plaque, pince, écran, voyant de coupure, niveau d'huile, huile piégée | ✓ |
| CA2 CoolProp hors ligne | `outils/extraire_selection.py --verifier` OK ; 60 points ; la page lit `selection.json` | ✓ |
| CA3 conséquences | Trop petit (1/4 CV : armoire à −14,4 °C), trop gros (1 CV : 66 % de marche, HP 26,2 bar > 26 bar du firmware, condenseur, capillaire), HBP / MBP hors plage, huile minérale + HFC, R134a : BP 0,02 bar, retour d'huile | ✓ |
| CA4 sources | `banc_selection.json` : estimations sourcées, « à valider par l'encadreur » ; plaques génériques | ✓ (relecture à faire) |
| Seule bonne réponse | R404A, POE, LBP, 1/2 CV (règle du remplacement à l'identique, G35) | ✓ |
| Fluidité | Figure statique en fichier par thème, mise en cache (≈ 64 Ko compressés) ; calque < 3 Ko ; htmx ; aucun débordement à 390 px | ✓ |

Non vérifié : téléphone réel ; audit `anatomy` (`--audit`) non branché sur cette figure, contrôle visuel seulement ;
relecture des estimations par l'encadreur.
