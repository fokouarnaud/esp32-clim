# Jeu de dépannage CF-DDF — version Python (US-H3, G17)

Enquêtes au capillaire F1 à F10, en ligne : <https://fokouelectronic.pythonanywhere.com/>.
Django 5.2 + SQLite, pages rendues par le serveur, **htmx** pour ouvrir les indices sans recharger,
interface **FR/EN** (i18n Django), **comptes** élèves et **progression sauvegardée**.
C'est la seule version du jeu (l'ancienne page statique `jeu/` et sa publication GitHub Pages ont été supprimées le 05/12/2026).

## Arborescence

| Dossier | Rôle |
|---|---|
| `enquetes/logique/` | Logique pure portée de l'ancienne version TypeScript (graine mulberry32 identique : même graine, même manche) |
| `enquetes/` | Modèles SQLite (`Manche`, `IndiceOuvert`, `Examen`, `ResultatNiveau`, `Intervention`, `GesteJoue`), vues, gabarits htmx, `static/` (htmx 2.0.11 local, `jeu.js`) |
| `comptes/` | Utilisateur (clé UUID, identifiant, e-mail vérifié par lien, mot de passe), mot de passe oublié par e-mail, inscription, connexion à verrouillage |
| `locale/en/` | Traduction anglaise (msgid français) ; `.po` et `.mo` versionnés |
| `outils/exporter_figure.mjs` | Exporte la figure `anatomy` et la feuille du kit depuis `outils/figure.mjs` et `vendor/anatomy/` (`--verifier` : à jour ?) |
| `tests/` | `pytest` : logique, comptes, vues, i18n |

Les données (catalogue, matrice, séries, fiches) sont **lues** dans `donnees/`, générées depuis le
firmware par `outils/extraire_catalogue.py` (tests : `outils/tests/`) : jamais recopiées.

