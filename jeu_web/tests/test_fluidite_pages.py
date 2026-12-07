"""US-H3.32 (fluidité, priorité absolue, NJ14) : des pages légères, une figure téléchargée une seule fois.

Constat du 07/12/2026 : la figure anatomy (≈ 285 Ko de SVG) était recopiée dans le HTML de chaque page
(accueil, carte, manche, résultat, intervention) : ≈ 296 Ko par page, retéléchargés à chaque clic.
La figure est identique partout (l'état propre à la page vit dans le JSON « etat-figure ») : elle est donc servie
une fois, à une adresse versionnée par son empreinte, avec un cache d'un an."""
import re

import pytest
from django.urls import reverse

from enquetes.presentation import figure_empreinte, figure_svg

from .test_vues import _connecte, jouer

pytestmark = pytest.mark.django_db
PLAFOND_HTML = 60_000  # octets, HTML non compressé d'une page (la figure n'y est plus)


@pytest.fixture
def client(client):
    return _connecte(client)


def _pages(client):
    m0 = jouer(client, "N0")
    m1 = jouer(client, "P1")
    client.post(reverse("reponse", args=[m1.pk]), {"defaut": "F1", "action": "x"})
    return {"accueil": reverse("accueil"), "carte": reverse("carte"), "manche N0": reverse("manche", args=[m0.pk]),
            "manche P1": reverse("manche", args=[jouer(client, "P1").pk]),
            "résultat": reverse("resultat", args=[m1.pk])}


def test_aucune_page_ne_recopie_la_figure(client):
    for nom, url in _pages(client).items():
        html = client.get(url).content.decode()
        assert 'class="iso-svg"' not in html, nom
        assert len(html.encode()) <= PLAFOND_HTML, f"{nom} : {len(html.encode())} octets"


def test_chaque_page_designe_la_figure_versionnee_et_reserve_sa_place(client):
    html = client.get(reverse("carte")).content.decode()
    m = re.search(r'<div class="scene-figure" data-figure data-src="([^"]+)"', html)
    assert m and m.group(1) == reverse("figure", args=[figure_empreinte()])
    assert 'id="etat-figure"' in html  # l'état de la page reste dans la page (léger)


def test_la_figure_est_servie_une_fois_avec_un_cache_d_un_an(client):
    r = client.get(reverse("figure", args=[figure_empreinte()]))
    assert r.status_code == 200 and r["Content-Type"].startswith("image/svg+xml")
    assert "immutable" in r["Cache-Control"] and "max-age=31536000" in r["Cache-Control"]
    assert r.content.decode() == figure_svg()


def test_une_ancienne_empreinte_renvoie_vers_la_figure_actuelle(client):
    r = client.get(reverse("figure", args=["000000000000"]))
    assert r.status_code == 301 and r["Location"] == reverse("figure", args=[figure_empreinte()])


def test_la_figure_reste_accessible_sans_compte(client):
    client.logout()
    assert client.get(reverse("figure", args=[figure_empreinte()])).status_code == 200


def test_la_place_de_la_figure_est_reservee_a_sa_vraie_proportion(client):
    """Pas de saut de mise en page pendant le téléchargement (CLS < 0,1) : la boîte prend la proportion du cadrage
    réel du SVG (viewBox), écrite dans la page ; les contrôles ajoutés ensuite ont leur place réservée en CSS."""
    from django.conf import settings
    vb = re.search(r'viewBox="([^"]+)"', figure_svg()).group(1).split()
    html = client.get(reverse("carte")).content.decode()
    assert f'style="aspect-ratio: {vb[2]} / {vb[3]}"' in html
    css = (settings.BASE_DIR / "enquetes" / "static" / "enquetes" / "jeu.css").read_text(encoding="utf-8")
    assert re.search(r"\.scene:has\(> \[data-figure\]:empty\)::after", css)


def test_sqlite_tronque_son_journal_au_lieu_de_le_recreer(tmp_path):
    """US-H3.32 : à chaque écriture (ouvrir un indice), le commit SQLite dominait le temps serveur (≈ 70 %).
    journal_mode=TRUNCATE évite de recréer le fichier journal ; synchronous reste FULL (aucune perte de sûreté)."""
    import sqlite3
    from django.conf import settings
    init = settings.DATABASES["default"]["OPTIONS"]["init_command"]
    base = sqlite3.connect(tmp_path / "essai.sqlite3")
    base.executescript(init)
    assert base.execute("PRAGMA journal_mode").fetchone()[0].lower() == "truncate"
    assert base.execute("PRAGMA synchronous").fetchone()[0] == 2  # FULL


def test_un_indice_demande_montre_tout_de_suite_qu_il_est_parti():
    """Réponse à un appui ≤ 200 ms (US-H3.32 CA1) : la réponse réseau peut être plus longue en 4G, mais le bouton
    touché change d'aspect dès l'appui (classe htmx-request posée par htmx sur le formulaire) ; un second appui est ignoré."""
    from django.conf import settings
    css = (settings.BASE_DIR / "enquetes" / "static" / "enquetes" / "jeu.css").read_text(encoding="utf-8")
    regle = re.search(r"\.htmx-request \.choix\s*\{([^}]*)\}", css)
    assert regle and "pointer-events: none" in regle.group(1)
    assert re.search(r"\.htmx-request \.choix-cout::after\s*\{", css)


def test_une_page_de_manche_tient_dans_150_ko_compresses_hors_figure(client):
    """US-H3.32 CA1 : HTML + CSS + JS d'une page ≤ 150 Ko une fois compressés (PythonAnywhere sert en gzip)."""
    import gzip
    from django.conf import settings
    html = client.get(reverse("manche", args=[jouer(client, "P1").pk])).content
    total = len(gzip.compress(html))
    for chemin in re.findall(rb'(?:src|href)="/static/([^"?]+\.(?:css|js))', html):
        fichier = settings.BASE_DIR / "enquetes" / "static" / chemin.decode().removeprefix("enquetes/").join(["enquetes/", ""])
        total += len(gzip.compress(fichier.read_bytes()))
    assert total <= 150 * 1024, f"{total // 1024} Ko"
