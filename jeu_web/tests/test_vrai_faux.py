"""US-H3.27 (PRD-8.9, P-28, P-29) : idées reçues en vrai / faux, explication à deux niveaux.

- CA : chaque idée reçue des fiches devient un vrai / faux ; correction courte puis « Pourquoi ? » qui déplie la fiche.
- Les idées reçues sont toutes fausses : pour que « faux » ne se devine pas, elles sont mêlées à des affirmations
  tirées de la matrice (vraies ou fausses, NJ13). Type « vraifaux » des questions éclair : série et efficacité (US-H3.20)."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.eclair import idees_recues

from .test_questions_eclair import _q
from .test_vues import _connecte

GRAINES = range(1, 801)


def _vf():
    return [q for q in (_q(g) for g in GRAINES) if q.type == "vraifaux"]


def test_chaque_idee_recue_des_fiches_est_posee():
    posees = {q.cible["cas"] for q in _vf() if q.cible["source"] == "idee"}
    assert posees == set(idees_recues()) and len(posees) >= 10


def test_une_idee_recue_est_toujours_fausse_et_la_matrice_tranche_le_reste():
    cat = {d["code"]: d["symptomes"] for d in donnees.catalogue()["defauts"]}
    vraies = 0
    for q in _vf():
        assert q.choix == ("vrai", "faux")
        if q.cible["source"] == "idee":
            assert q.reponse == "faux"
        else:
            c = q.cible
            attendu = "vrai" if cat[c["cas"]][c["grandeur"]] == c["tendance"] else "faux"
            assert q.reponse == attendu and cat[c["cas"]][c["grandeur"]] in "HB"
            vraies += q.reponse == "vrai"
    assert vraies > 0  # « faux » ne se devine pas


@pytest.mark.django_db
def test_correction_courte_puis_pourquoi_deplie_la_fiche(client):
    client = _connecte(client)
    q = next(q for q in _vf() if q.cible["source"] == "idee")
    url = reverse("eclair_question", args=[q.graine])
    html = client.get(url).content.decode()
    affirmation = donnees.fiches("fr")[q.cible["cas"]]["idee_recue"]["affirmation"]
    assert affirmation.replace("'", "&#x27;") in html
    html = client.post(url, {"choix": "faux"}, HTTP_HX_REQUEST="true").content.decode()
    correction = donnees.fiches("fr")[q.cible["cas"]]["idee_recue"]["correction"]
    courte = correction.split(". ")[0]
    assert courte.replace("'", "&#x27;") in html.split("<details")[0]  # correction courte visible
    assert '<details class="eclair-pourquoi">' in html and "Pourquoi ?" in html


@pytest.mark.django_db
def test_affirmation_de_matrice_vraie(client):
    client = _connecte(client)
    q = next(q for q in _vf() if q.cible["source"] == "matrice" and q.reponse == "vrai")
    url = reverse("eclair_question", args=[q.graine])
    client.get(url)
    html = client.post(url, {"choix": "vrai"}, HTTP_HX_REQUEST="true").content.decode()
    assert 'data-juste="oui"' in html and '<details class="eclair-pourquoi">' in html


@pytest.mark.django_db
def test_le_retour_ne_repete_pas_le_choix_a_deux_options(client):
    client = _connecte(client)
    q = next(q for q in _vf() if q.reponse == "faux")
    url = reverse("eclair_question", args=[q.graine])
    client.get(url)
    html = client.post(url, {"choix": "vrai"}, HTTP_HX_REQUEST="true").content.decode()
    assert "Vous avez choisi" not in html and "était « Faux »" in html
