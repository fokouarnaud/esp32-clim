"""Accueil : la carte d'un jeu du catalogue montre un aperçu réel du jeu et réagit comme une carte cliquable.

Aperçu = capture de la carte des niveaux, servie en local (aucun CDN), une par thème (<picture>, le navigateur n'en
charge qu'une) ; dimensions déclarées (pas de saut de mise en page) ; toute la carte mène au jeu ; survol et appui
donnent un retour, coupé quand l'utilisateur demande moins d'animations (NJ3)."""
import re
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

STATIQUE = Path(__file__).resolve().parents[1] / "enquetes" / "static" / "enquetes"
CSS = (STATIQUE / "jeu.css").read_text(encoding="utf-8")


@pytest.fixture
def html(client, db):
    return client.get(reverse("accueil")).content.decode()


def _fiche(html):
    return re.search(r'<article class="jeu-fiche".*?</article>', html, re.S).group(0)


def test_la_carte_montre_un_apercu_reel_du_jeu_dans_chaque_theme(html):
    fiche = _fiche(html)
    assert "<picture" in fiche
    assert re.search(r'<source media="\(prefers-color-scheme: dark\)" srcset="/static/enquetes/apercus/capillaire-sombre\.jpg\?v=[0-9a-f]{12}"', fiche)
    img = re.search(r"<img [^>]*>", fiche).group(0)
    assert re.search(r'src="/static/enquetes/apercus/capillaire-clair\.jpg\?v=[0-9a-f]{12}"', img)
    assert re.search(r'width="\d+" height="\d+"', img) and 'loading="lazy"' in img and 'decoding="async"' in img
    assert re.search(r'alt="[^"]{20,}"', img)  # l'aperçu dit ce qu'il montre
    for nom in ("capillaire-clair.jpg", "capillaire-sombre.jpg"):
        fichier = finders.find(f"enquetes/apercus/{nom}")
        assert fichier and Path(fichier).stat().st_size < 150_000


def test_toute_la_carte_mene_au_jeu(html):
    fiche = _fiche(html)
    assert re.search(r'<a class="bouton bouton-principal jeu-lien" href="[^"]+"', fiche)
    assert re.search(r"\.jeu-lien::after\s*\{[^}]*inset:\s*0", CSS)  # la zone cliquable couvre la carte
    # ...et reste au-dessus de l'aperçu pendant tout le geste (sinon appui sur l'image, relâchement sur le lien :
    # le clic part vers l'article et le lien ne s'ouvre pas)
    assert re.search(r"\.jeu-lien::after\s*\{[^}]*z-index:\s*1", CSS)
    assert re.search(r"\.jeu-apercu[^{]*\{[^}]*pointer-events:\s*none", CSS)
    # un filter ou un transform sur le lien en ferait le bloc conteneur de ::after : la zone se réduirait au bouton
    # dès le survol (.bouton-principal:hover a un filter, .bouton:active un transform)
    assert re.search(r"\.jeu-fiche \.jeu-lien[^{]*\{[^}]*filter:\s*none[^}]*transform:\s*none", CSS)


def test_aucun_effet_au_survol_mais_focus_et_appui_visibles():
    """Consigne : carte du catalogue sans effet au survol. Le focus clavier (NJ3) et l'appui restent signalés,
    l'appui est coupé quand l'utilisateur demande moins d'animations."""
    assert not re.search(r"\.jeu-fiche:hover", CSS)
    assert re.search(r"\.jeu-fiche:focus-within[^{]*\{[^}]*(outline|box-shadow)", CSS)
    assert re.search(r"\.jeu-fiche:active[^{]*\{[^}]*transform", CSS)
    reduit = re.search(r"@media \(prefers-reduced-motion: reduce\)\s*\{[^@]*\.jeu-fiche[^@]*?transform:\s*none", CSS)
    assert reduit


def test_un_seul_jeu_occupe_toute_la_rangee():
    assert "repeat(auto-fit" in re.search(r"\.catalogue-liste\s*\{[^}]*\}", CSS).group(0)
