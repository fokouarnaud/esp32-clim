"""US-H4.2 (PRD-8.9, P-19) : jeu « P/T éclair », distinct du jeu capillaire, sur tous les fluides de tables_fluides.h.

- Une partie = `pt.nb_questions` questions tirées d'une graine (NJ4) : pression relative → Tsat, ou Tsat → pression,
  au point de rosée (BP) ou de bulle (HP). Valeurs et distracteurs = nœuds de la table du firmware (NJ13).
- Étoiles selon les bonnes réponses (`pt.etoiles`) ; parties en SQLite (G19), meilleur score sur l'accueil."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.pt import etoiles_pt, question_pt
from enquetes.models import PartiePT

from .test_vues import _connecte

REGLES = {"nb_questions": 10, "nb_choix": 4, "ecart_noeuds": 1, "etoiles": [5, 7, 9],
          "plage_c": {"rosee": [-45, 10], "bulle": [20, 60]}}


def _q(g):
    return question_pt(g, donnees.catalogue(), REGLES)


def test_meme_graine_meme_question_et_tous_les_cas_sortent():
    assert _q(7) == _q(7)
    qs = [_q(g) for g in range(1, 400)]
    assert {q.sens for q in qs} == {"p_vers_t", "t_vers_p"}
    assert {q.cote for q in qs} == {"rosee", "bulle"}
    assert {q.fluide for q in qs} == set(donnees.catalogue()["fluides_pt"])


@pytest.mark.parametrize("g", range(1, 300))
def test_reponse_tiree_de_la_table_et_choix_distincts(g):
    q = _q(g)
    table = donnees.catalogue()["fluides_pt"][q.fluide]
    col = table["rosee_abs_bar" if q.cote == "rosee" else "bulle_abs_bar"]
    t = table["t_min_c"] + table["pas_c"] * q.noeud
    p_rel = col[q.noeud] - table["p_atm_bar"]
    assert p_rel > 0.05  # lisible au manomètre (bar relatif)
    bas, haut = REGLES["plage_c"][q.cote]  # terrain : rosée = évaporation (BP), bulle = condensation (HP)
    assert bas <= t <= haut
    if q.sens == "p_vers_t":
        assert q.reponse == str(round(t)) and q.donnee == round(p_rel, 2)
    else:
        assert q.reponse == f"{p_rel:.2f}" and q.donnee == round(t)
    assert len(q.choix) == len(set(q.choix)) == REGLES["nb_choix"] and q.reponse in q.choix


def test_etoiles_selon_le_score():
    assert [etoiles_pt(n, REGLES) for n in (0, 4, 5, 7, 9, 10)] == [0, 0, 1, 2, 3, 3]


def test_les_reglages_viennent_de_regles_jeu():
    assert donnees.regles()["pt"] == REGLES


# ------------------------------------------------------------------ vues
def _partie(client):
    r = client.post(reverse("pt_demarrer"))
    assert r.status_code == 302
    return PartiePT.objects.latest("debut")


@pytest.mark.django_db
def test_une_partie_complete_puis_le_bilan(client):
    client = _connecte(client)
    p = _partie(client)
    for k in range(REGLES["nb_questions"]):
        q = question_pt(p.graine + k, donnees.catalogue(), REGLES)
        client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse if k < 8 else "faux"})
    p.refresh_from_db()
    assert p.fin is not None and p.bonnes == 8 and p.etoiles == 2
    html = client.get(reverse("pt_partie", args=[p.pk])).content.decode()
    assert 'data-bonnes="8"' in html and "8 / 10" in html


@pytest.mark.django_db
def test_on_ne_repond_pas_deux_fois_a_la_meme_question(client):
    client = _connecte(client)
    p = _partie(client)
    q = question_pt(p.graine, donnees.catalogue(), REGLES)
    client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse, "rang": 0})
    client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse, "rang": 0})  # double appui
    p.refresh_from_db()
    assert len(p.reponses) == 1


@pytest.mark.django_db
def test_la_partie_d_un_autre_eleve_est_introuvable(client):
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_eleve_pt", email="autre_eleve_pt@exemple.cm", password="givre-capillaire-2026")
    p = PartiePT.objects.create(utilisateur=autre, graine=5)
    client = _connecte(client)
    assert client.get(reverse("pt_partie", args=[p.pk])).status_code == 404


@pytest.mark.django_db
def test_l_accueil_presente_le_jeu_pt_et_le_meilleur_score(client):
    client = _connecte(client)
    html = client.get(reverse("accueil")).content.decode()
    assert 'data-jeu="pt"' in html and reverse("pt") in html
    p = _partie(client)
    for k in range(REGLES["nb_questions"]):
        q = question_pt(p.graine + k, donnees.catalogue(), REGLES)
        client.post(reverse("pt_partie", args=[p.pk]), {"choix": q.reponse})
    assert "10 / 10" in client.get(reverse("pt")).content.decode()
