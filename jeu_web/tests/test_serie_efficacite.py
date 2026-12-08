"""US-H3.20 (PRD-8.9, P-03) : série de bonnes réponses et efficacité, sur les questions éclair.

- CA : palier de série (bonus) et seuils dans regles_jeu.json ; efficacité en % ; aucun classement entre élèves (§3).
- G19 : chaque réponse est enregistrée en SQLite (table ReponseEclair), une seule fois par question (même graine) ;
  une réponse hors délai compte comme manquée : elle ne prolonge pas la série."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.serie import bilan_serie
from enquetes.models import ReponseEclair

from .test_questions_eclair import _q
from .test_vues import _connecte

REGLES = {"palier_serie": 5}


def test_la_serie_compte_les_bonnes_reponses_consecutives_les_plus_recentes():
    b = bilan_serie([True, True, False, True, True, True], REGLES)
    assert (b.courante, b.meilleure, b.justes, b.total) == (3, 3, 5, 6)
    assert b.efficacite == 83  # 5 / 6, arrondi au pour cent


def test_une_erreur_remet_la_serie_a_zero_mais_garde_la_meilleure():
    b = bilan_serie([True] * 7 + [False], REGLES)
    assert (b.courante, b.meilleure) == (0, 7)


def test_le_palier_est_atteint_a_chaque_multiple():
    assert bilan_serie([True] * 5, REGLES).palier is True
    assert bilan_serie([True] * 6, REGLES).palier is False
    assert bilan_serie([True] * 10, REGLES).palier is True
    assert bilan_serie([], REGLES).palier is False


def test_sans_reponse_pas_d_efficacite():
    b = bilan_serie([], REGLES)
    assert (b.courante, b.meilleure, b.total, b.efficacite) == (0, 0, 0, None)


def test_le_palier_vient_des_regles_du_jeu():
    assert donnees.regles()["eclair"]["palier_serie"] >= 2


# ------------------------------------------------------------------ vues
def _repondre(client, graine, juste=True):
    q = _q(graine)
    url = reverse("eclair_question", args=[graine])
    client.get(url)
    choix = q.reponse if juste else next(c for c in q.choix if c != q.reponse)
    return client.post(url, {"choix": choix}, HTTP_HX_REQUEST="true").content.decode()


@pytest.mark.django_db
def test_chaque_reponse_est_enregistree_une_seule_fois(client):
    client = _connecte(client)
    _repondre(client, 3)
    _repondre(client, 3, juste=False)  # même question rejouée : ne compte pas deux fois
    assert ReponseEclair.objects.count() == 1
    r = ReponseEclair.objects.get()
    assert r.graine == 3 and r.juste and not r.tardif and r.type == _q(3).type


@pytest.mark.django_db
def test_le_retour_montre_la_serie_et_l_efficacite(client):
    client = _connecte(client)
    for g in (1, 2):
        _repondre(client, g)
    html = _repondre(client, 4, juste=False)
    assert 'data-serie="0"' in html and 'data-efficacite="67"' in html
    html = _repondre(client, 5)
    assert 'data-serie="1"' in html and 'data-meilleure="2"' in html


@pytest.mark.django_db
def test_le_palier_de_serie_est_salue(client):
    client = _connecte(client)
    palier = donnees.regles()["eclair"]["palier_serie"]
    for g in range(1, palier):
        assert 'data-palier="oui"' not in _repondre(client, g)
    assert 'data-palier="oui"' in _repondre(client, palier)


@pytest.mark.django_db
def test_la_carte_affiche_sa_propre_serie_jamais_celle_des_autres(client):
    autre = get_user_model().objects.create_user("autre_eleve_q7", email="autre_eleve_q7@exemple.cm", password="givre-capillaire-2026")
    for g in range(1, 8):
        ReponseEclair.objects.create(utilisateur=autre, graine=g, type="tsat", juste=True, tardif=False)
    client = _connecte(client)
    _repondre(client, 9)
    html = client.get(reverse("carte")).content.decode()
    assert 'data-serie="1"' in html and 'data-meilleure="1"' in html and 'data-efficacite="100"' in html
    assert "autre_eleve_q7" not in html  # aucun classement, aucun autre élève


@pytest.mark.django_db
def test_la_carte_n_affiche_rien_avant_la_premiere_question(client):
    client = _connecte(client)
    assert "data-serie=" not in client.get(reverse("carte")).content.decode()


@pytest.mark.django_db
def test_effacer_la_progression_remet_la_serie_a_zero(client):
    client = _connecte(client)
    _repondre(client, 3)
    client.post(reverse("effacer"))
    assert not ReponseEclair.objects.exists()


@pytest.mark.django_db
def test_le_salut_du_palier_ne_se_repete_pas(client):
    client = _connecte(client)
    palier = donnees.regles()["eclair"]["palier_serie"]
    for g in range(1, palier + 1):
        html = _repondre(client, g)
    ligne = re.search(r'<p class="serie".*?</p>', html, re.S).group(0)
    assert re.sub(r"<[^>]+>", "", ligne).count("Série") == 1  # « Série de 5 ! », pas « Série de 5 ! Série 5 »
    carte = client.get(reverse("carte")).content.decode()
    assert 'data-palier="oui"' not in carte  # le salut se dit au moment de la réponse, pas sur la carte
