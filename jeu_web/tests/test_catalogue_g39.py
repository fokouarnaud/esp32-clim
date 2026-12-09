"""Catalogue en 4 entrées (G39) : Enquêtes au capillaire, Quiz du technicien, Fluides, huiles et moteurs,
Détendeur thermostatique à égalisation externe. Les quiz sont regroupés sur une page à part ; chaque entrée a une
vignette SVG anatomy, une par thème, chargée en différé (fluidité, NJ14) ; un jeu non livré reste au catalogue,
marqué « En préparation », sans lien."""
import gzip
import re
import subprocess
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

RACINE = Path(__file__).resolve().parents[1]
ORDRE = ["capillaire", "quiz", "fluides", "detendeur"]
QUIZ = {"pt": "pt", "mes": "mes", "ecran": "ecran", "elec": "elec", "montage": "montage"}


@pytest.fixture
def accueil(client, db):
    return client.get(reverse("accueil")).content.decode()


def _fiches(html):
    return {m.group(1): m.group(0) for m in re.finditer(r'<article class="jeu-fiche[^"]*" data-jeu="([a-z]+)".*?</article>', html, re.S)}


def test_quatre_entrees_dans_l_ordre(accueil):
    assert re.findall(r'<article class="jeu-fiche[^"]*" data-jeu="([a-z]+)"', accueil) == ORDRE


def test_chaque_entree_a_sa_vignette_svg_par_theme_chargee_en_differe(accueil):
    for cle, fiche in _fiches(accueil).items():
        assert re.search(rf'<source media="\(prefers-color-scheme: dark\)" srcset="/static/enquetes/vignettes/{cle}-sombre\.svg\?v=[0-9a-f]{{12}}"', fiche), cle
        img = re.search(r"<img [^>]*>", fiche).group(0)
        assert re.search(rf'src="/static/enquetes/vignettes/{cle}-clair\.svg\?v=[0-9a-f]{{12}}"', img)
        assert 'width="480" height="300"' in img and 'loading="lazy"' in img and 'decoding="async"' in img
        assert re.search(r'alt="[^"]{20,}"', img)
    assert "apercus/" not in accueil  # l'ancienne capture de la carte est retirée


@pytest.mark.parametrize("cle", ORDRE)
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_vignette_legere_et_statique(cle, theme):
    fichier = Path(finders.find(f"enquetes/vignettes/{cle}-{theme}.svg"))
    texte = fichier.read_text(encoding="utf-8")
    assert len(gzip.compress(texte.encode())) < 30_000  # poids transféré d'une vignette
    assert "<animate" not in texte and "@keyframes" not in texte.split("</style>", 1)[1]  # aucune animation (NJ14)
    assert 'role="img"' in texte and "aria-label=" in texte


def test_les_vignettes_sont_a_jour():
    sortie = subprocess.run(["node", str(RACINE / "outils" / "vignettes.mjs"), "--verifier"], capture_output=True, text=True)
    assert sortie.returncode == 0, sortie.stderr


def test_quiz_regroupes_sur_une_page(accueil, client):
    fiche = _fiches(accueil)["quiz"]
    assert f'href="{reverse("quiz")}"' in fiche
    for cle in QUIZ:
        assert f'data-jeu="{cle}"' not in accueil  # plus de carte séparée par quiz à l'accueil
    page = client.get(reverse("quiz")).content.decode()
    for cle, nom in QUIZ.items():
        assert f'data-quiz="{cle}"' in page and reverse(nom) in page


def test_jeux_en_preparation_sans_lien(accueil):
    fiches = _fiches(accueil)
    for cle in ("detendeur",):  # le jeu des fluides est ouvert depuis US-H5.2
        assert "En préparation" in fiches[cle]
        assert "<a " not in fiches[cle]
    assert "Détendeur thermostatique" in fiches["detendeur"] and "égalisation externe" in fiches["detendeur"]
