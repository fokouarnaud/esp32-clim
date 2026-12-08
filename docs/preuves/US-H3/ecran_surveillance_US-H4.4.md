# Preuve US‑H4.4 — Jeu « Écran de surveillance » (P‑31, décision G34)

08/12/2026, serveur local, Playwright MCP 360 × 740 (compte local supprimé ensuite). Tests :
`jeu_web/tests/test_jeu_ecran.py` (127 cas). Capture : `ecran_surveillance_360.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Jeu distinct, nom sans terme interne (G34) | Fiche « Écran de surveillance », `/jeux/ecran/` ; ni « CF‑DDF » dans le jeu | ✓ |
| Écran fidèle (US‑D2) | T enceinte, HP, BP, état « NORMAL » ou « ALARME Fx », lus dans la série à l'instant tiré | ✓ (119 graines) |
| Mesure muette (US‑A1 CA4, US‑B3) | En F10, BP affichée « ---- », jamais 0 ; question « Quelle mesure est muette ? » | ✓ |
| Attendu = moteur | État affiché = diagnostic du moteur sur la série | ✓ |
| Questions | Ce que signale l'écran, première action (libellé accentué du catalogue), mesure muette ; série sans doublon | ✓ |
| Progression, retour, bilan | Cases ✓ / ✗, rappel de la bonne réponse, liste « À revoir » ; étoiles à 4, 6, 8 sur 8 | ✓ |
