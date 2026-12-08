"""US-H3.21 (PRD-8.9, P-05) CA1 : révision espacée des pannes ratées.

Une panne ratée (mauvais défaut, en niveau ou à l'examen) revient à J+1, puis J+3, puis J+7 (intervalles dans
regles_jeu.json) ; réussie à l'échéance, elle passe à l'intervalle suivant, puis sort de la file ; ratée encore, elle
repart au premier intervalle. Stockage SQLite (G19, table Revision). La carte montre « À revoir aujourd'hui ».
Le CA2 (« tournée surprise », priorité C) n'est pas couvert ici."""
import datetime as dt

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.revision import EtatRevision, a_revoir, apres_reponse, niveau_du_cas
from enquetes.models import Manche, Revision
from enquetes.services import enquete

from .test_vues import _connecte, jouer

J0 = dt.date(2026, 12, 8)
INTERVALLES = [1, 3, 7]


def test_une_panne_ratee_revient_le_lendemain():
    e = apres_reponse(None, False, J0, INTERVALLES)
    assert e == EtatRevision(rang=0, prochaine=J0 + dt.timedelta(days=1), ratees=1)


def test_une_panne_reussie_sans_historique_n_entre_pas_dans_la_file():
    assert apres_reponse(None, True, J0, INTERVALLES) is None


def test_reussie_a_l_echeance_elle_passe_a_l_intervalle_suivant_puis_sort():
    e = apres_reponse(None, False, J0, INTERVALLES)
    j1 = J0 + dt.timedelta(days=1)
    e = apres_reponse(e, True, j1, INTERVALLES)
    assert (e.rang, e.prochaine) == (1, j1 + dt.timedelta(days=3))
    j4 = j1 + dt.timedelta(days=3)
    e = apres_reponse(e, True, j4, INTERVALLES)
    assert (e.rang, e.prochaine) == (2, j4 + dt.timedelta(days=7))
    assert apres_reponse(e, True, j4 + dt.timedelta(days=7), INTERVALLES) is None  # acquise


def test_rejouee_avant_l_echeance_rien_ne_change():
    e = apres_reponse(None, False, J0, INTERVALLES)
    assert apres_reponse(e, True, J0, INTERVALLES) == e


def test_ratee_de_nouveau_elle_repart_au_debut():
    e = apres_reponse(None, False, J0, INTERVALLES)
    e = apres_reponse(e, True, J0 + dt.timedelta(days=1), INTERVALLES)
    e = apres_reponse(e, False, J0 + dt.timedelta(days=4), INTERVALLES)
    assert e == EtatRevision(rang=0, prochaine=J0 + dt.timedelta(days=5), ratees=2)


def test_la_file_du_jour_ne_garde_que_les_pannes_dues_les_plus_anciennes_d_abord():
    etats = {"F1": EtatRevision(0, J0, 1), "F6": EtatRevision(1, J0 - dt.timedelta(days=2), 1),
             "F3": EtatRevision(0, J0 + dt.timedelta(days=1), 1)}
    assert a_revoir(etats, J0) == ["F6", "F1"]


def test_chaque_cas_a_son_niveau():
    assert niveau_du_cas("F6") == "N6" and niveau_du_cas("F10") == "N10" and niveau_du_cas("NORMAL") == "N0"


def test_les_intervalles_viennent_des_regles_du_jeu():
    assert donnees.regles()["revision"]["intervalles_j"] == INTERVALLES


# ------------------------------------------------------------------ base et carte
def _repondre_faux(client, code):
    m = jouer(client, code)
    cas = enquete(m).tiree.diagnostic_attendu
    faux = "F2" if cas != "F2" else "F3"
    client.post(reverse("reponse", args=[m.pk]), {"defaut": faux, "action": "x"})
    return cas


@pytest.mark.django_db
def test_une_paire_ratee_entre_dans_la_file_en_base(client):
    client = _connecte(client)
    cas = _repondre_faux(client, "P1")
    r = Revision.objects.get()
    assert r.cas_code == cas and r.rang == 0 and r.ratees == 1
    assert r.prochaine_date > dt.date.today() - dt.timedelta(days=1)


@pytest.mark.django_db
def test_la_carte_montre_les_pannes_a_revoir_aujourd_hui(client):
    client = _connecte(client)
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.get(username="eleve")
    Revision.objects.create(utilisateur=u, cas_code="F6", rang=0, prochaine_date=dt.date.today(), ratees=1)
    Revision.objects.create(utilisateur=u, cas_code="F3", rang=0, prochaine_date=dt.date.today() + dt.timedelta(days=2),
                            ratees=1)
    jouer(client, "P1")  # ouvre N0–N10 (prérequis supposés réussis)
    html = client.get(reverse("carte")).content.decode()
    assert 'class="revision-jour"' in html
    assert f'action="{reverse("jouer", args=["N6"])}"' in html
    assert 'data-cas="F3"' not in html  # pas encore due
    bloc = html.split('class="revision-jour"')[1].split("</section>")[0]
    assert "Panne n° 6" in bloc and "Capillaire" not in bloc  # la révision ne dévoile pas la réponse


@pytest.mark.django_db
def test_sans_panne_due_pas_de_file(client):
    client = _connecte(client)
    assert 'class="revision-jour"' not in client.get(reverse("carte")).content.decode()


@pytest.mark.django_db
def test_effacer_la_progression_vide_la_file(client):
    client = _connecte(client)
    _repondre_faux(client, "P1")
    client.post(reverse("effacer"))
    assert not Revision.objects.exists()


@pytest.mark.django_db
def test_une_manche_d_examen_ratee_entre_aussi_dans_la_file(client):
    client = _connecte(client)
    client.post(reverse("examen"))
    m = Manche.objects.latest("debut")
    cas = enquete(m).tiree.diagnostic_attendu
    faux = "F2" if cas != "F2" else "F3"
    client.post(reverse("reponse", args=[m.pk]), {"defaut": faux, "action": "x"})
    assert Revision.objects.filter(cas_code=cas).exists()


@pytest.mark.django_db
def test_normal_rate_se_revise_a_l_atelier_n0(client):
    client = _connecte(client)
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.get(username="eleve")
    Revision.objects.create(utilisateur=u, cas_code="NORMAL", rang=0, prochaine_date=dt.date.today(), ratees=1)
    html = client.get(reverse("carte")).content.decode()
    assert f'action="{reverse("jouer", args=["N0"])}"' in html.split('class="revision-jour"')[1]
