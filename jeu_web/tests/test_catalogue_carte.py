"""Accueil : la carte d'un jeu du catalogue réagit comme une carte cliquable (la vignette est testée dans
test_catalogue_g39.py) : toute la carte mène au jeu ; l'appui donne un retour, coupé quand l'utilisateur demande
moins d'animations (NJ3)."""
import re
from pathlib import Path

import pytest
from django.urls import reverse

STATIQUE = Path(__file__).resolve().parents[1] / "enquetes" / "static" / "enquetes"
CSS = (STATIQUE / "jeu.css").read_text(encoding="utf-8")


@pytest.fixture
def html(client, db):
    return client.get(reverse("accueil")).content.decode()


def _fiche(html):
    return re.search(r'<article class="jeu-fiche".*?</article>', html, re.S).group(0)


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
