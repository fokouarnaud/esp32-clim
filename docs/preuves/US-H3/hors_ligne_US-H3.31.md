# Preuve US‑H3.31 — Application installable, pages vues relisibles hors ligne (P‑18)

08/12/2026, serveur local, Playwright MCP 360 × 740, réseau coupé par `context.setOffline(true)` (compte local
supprimé ensuite). Tests : `jeu_web/tests/test_hors_ligne.py`. Captures : `hors_ligne_page_vue_360.png`,
`hors_ligne_page_non_vue_360.png`.

| Critère | Vérification | Résultat |
|---------|--------------|----------|
| Installable | `/manifest.webmanifest` (nom traduit FR/EN, `standalone`, icônes 192 et 512 px servies par le site) | ✓ |
| Aucune ressource externe | Manifeste et service worker sans URL `http(s)://` (test) | ✓ |
| Pages vues relisibles | `/fiches/` ouverte en ligne puis rechargée hors ligne : 11 fiches affichées, bandeau « Hors ligne » visible | ✓ |
| Page jamais vue | `/recherche/` hors ligne → page « Pas de réseau » | ✓ |
| Retour du réseau | Bandeau masqué | ✓ |
| Aucune progression hors SQLite (G19) | Seules les requêtes GET de navigation et les fichiers statiques sont mis en cache ; POST et fragments htmx jamais ; `/compte/`, `/admin/`, `/i18n/` exclus | ✓ (test) |
| Appareil partagé | Déconnexion : en‑tête `Clear-Site-Data: "cache", "storage"` ; après déconnexion il ne reste que la page « Pas de réseau » en cache | ✓ |
| Mise à jour | Version du cache = empreinte des fichiers statiques ; anciens caches supprimés à l'activation | ✓ |

Régression trouvée et corrigée pendant la vérification : l'enregistrement placé en fin de `jeu.js` ne s'exécutait
que sur les pages à figure (retour anticipé) ; test ajouté.
Non vérifié : installation réelle sur un téléphone Android (après déploiement, sur demande).
