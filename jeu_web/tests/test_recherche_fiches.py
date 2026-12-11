"""US-H3.30 (PRD-8.9, P-15, P-16, priorité C) : recherche par symptôme et fiches imprimables.

- CA : pannes compatibles lues dans la matrice générée (une case « indifférente » est compatible avec tout) ;
  les 11 fiches (NORMAL, F1–F10) générées depuis les JSON, sur une page imprimable (PDF par le navigateur)."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.modele import CODES_CAS
from enquetes.logique.recherche import compatibles

from .test_vues import _connecte


def _ligne(code):
    return next(d for d in donnees.catalogue()["defauts"] if d["code"] == code)["symptomes"]


def test_sans_critere_tout_est_compatible_sauf_f10():
    assert compatibles({}, donnees.catalogue()) == [c for c in CODES_CAS if c != "F10"]  # F10 : voie invalide seulement


def test_compatibles_suivent_la_matrice():
    cat = donnees.catalogue()
    for g in cat["grandeurs"]:
        for t in "HNB":
            res = compatibles({g: t}, cat)
            for c in CODES_CAS:
                if c == "F10":
                    attendu = False
                else:
                    attendu = t == "N" if c == "NORMAL" else _ligne(c)[g] in (t, "X")
                assert (c in res) == attendu, (g, t, c)


def test_sh_haut_et_sc_bas_designent_le_manque_de_fluide():
    res = compatibles({"SH": "H", "SC": "B"}, donnees.catalogue())
    assert "F1" in res and "F6" not in res and "NORMAL" not in res


@pytest.mark.django_db
def test_page_de_recherche(client):
    client = _connecte(client)
    html = client.get(reverse("recherche"), {"SH": "H", "SC": "B"}).content.decode()
    assert 'data-cas="F1"' in html and 'data-cas="F6"' not in html
    assert f'href="{reverse("fiches")}#fiche-F1"' in html


@pytest.mark.django_db
def test_critere_inconnu_ignore(client):
    client = _connecte(client)
    assert client.get(reverse("recherche"), {"SH": "Z", "XXX": "H"}).status_code == 200


@pytest.mark.django_db
def test_les_onze_fiches_imprimables_et_depliees(client):
    client = _connecte(client)
    html = client.get(reverse("fiches")).content.decode()
    for c in CODES_CAS:
        assert f'id="fiche-{c}"' in html
    import re
    fiches = re.sub(r'<dialog class="aide".*?</dialog>', "", html, flags=re.S)  # l'aide ne s'imprime pas
    balises = re.findall(r"<details[^>]*>", fiches)
    assert balises and all(b.endswith(" open>") for b in balises)  # tout est déplié pour l'impression
    assert donnees.fiches("fr")["F6"]["physique"].replace("'", "&#x27;") in html


@pytest.mark.django_db
def test_liens_depuis_la_carte(client):
    client = _connecte(client)
    html = client.get(reverse("carte")).content.decode()
    assert f'href="{reverse("recherche")}"' in html and f'href="{reverse("fiches")}"' in html
