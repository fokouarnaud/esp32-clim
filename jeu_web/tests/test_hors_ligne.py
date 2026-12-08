"""US-H3.31 (PRD-8.9, P-18, priorité C) : application web installable, pages déjà vues relisibles sans réseau.

- CA : manifeste + service worker servis par le site (aucun CDN) ; cache des pages vues (GET) et des fichiers
  statiques ; aucune progression hors SQLite (G19) : rien n'est joué hors ligne, les envois (POST) partent toujours
  au serveur ; la déconnexion vide le cache du téléphone (pages d'un compte sur un appareil partagé)."""
import json
import re

import pytest
from django.urls import reverse

from .test_vues import _connecte


@pytest.mark.django_db
def test_manifeste_installable(client):
    r = client.get(reverse("manifeste"))
    assert r.status_code == 200 and r["Content-Type"].startswith("application/manifest+json")
    m = json.loads(r.content)
    assert m["start_url"] == "/" and m["scope"] == "/" and m["display"] == "standalone"
    assert m["name"] and m["short_name"] and m["lang"] == "fr"
    tailles = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= tailles
    for i in m["icons"]:
        from django.contrib.staticfiles import finders
        assert i["src"].startswith("/static/") and finders.find(i["src"].removeprefix("/static/"))  # servi par le site
    assert "http" not in json.dumps(m)  # aucune ressource externe


@pytest.mark.django_db
def test_manifeste_en_anglais(client):
    client.post(reverse("set_language"), {"language": "en"})
    assert json.loads(client.get(reverse("manifeste")).content)["lang"] == "en"


@pytest.mark.django_db
def test_service_worker_a_la_racine(client):
    r = client.get(reverse("service_worker"))
    assert r.status_code == 200 and r["Content-Type"].startswith("text/javascript")
    assert r["Service-Worker-Allowed"] == "/" and "no-cache" in r["Cache-Control"]
    js = r.content.decode()
    assert reverse("service_worker") == "/sw.js"
    assert 'request.method !== "GET"' in js  # les envois ne sont jamais mis en cache ni rejoués
    assert "HX-Request" in js  # fragments htmx non mis en cache
    for exclu in ("/compte/", "/admin/", "/i18n/"):
        assert exclu in js
    assert reverse("hors_ligne") in js
    assert not re.search(r"https?://", js)


@pytest.mark.django_db
def test_la_version_du_cache_suit_les_fichiers_statiques(client):
    js = client.get(reverse("service_worker")).content.decode()
    assert re.search(r'const VERSION = "[0-9a-f]{8,}"', js)


@pytest.mark.django_db
def test_page_hors_ligne_courte_et_publique(client):
    r = client.get(reverse("hors_ligne"))
    html = r.content.decode()
    assert r.status_code == 200 and "data-hors-ligne-page" in html
    assert "bandeau-hors-ligne" not in html  # la page le dit déjà : pas de répétition
    assert "firmware" not in html.lower() and "CF-DDF" not in html


@pytest.mark.django_db
def test_chaque_page_declare_le_manifeste_et_le_bandeau(client):
    client = _connecte(client)
    html = client.get(reverse("accueil")).content.decode()
    assert f'rel="manifest" href="{reverse("manifeste")}"' in html
    assert re.search(r'<p class="bandeau-hors-ligne"[^>]*hidden', html)


@pytest.mark.django_db
def test_la_deconnexion_vide_le_cache_du_telephone(client):
    client = _connecte(client)
    r = client.post(reverse("deconnexion"))
    assert '"cache"' in r["Clear-Site-Data"] and '"storage"' in r["Clear-Site-Data"]


def test_le_script_enregistre_le_service_worker():
    from pathlib import Path
    js = (Path(__file__).resolve().parent.parent / "enquetes/static/enquetes/jeu.js").read_text(encoding="utf-8")
    assert 'serviceWorker.register("/sw.js")' in js and '"offline"' in js and '"online"' in js


def test_l_enregistrement_passe_avant_tout_retour_anticipe():
    """Régression : placé en fin de script, il ne s'exécutait que sur les pages à figure."""
    from pathlib import Path
    js = (Path(__file__).resolve().parent.parent / "enquetes/static/enquetes/jeu.js").read_text(encoding="utf-8")
    assert js.index('serviceWorker.register("/sw.js")') < js.index("if (!conteneur || !donnees) return;")
