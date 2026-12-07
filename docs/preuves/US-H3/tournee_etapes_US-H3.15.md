# Preuve US‑H3.15 — Tournée en étapes

07/12/2026, serveur local, Playwright, parcours N1 complet (réponses volontairement fausses pour voir les retours).
Captures : `tournee_etape_<n>_<étape>_360.png` et `_1366.png` dans ce dossier. Tests : `jeu_web/tests/test_tournee_etapes.py`.

| CA | Vérification | Résultat |
|----|--------------|----------|
| CA1 une étape par écran, avancement, retour à chaque étape | 6 étapes N1 (5 en N0), « Étape k sur n », retour « juste / à revoir » par point + méthode | ✓ (tests + captures) |
| CA1 aucune valeur attendue avant la fin | Retour des calculs faux : ni BP, HP, SH, SC de la série, ni « attendu », ni tendance | ✓ (`test_le_retour_d_etape_ne_donne_aucune_valeur_attendue`) |
| CA2 même note, mêmes champs, étape verrouillée | Même graine jouée en étapes et d'un seul envoi : mêmes étoiles, mêmes saisies ; renvoi d'une étape validée sans effet ; saut d'étape refusé (400) | ✓ |
| CA3 ≤ 2 écrans à 360 px (1 480 px) | Hauteur de la tournée par étape : regarder 695, toucher 1 011, mesurer 567, calculer 1 382, comparer 1 188, conclure 772 px | ✓ (comparer : 1 711 → 1 188 px après intégration de la fiche) |
| Onglet qui suit l'étape | regarder → Regarder, toucher → Toucher, puis Mesures | ✓ |
| Erreurs JavaScript | aucune, 360 et 1366 px | ✓ |