## Développer

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements-dev.txt
.venv/Scripts/python manage.py migrate
.venv/Scripts/python -m pytest              # 378 tests (+ 28 : pytest outils/tests)
.venv/Scripts/python manage.py runserver
```

Textes : marquer avec `{% translate %}` / `gettext`, puis `manage.py makemessages -l en --ignore=.venv
--ignore=tests --no-location`, traduire `locale/en/LC_MESSAGES/django.po`, `manage.py compilemessages -l en
--ignore=.venv`. `tests/test_i18n.py` échoue si un texte n'est pas traduit, si le `.mo` est périmé ou si une
page anglaise contient une phrase française.

## Progression et comptes

- `/` : accueil public avec le **catalogue des jeux** (un seul aujourd'hui : `/jeux/capillaire/`).
- **Jouer exige un compte connecté** (G19) : carte, manches, examen et bilan renvoient sinon à la
  connexion. Manches, examens et étoiles (`ResultatNiveau`) sont en base SQLite, rattachés au compte ;
  rien n'est gardé dans le navigateur (aucun `localStorage`). L'aide s'ouvre seule à la première visite
  de la carte (repère gardé dans la session Django, elle aussi en base).
- Connexion : verrouillage d'un identifiant 15 min après 5 échecs. Inscription : champ piège à robots,
  10 inscriptions par heure et par adresse (empreinte HMAC, jamais l'adresse en clair).
- Mot de passe oublié : lien de réinitialisation envoyé à l'adresse du compte (voir « E-mail »).
- **Intervention après le diagnostic** (US-H3.11, US-H3.12) : après un bon diagnostic hors examen, le résultat
  propose « Intervenir » en guidé (consigne à chaque geste, 2 ★ au plus), aidé (rappel après
  `rappel_apres_erreurs` erreurs, 2 ★ au plus) ou autonome (seul à donner 3 ★). Gestes et ordre lus dans
  `actions_depannage` du catalogue ; seuls les gestes intermédiaires sont rédigés dans `donnees/interventions.json`
  (traduction `interventions_en.json`, empreinte vérifiée). Ordre strict, chaque erreur coûte une étoile. Les gestes se jouent **sur la figure** :
  toucher un organe (clic ou Entrée) mène à ses gestes, rangés par organe (groupe « Armoire » pour consigner / déconsigner) ;
  la figure montre la panne jusqu'au dernier geste, puis l'armoire saine. La remise en service se prouve par une
  **tournée de contrôle** (`intervention.controle` de `regles_jeu.json`) : l'élève mesure chaque grandeur sur la série
  NORMAL au même instant, la compare à la fiche de mise en service et la juge ↑ / = / ↓ ; une conclusion fausse ou
  incomplète coûte une étoile, seule une conclusion juste clôt l'intervention. Procédures livrées : F1 à F10 (F10 : écran du CF-DDF, circuit jamais ouvert, G26).
- **Instruments réalistes** (US-H3.13) : en tournée (N0–N10), chaque relevé se lit aussi sur un instrument
  générique dessiné de face aux tons du kit anatomy (`enquetes/dessin_instruments.py`, `_instrument.html`) : manomètres
  BP (bleu) et HP (rouge) en bar relatif, double échelle de température « à titre indicatif » lue dans la table du
  firmware (rosée côté BP, bulle côté HP ; seule l'appli P/T fait foi), pinces thermométrique et ampèremétrique,
  thermomètre, multimètre. L'afficheur porte le texte exact du relevé ; réglages dans `regles_jeu.json` (`instruments`).
- **Fichiers statiques versionnés** : `base.html` les charge par `{% static_v %}` (`enquetes/templatetags/version.py`),
  qui ajoute `?v=` + 12 caractères du SHA-256 du contenu : après un déploiement qui change `jeu.css` ou `jeu.js`,
  le navigateur recharge le fichier au lieu de garder l'ancienne copie (adresses `/static/` fixes sur PythonAnywhere).
- Bandeau « contenu en cours de validation » (US-H3.9) tant qu'une fiche, un indice terrain
  (`donnees/indices_terrain.json`) ou un geste rédigé n'est pas relu par l'encadreur.
- L'examen (`POST /examen/`) est ouvert sans prérequis : le formateur peut l'utiliser comme examen
  « avant entraînement » (PRD-8.7). La tuile EX de la carte suit, elle, le déblocage normal.

## Inspirations de FrigoBase (Kotza)

> Test des démos Kotza (FrigoBase, FrigoDep ; FrigoDiag et FrigoLec non lançables), état de l'art, limites du jeu et propositions (base des prochains GOALS / PRD) :
> [`etat_de_l_art/etat_de_l_art.pdf`](etat_de_l_art/etat_de_l_art.pdf), source LaTeX [`etat_de_l_art/`](etat_de_l_art/)
> (`latexmk -xelatex etat_de_l_art.tex`, 07/12/2026). Inclut FrigoDep, FrigoDiag et FrigoLec, et le choix moteur de jeu / Django.

FrigoBase 4.6 est un didacticiel de dépannage frigorifique. Sa **démo** est installée en local, hors dépôt
(`Downloads/frigobase_kotza/`). Règle G27 / NJ8 : on reprend des **fonctionnalités**, jamais un contenu (texte,
image, son, écran, exercice, scénario). Les fichiers de la démo sont chiffrés et ne sont **pas décodés** : chaque
« expérience » ci-dessous est **déduite des seuls noms de fichiers et de `Frbase.ini`**, puis rapprochée de ce
que fait le jeu. Le nom FrigoBase n'apparaît pas dans l'application (test `test_aucune_marque_sur_les_instruments`).

**Limite** : la colonne de gauche est une **hypothèse** tirée d'un nom de fichier (ex. `SND/azote` → un geste de mise
sous azote), jamais vérifiée dans le contenu. « Intégré » veut dire : le jeu offre une fonction **équivalente**
conçue indépendamment, pas que FrigoBase fait exactement la même chose. Avant de citer ce tableau au Ch2, lancer la
démo et confirmer chaque ligne à l'écran.

| Expérience de FrigoBase (indice dans la démo) | Dans le jeu | État |
|------|------|------|
| Situations de panne en étapes et questions numérotées (`ctx/demo/S01Q07N1.CTX`…) | Carte N0 → N10, paires P1–P5, examen ; tournée puis diagnostic (G22–G26) | intégré |
| Trois niveaux par étape (`MSG/demo/ETAP01N1` à `N3`, `Level=` de l'ini) | Guidé, aidé, autonome par intervention (US-H3.12) | intégré |
| Relevés de mesures aux points du circuit : aspiration, ligne liquide, entrée détendeur, intérieur, extérieur, pressions (`LDE/demo/TASP`, `TLL`, `TED`, `TINT`, `TEXT`, `P0`, `PK`…) | Trousse de la tournée : manifold `P_BP`, `P_HP`, pinces `T_ASP`, `T_LIQ`, `T_REF`, thermomètres `T_AMB`, `T_ACO`, pinces ampèremétriques, multimètre (G25) | intégré (codes de voies PRD-4) |
| Manomètres et afficheurs numériques dessinés (`BMP/MAN#`, `DGT0`…`DGT9`, `KIT9`) | Instruments génériques de face, aiguille et afficheur calculés (US-H3.13) | intégré, aucun visuel repris |
| Zones cliquables sur le schéma (`BMP/MASK/…`), zoom (`SND/ZOOM`, `IMG#`) | Organes cliquables de la figure `anatomy`, zoom évaporateur (US-H3.4) | intégré |
| Gestes d'intervention : vanne Schrader, mise sous azote, recherche de fuite trouvée / non trouvée (`SND/SCHRAED1`, `azote`, `BIGFUITE`, `NOFUITE`) | Intervention geste par geste dans l'ordre, sur la figure, puis tournée de contrôle (US-H3.11) | intégré |
| Choix du fluide automatique ou imposé (`Gaz=auto`, `FLUID.DAT`, schémas `R22` / `R134`) | Appli P/T : fluides de `tables_fluides.h` ; l'armoire reste en R404A | partiel, voulu (le choix du fluide du circuit est **non retenu**, G27) |
| Unités SI ou impériales (`Unit=SI`, dossiers `si/` et `ui/`) | Unités SI pratiques : °C, bar relatif, A, V (NJ6) | non retenu (public camerounais, SI seul) |
| Interface bilingue (`Language=FR`, dossiers `FR` / `GB`) | Français et anglais, sélecteur FR / EN (G16) | intégré |
| Tirage aléatoire (`Random=`) | Graine par manche, examen dans un ordre tiré (US-H3.3, US-H3.7) | intégré |
| Comptes, mots de passe et groupes d'élèves (`frbase/USERS`, `GROUP`, `PASSWD.MSG`) | Comptes vérifiés par e-mail (G18) ; groupes du formateur : US-H3.14 | comptes intégrés ; groupes **en attente de l'encadreur** (`docs/conception/US-H3.14_suivi_formateur.md`) |
| Poste formateur en réseau (`IPserv`, `IPport`) | Site web unique sur PythonAnywhere, progression en SQLite | intégré autrement |
| Bloc-notes de l'élève (`Editor=Write.exe`, `BMP/WRITE`) | Relevé de tournée saisi par l'élève (G23) | intégré |
| Aide en ligne (`HLP FRBASE.HLP`, `BMP/HELP`) | Dialogue « Aide », ouvert seul à la première visite | intégré |
| Sons de réussite et d'erreur (`SND/APPLAUSE`, `TADA`, `ERROR`, `EXPLODE`, `LAUGH`) | Retour **visuel** seulement : étoiles, correction pas à pas, geste refusé expliqué | non retenu (jeu en classe, sur téléphone ; un son de moquerie ne motive pas) |

