"""US-H3.22 (PRD-8.9, P-17) : pré-test et post-test, côté élève seulement.

- CA : examen court daté (`apprentissage.nb_manches_test` manches), résultats sous identifiant seulement ; export CSV
  (`;`, décimale `.`) de ses propres tests.
- Option retenue le 08/12/2026 : chaque élève ne voit et n'exporte que ses tests (aucun export formateur avant la
  validation de l'encadreur, US-H3.14) ; un test ne compte pas comme l'examen EX (pas d'étoiles d'examen)."""
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.apprentissage import EN_TETE_CSV_TESTS, exporter_tests_csv, gain
from enquetes.models import Examen, Manche, ResultatNiveau
from enquetes.services import enquete

from .test_vues import _connecte


def test_le_gain_est_l_ecart_en_points_entre_post_et_pre():
    assert gain(33, 67) == 34 and gain(50, 40) == -10
    assert gain(None, 67) is None and gain(33, None) is None


def test_export_csv_des_tests():
    lignes = [{"date": "2026-12-08", "type": "pre", "score_pct": 33.3, "bonnes": 2, "total": 6, "duree_s": 412}]
    texte = exporter_tests_csv(lignes, "eleve")
    assert texte.splitlines() == [EN_TETE_CSV_TESTS, "2026-12-08;eleve;pre;33.3;2;6;412"]


def test_la_taille_du_test_vient_des_regles_du_jeu():
    n = donnees.regles()["apprentissage"]["nb_manches_test"]
    assert 3 <= n < donnees.regles()["nb_manches_examen"]  # « examen court »


# ------------------------------------------------------------------ vues
def _passer(client, type_, juste=True):
    r = client.post(reverse("test_apprentissage", args=[type_]))
    assert r.status_code == 302
    ex = Examen.objects.filter(test=type_).latest("debut")
    for _ in range(len(ex.ordre)):
        m = ex.manches.filter(fin__isnull=True).get()
        cas = enquete(m).tiree.diagnostic_attendu
        rep = cas if juste else ("F2" if cas != "F2" else "F3")
        client.post(reverse("reponse", args=[m.pk]), {"defaut": rep, "action": "x"})
    ex.refresh_from_db()
    return ex


@pytest.mark.django_db
def test_le_pre_test_est_un_examen_court_qui_ne_donne_pas_d_etoiles_d_examen(client):
    client = _connecte(client)
    ex = _passer(client, "pre")
    assert ex.fin is not None and len(ex.ordre) == donnees.regles()["apprentissage"]["nb_manches_test"]
    assert not ResultatNiveau.objects.filter(niveau_code="EX").exists()


@pytest.mark.django_db
def test_le_pre_test_se_passe_une_seule_fois(client):
    client = _connecte(client)
    _passer(client, "pre")
    client.post(reverse("test_apprentissage", args=["pre"]))
    assert Examen.objects.filter(test="pre").count() == 1


@pytest.mark.django_db
def test_pas_de_post_test_sans_pre_test(client):
    client = _connecte(client)
    client.post(reverse("test_apprentissage", args=["post"]))
    assert not Examen.objects.filter(test="post").exists()


@pytest.mark.django_db
def test_type_inconnu_refuse(client):
    client = _connecte(client)
    assert client.post(reverse("test_apprentissage", args=["final"])).status_code == 404


@pytest.mark.django_db
def test_la_carte_montre_le_pre_test_puis_le_gain(client):
    client = _connecte(client)
    html = client.get(reverse("carte")).content.decode()
    assert f'action="{reverse("test_apprentissage", args=["pre"])}"' in html
    _passer(client, "pre", juste=False)
    html = client.get(reverse("carte")).content.decode()
    assert 'data-pre="0"' in html and f'action="{reverse("test_apprentissage", args=["post"])}"' in html
    _passer(client, "post", juste=True)
    html = client.get(reverse("carte")).content.decode()
    assert 'data-pre="0"' in html and 'data-post="100"' in html and 'data-gain="100"' in html


@pytest.mark.django_db
def test_le_bilan_du_post_test_donne_le_gain(client):
    client = _connecte(client)
    _passer(client, "pre", juste=False)
    ex = _passer(client, "post")
    html = client.get(reverse("bilan", args=[ex.pk])).content.decode()
    assert "Post-test" in html and 'data-gain="100"' in html


@pytest.mark.django_db
def test_export_csv_ne_contient_que_ses_propres_tests(client):
    autre = get_user_model().objects.create_user("autre_eleve_q8", email="autre_eleve_q8@exemple.cm", password="givre-capillaire-2026")
    Examen.objects.create(utilisateur=autre, graine=1, ordre=["F1"], test="pre")
    client = _connecte(client)
    _passer(client, "pre")
    r = client.get(reverse("tests_csv"))
    texte = r.content.decode()
    assert r["Content-Type"].startswith("text/csv")
    assert texte.splitlines()[0] == EN_TETE_CSV_TESTS
    assert len(texte.splitlines()) == 2 and ";eleve;pre;100;" in texte
    assert "autre_eleve_q8" not in texte


@pytest.mark.django_db
def test_un_test_en_cours_reprend_la_ou_il_en_est(client):
    client = _connecte(client)
    client.post(reverse("test_apprentissage", args=["pre"]))
    m = Manche.objects.latest("debut")
    r = client.post(reverse("test_apprentissage", args=["pre"]))
    assert r["Location"] == reverse("manche", args=[m.pk])


@pytest.mark.django_db
def test_la_manche_d_un_test_dit_pre_test_et_non_examen(client):
    client = _connecte(client)
    client.post(reverse("test_apprentissage", args=["pre"]))
    m = Manche.objects.latest("debut")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert "Pré-test : manche 1 sur" in html and "Examen : manche" not in html
