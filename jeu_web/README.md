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
