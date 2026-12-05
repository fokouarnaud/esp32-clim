"""Page 404 du jeu (US-H3.8) : propre au site, en français et en anglais, avec une sortie claire.

DEBUG doit être faux : sinon Django affiche sa page technique au lieu de templates/404.html.
"""
import re

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

ADRESSE = "/niveau-qui-n-existe-pas/"


@pytest.fixture
def production(settings):
    settings.DEBUG = False


def _page(client, **entetes):
    r = client.get(ADRESSE, **entetes)
    assert r.status_code == 404
    return r.content.decode()


@pytest.mark.django_db
def test_la_page_404_est_celle_du_jeu_en_francais(client, production):
    html = _page(client)
    assert '<html lang="fr"' in html
    assert re.search(r"<h1[^>]*>\s*Page introuvable\s*</h1>", html)
    assert f'href="{reverse("accueil")}"' in html and "Retour à l'accueil" in html
    assert ADRESSE in html  # l'adresse demandée est rappelée (échappée par le gabarit)
    assert '<meta name="robots" content="noindex">' in html
    assert "<title>Page introuvable" in html


@pytest.mark.django_db
def test_la_page_404_parle_anglais_si_le_navigateur_le_demande(client, production):
    html = _page(client, HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9")
    assert '<html lang="en"' in html
    assert re.search(r"<h1[^>]*>\s*Page not found\s*</h1>", html)
    assert "Back to home" in html and "Page introuvable" not in html


@pytest.mark.django_db
def test_la_page_404_suit_la_langue_choisie_dans_le_jeu(client, production):
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    assert "Page not found" in _page(client)


@pytest.mark.django_db
def test_un_eleve_connecte_peut_reprendre_le_jeu_depuis_la_404(client, production):
    u = get_user_model().objects.create_user("eleve404", "eleve404@exemple.org", "mot-de-passe-solide-404")
    client.force_login(u)
    html = _page(client)
    assert f'href="{reverse("carte")}"' in html and "Reprendre le jeu" in html


@pytest.mark.django_db
def test_un_visiteur_ne_voit_pas_le_lien_vers_le_jeu(client, production):
    assert "Reprendre le jeu" not in _page(client)


@pytest.mark.django_db
def test_l_illustration_est_accessible_et_suit_le_theme(client, production):
    html = _page(client)
    svg = re.search(r"<svg[^>]*class=\"erreur-figure\".*?</svg>", html, re.S)
    assert svg, "illustration absente"
    svg = svg.group(0)
    assert 'aria-hidden="true"' in svg  # décorative : le titre h1 porte le sens
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", svg)  # couleurs par variables CSS, lisibles en clair et en sombre


@pytest.mark.django_db
def test_l_adresse_demandee_est_echappee(client, production):
    r = client.get("/<script>alert(1)</script>/")
    assert r.status_code == 404
    assert "<script>alert(1)</script>" not in r.content.decode()


def test_l_animation_de_l_aiguille_respecte_la_reduction_des_mouvements():
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes" / "jeu.css").read_text(encoding="utf-8")
    assert re.search(r"@media \(prefers-reduced-motion: no-preference\) \{\s*\.ef-aiguille \{ animation:", css)
    assert ".ef-aiguille { animation" not in css.split("@media (prefers-reduced-motion: no-preference)")[0]
