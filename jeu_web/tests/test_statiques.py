"""Fichiers statiques versionnés en production : un CSS ou un JS modifié change de nom, le navigateur
ne peut donc pas garder l'ancienne copie en cache (figures interactives périmées en ligne)."""
import os
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _production(tmp_path, *commande):
    env = {**os.environ, "DJANGO_DEBUG": "0", "DJANGO_SECRET_KEY": "x" * 30 + "abcdefghijklmnopqrstuvwxyz0123",
           "DJANGO_STATIC_ROOT": str(tmp_path / "staticfiles"), "DJANGO_DB_PATH": str(tmp_path / "db.sqlite3")}
    return subprocess.run([sys.executable, "manage.py", *commande], cwd=RACINE, env=env,
                          capture_output=True, text=True, timeout=120)


def test_en_production_css_et_js_portent_l_empreinte_de_leur_contenu(tmp_path):
    collecte = _production(tmp_path, "collectstatic", "--noinput", "-v", "0")
    assert collecte.returncode == 0, collecte.stderr[-800:]
    r = _production(tmp_path, "shell", "-v", "0", "-c",
                    "from django.templatetags.static import static as s; "
                    "print(s('enquetes/jeu.js'), s('enquetes/jeu.css'), s('enquetes/kit.css'))")
    assert r.returncode == 0, r.stderr[-800:]
    urls = r.stdout.split()
    assert len(urls) == 3 and all(re.search(r"\.[0-9a-f]{12}\.(js|css)$", u) for u in urls), urls
    assert all((tmp_path / "staticfiles" / u.removeprefix("/static/")).exists() for u in urls)
