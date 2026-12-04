#!/usr/bin/env bash
# Mise à jour du jeu sur PythonAnywhere : bash ~/esp32-clim/jeu_web/deploy.sh
# Secrets : ~/esp32-clim/jeu_web/.env (DJANGO_SECRET_KEY, DJANGO_DEBUG=0, DJANGO_ALLOWED_HOSTS), jamais dans git.
set -euo pipefail
cd "$(dirname "$0")"
VENV="${VENV:-$HOME/.virtualenvs/jeu}"
PY="$VENV/bin/python"

git pull --ff-only
"$VENV/bin/pip" install --quiet -r requirements.txt
"$PY" manage.py migrate --noinput
"$PY" manage.py compilemessages -l en --ignore=.venv >/dev/null 2>&1 || echo "compilemessages indisponible : le .mo versionné est utilisé"
"$PY" manage.py collectstatic --noinput --verbosity 0
"$PY" manage.py check --deploy --fail-level ERROR
touch "/var/www/${PA_DOMAIN:-fokouelectronic_pythonanywhere_com}_wsgi.py"
echo "Déploiement terminé."