## Revue UX du 07/12/2026 (Playwright, skill design-taste-frontend)

Parcours joué par un élève neuf à 360 px et 1366 px (accueil, aide, carte, N0, résultat, N1, P1, intervention,
examen). Critères : ne pas fatiguer, donner envie de continuer, apprendre les gestes du terrain avec un support
visuel, faciliter la découverte et la mémorisation. Tests : `tests/test_ux_parcours.py`.

| Constat | Correction |
|---------|------------|
| Après une manche réussie, seuls « Nouvelle manche » et « Retour à la carte » : rien n'invite au niveau débloqué | Bouton principal « Continuer : N1 · Panne n° 1 » (le titre de panne reste caché, G26) ; « Rejouer ce niveau » en second ; après un échec, « Encore 2 étoiles pour ouvrir N1. » |
| L'accroche de la carte et l'aide disaient que chaque indice coûte des points, faux en tournée depuis G24–G25 | Textes alignés : tournée N0–N10 gratuite, points seulement dans les paires et l'examen |
| Relevé de tournée : 7 listes déroulantes (2 appuis chacune, choix cachés), longue colonne à 360 px | Un appui par organe : choix visibles en boutons (`.bascule`), 2 colonnes au téléphone, 4 pour le toucher sur grand écran ; mêmes noms de champs, notation inchangée |
| Fiche de résultat très longue (≈ 6 300 px à 360 px), notions à retenir lues passivement en fin de page | Récupération active : chaque notion est fermée sous son titre (« Rappelez-vous chaque notion avant de l'ouvrir »), l'idée reçue devient « Vrai ou faux ? » ; page ramenée à ≈ 4 900 px |
| Écrans du compte et de la manche : cibles de 40 px, en-tête du visiteur qui débordait à 360 px | Corrigé le 06/12/2026 (cibles ≥ 44 px, en-tête sur deux lignes) |

Mesures avant / après (Playwright, élève neuf, N0, 360 px) :

| Mesure | Avant | Après |
|--------|-------|-------|
| Appuis pour remplir le relevé de tournée (7 organes) | 14 (ouvrir la liste, choisir) | 7 |
| Hauteur de la manche N1 à 360 px | ≈ 4 800 px | ≈ 4 700 px |
| Hauteur de l'écran de résultat N0 à 360 px | ≈ 6 300 px | ≈ 4 900 px |
| Appuis entre « 3 étoiles en N0 » et la manche N1 | 3 (retour carte, faire défiler, N1) | 1 |

« Moins fatigant » et « donne envie de continuer » restent des **hypothèses de conception** : seules ces mesures sont
établies. À confirmer avec l'essai élèves du Ch5 (US-H3.10, PRD-8.7 point 7) : temps par manche, abandons, retours.

Suite de la revue, paires et examen (G30, même jour) :

| Constat | Correction |
|---------|------------|
| Onglets Mesures → Toucher → Regarder et courbes temporelles, loin du geste du technicien | Ordre du terrain **Regarder → Toucher → Mesures**, onglet Regarder ouvert d'abord, relevé « À l'œil » avant « Au toucher » ; courbes retirées (aucun enregistreur dans la trousse) |
| Paire « F1 ou F6 ? » : liste déroulante de 11 défauts | Deux boutons, les deux défauts annoncés |
| 2 étoiles sans dire pourquoi | « Pour 3 étoiles, gardez au moins 85 % des points : ouvrez d'abord l'indice qui tranche » (ou le temps) |
| Bilan d'examen sans suite que « Retour à la carte » | Liste « À revoir » : chaque panne ratée, la réponse donnée et « Rejouer Nk » |

Balayage de tous les niveaux (Playwright, élève neuf, 360 × 740 et 1366 × 768) : N0, N1, N2–N10, P1–P5 et EX
joués ou ouverts. Partout : aucun débordement horizontal, 0 cible sous 44 px, onglets Regarder → Toucher → Mesures,
plus aucune courbe ; paires en deux boutons. Le balayage a trouvé un défaut que la revue venait d'introduire : en
plaçant « À l'œil » avant « Au toucher », le bloc du toucher s'était retrouvé dans la boucle du regard et se répétait
trois fois (test de non-régression `test_chaque_organe_du_releve_n_apparait_qu_une_fois`). La comparaison à la mise en
service passe aussi en boutons, d'un appui.

| Hauteur de la manche à 360 px | Avant la correction | Après |
|-------------------------------|---------------------|-------|
| Tournées N2–N10 | 5 144 – 6 222 px | 4 160 – 4 840 px |
| Paires P2–P5 | ≈ 1 650 px | ≈ 1 650 px |

**Ce que cette revue ne prouve pas** : que le jeu soit « parfait », qu'il donne envie de continuer ou qu'il améliore
la rétention. Les mesures portent sur l'interface (appuis, hauteur, cibles, débordement), pas sur l'apprentissage.
Il faut l'essai élèves du Ch5 (≥ 5 élèves, examen avant / après, PRD-8.7 point 7). Les libellés du catalogue restent
sans accents (« Evaporateur givre ou encrasse ») : ils viennent du firmware, qui fait foi ; les corriger demande une
décision (accents dans `modele.cpp`, ou table d'affichage contrôlée par empreinte comme `catalogue_en.json`).

Déjà en place et conservé : figure animée de l'armoire (flux, givre, teintes) révélée en fin de manche, instruments
dessinés (US-H3.13), correction pas à pas des calculs, « Le cycle de cette manche », étoiles et carte de progression.
Captures : `docs/preuves/US-H3/ux_*.png`.

## Fluidité et tournée en étapes (JJ9, 07/12/2026)

- **US-H3.32 Fluidité** (priorité absolue, NJ14) : la figure (285 Ko de SVG) n'est plus recopiée dans chaque page ;
  elle est servie une fois à `/figure/<empreinte>.svg` avec un cache d'un an, et sa place est réservée à sa vraie
  proportion (aucun saut de mise en page). HTML d'une page : ≈ 65 Ko → 4 Ko compressés. SQLite en
  `journal_mode=TRUNCATE`. Mesures : `docs/preuves/US-H3/fluidite_US-H3.32.md` ; tests `tests/test_fluidite_pages.py`.
- **US-H3.15 Tournée en étapes** (N0–N10) : regarder → toucher → mesurer → calculer → comparer (N1–N10) → conclure,
  une étape par écran (htmx, `/manche/<id>/etape/`), étape validée verrouillée, retour « juste / à revoir » point par
  point avec la méthode, **jamais la valeur attendue** ; même note qu'avant (G24). L'onglet ouvert suit l'étape ; la
  fiche de mise en service est intégrée à chaque question de l'étape « comparer ». Tests `tests/test_tournee_etapes.py`
  (aide `tests/aide_tournee.py` pour lire une tournée entière).
- **US-H3.16 Grille de symptômes** : dans les paires, BP, HP, SH, SC et I_CMP se cochent ↑ / = / ↓ avant de conclure ;
  au résultat des paires, la grille est mise en face des mesures et des symptômes de chaque panne (panne réelle,
  panne choisie), avec les pannes compatibles ; en tournée, la ligne « Comparer à la mise en service » en tient lieu.
  Sans effet sur les étoiles. Tests `tests/test_grille_symptomes.py`.
- **US-H3.17 Repères de terrain** : `donnees/reperes_terrain.json` (enceinte − évaporation, approche condenseur, SH, SC,
  tension) combine les grandeurs du moteur ; un test vérifie que la référence saine des séries tombe dans chaque plage.
  Affichés au résultat avec la valeur de la manche (✓ / ⚠ / ✕ + texte) ; sourcés, « à valider par l'encadreur » (bandeau).
  Tests `tests/test_reperes_terrain.py`.
- **US-H3.18 Libellés accentués** : `donnees/catalogue_fr.json` donne l'affichage accentué du catalogue firmware (sans
  modifier le firmware) ; empreinte du texte firmware et test « accents retirés = texte firmware ». Les réponses et la
  notation gardent le texte firmware. Après une modification de `modele.cpp`, mettre ce fichier à jour (le test le signale).
  Tests `tests/test_libelles_accentues.py`.
- **US-H3.19 Questions éclair** : `/eclair/` (bouton de la carte) tire une graine ; `logique/eclair.py` génère une question
  de 20 s (Tsat d'une pression, panne impossible, organe d'une voie, sens de l'air) depuis les tables du firmware, la
  matrice, les voies PRD-4 et la référence saine ; réponse en un appui (htmx). Réglages `eclair` de `regles_jeu.json`.
  Tests `tests/test_questions_eclair.py`.
- **Revue UX du 08/12/2026** : aucun terme interne à l'écran (firmware, matrice, moteur, CF-DDF : « écran de
  surveillance de l'armoire ») ; au résultat d'une tournée, plus de répétition (cycle, symptômes de la fiche et sources
  des repères repliés, règle dite une fois). Tests `tests/test_ux_sobre.py`.
- **US-H3.20 Série et efficacité** : chaque réponse éclair est gardée en base (`ReponseEclair`, une par question) ;
  série en cours, meilleure série et efficacité % au retour et sur la carte, palier `eclair.palier_serie` salué ;
  aucun classement. Tests `tests/test_serie_efficacite.py`.
- **US-H3.21 Révision espacée** : une panne ratée (niveau ou examen) revient à J+1, J+3, J+7 (`revision.intervalles_j`),
  table `Revision` ; la carte montre « À revoir aujourd'hui » (« Panne n° k », sans dévoiler le défaut).
  Tests `tests/test_revision_espacee.py`. CA2 (tournée surprise, C) non codé.
- **US-H3.22 Pré-test et post-test** : examen court (`apprentissage.nb_manches_test`) marqué `pre` / `post`, gain en
  points sur la carte et au bilan, export CSV de ses seuls tests (`/tests.csv`) ; aucun export formateur (US-H3.14).
  Tests `tests/test_pre_post_test.py`.
- **US-H3.23 Difficulté adaptative** (C) : après une manche ratée, instant « lisible » (marges au seuil les plus fortes) ;
  après 2 manches à 3 étoiles, instant « subtil » ; attendus inchangés, examen et tests jamais adaptés
  (`adaptatif`, `Manche.lisibilite`). Tests `tests/test_difficulte_adaptative.py`.
- **US-H3.26 Tableau des symptômes** : « Compléter la ligne » et « Trouver l'erreur » (`/symptomes/`), générés depuis la
  matrice du catalogue (cases indifférentes exclues), 0 à 3 erreurs (`tableau`). Tests `tests/test_tableau_symptomes.py`.
- **US-H3.27 Vrai / faux** : type de question éclair « vraifaux » (idées reçues des fiches mêlées à des affirmations de la
  matrice) ; correction courte, puis « Pourquoi ? » replié (suite de la correction + physique). Tests `tests/test_vrai_faux.py`.
- **US-H3.30 Recherche et fiches** (C) : `/recherche/` donne les pannes compatibles avec les tendances choisies
  (`logique/recherche.py`, partagée avec la grille des paires) ; `/fiches/` affiche les 11 fiches dépliées, imprimables
  en PDF par le navigateur. Tests `tests/test_recherche_fiches.py`.
- **US-H3.24 Temps virtuel** (G33) : dans les paires et l'examen, chaque geste coûte son temps de terrain (`temps_virtuel` :
  regarder 1, toucher 2, pince 3, manifold 10 puis 1 min par pression) au lieu de points ; étoiles à 35 et 20 min au
  plus ; durées provisoires « à valider par l'encadreur ». Tests `tests/test_temps_virtuel.py`. US-H3.25 reportée.
- **US-H4.2 P/T éclair** : jeu distinct (`/jeux/pt/`), 10 questions sur les tables P/T de tous les fluides (nœuds de
  `fluides_pt`, rosée côté BP, bulle côté HP), retour immédiat, étoiles à 5, 7 et 9. Tests `tests/test_jeu_pt.py`.
- **US-H4.3 Mise en service** : jeu distinct (`/jeux/mise-en-service/`), 7 gestes dans l'ordre du terrain
  (`donnees/mise_en_service.json`, vide et charge référencés au catalogue), moteur d'intervention d'US-H3.11.
  Tests `tests/test_mise_en_service.py`.
- **US-H4.4 Écran de surveillance** (G34) : jeu distinct (`/jeux/ecran/`), écran OLED du boîtier tiré des séries
  (« ---- » pour une mesure muette), 8 questions : signal, première action, mesure muette. Tests `tests/test_jeu_ecran.py`.
- **US-H3.29 Diagramme enthalpique** (G34) : table R404A générée par CoolProp (`outils/extraire_enthalpie.py --verifier`,
  Python avec CoolProp), cycle sain et cycle de la manche tracés en SVG côté serveur après la réponse. Tests `tests/test_diagramme_ph.py`.
- **US-H3.31 Hors ligne** : application installable (`/manifest.webmanifest`, `/sw.js`), pages déjà vues relisibles sans
  réseau, rien n'est joué hors ligne (G19) ; la déconnexion vide le cache. Tests `tests/test_hors_ligne.py`.
- **US-H4.5 Électricité du groupe** (G36) : jeu distinct (`/jeux/electricite/`), multimètre et pinces lus dans les séries,
  coupure selon les seuils de sûreté extraits du firmware, protections sourcées (`donnees/electricite.json`). Tests `tests/test_jeu_electricite.py`.
- **US-H4.6 Pose du boîtier** (G37) : jeu distinct (`/jeux/pose-du-boitier/`), 8 gestes ordonnés sur le moteur de la Mise en
  service (`PartieMES.jeu`), gestes sourcés dans `donnees/montage.json` + `montage_en.json`. Tests `tests/test_montage.py`.
- **US-H3.28 Mise en scène (légère, G38)** : la figure désigne les organes déjà touchés (rond plein) ou regardés (anneau),
  repères fixes sans animation. Tests `tests/test_mise_en_scene.py`.
- **Relecture et essai élèves** (DoD US-H3, critères 6 et 7) : `outils/dossier_relecture.py [--verifier]` génère
  `docs/relecture/relecture_encadreur.md` (tous les contenus « à valider », une case chacun) ; protocole d'essai dans
  `docs/relecture/protocole_essai_eleves.md`. Tests `tests/test_dossier_relecture.py`.

- **Catalogue en 4 entrées (G39)** : Enquêtes au capillaire, Quiz du technicien (`/quiz/`, regroupe les 5 quiz),
  Fluides, huiles et moteurs (US-H5) et Détendeur thermostatique à égalisation externe (US-H6), ces deux derniers
  « En préparation ». Vignettes SVG `anatomy` générées par `node outils/vignettes.mjs [--verifier]` dans
  `enquetes/static/enquetes/vignettes/` (un fichier par thème, chargé en différé). Tests `tests/test_catalogue_g39.py`.

- **US-H5.1 Données des fluides (G40)** : `python outils/extraire_fluides.py [--verifier]` (Python avec CoolProp,
  hors ligne) produit `donnees/fluides.json` depuis la liste de `donnees/fluides_huiles.json` (catégories, types,
  huiles, statut, sécurité, sourcés). Tests `tests/test_fluides_donnees.py`.

- **US-H5.9 Banc de sélection du compresseur (G41)** : `/jeux/fluides/banc/`. Points de fonctionnement générés par
  `python outils/extraire_selection.py [--verifier]` (CoolProp, ≈ 1 min) depuis `donnees/banc_selection.json` ;
  figure par `node outils/banc_figure.mjs [--verifier]` (SVG par thème dans `enquetes/static/enquetes/banc/`,
  ancrages du calque vivant dans `donnees/banc_figure.json`). Tests `tests/test_banc_selection.py`.

- **US-H5.6 Moteur et cheval-vapeur** : `/jeux/fluides/moteur/`, 8 questions (CV → W, courant, bornes C / R / S,
  bobinage coupé). Gros plan des bornes par `node outils/bornes_figure.mjs [--verifier]`. Tests `tests/test_jeu_moteur.py`.
- **US-H5.10 Types de compresseurs** (G43) : `/jeux/fluides/compresseurs/`, 8 questions (technologie : piston, rotatif,
  scroll, vis ; enveloppe : hermétique, semi-hermétique, ouvert ; organe repéré ; conduite si le moteur grille). Données
  sourcées `donnees/compresseurs_types.json` (à relire par l'encadreur) ; coupes par `node outils/compresseurs_types.mjs
  [--verifier]`. Tests `tests/test_jeu_compresseurs.py`.

## Déployer (PythonAnywhere)

Sur le serveur, `.env` à côté de `manage.py` (jamais dans git) :

```
DJANGO_SECRET_KEY=<générée sur le serveur>
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=fokouelectronic.pythonanywhere.com
```

Mises à jour : `bash ~/esp32-clim/jeu_web/deploy.sh` (pull, pip, migrate, collectstatic,
`check --deploy`, rechargement). Fichiers statiques : URL `/static/` → `~/esp32-clim/jeu_web/staticfiles`.

## E-mail (vérification et mot de passe oublié)

Comme electroschool : Gmail SMTP (seul autorisé sur le plan gratuit). Ajouter au `.env` du serveur
`EMAIL_HOST_USER` et `EMAIL_HOST_PASSWORD` (mot de passe d'application Google), saisis par l'utilisateur
lui-même, jamais dans git. Sans mot de passe, les e-mails partent dans le journal (console).
