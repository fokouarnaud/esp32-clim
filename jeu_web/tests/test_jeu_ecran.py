"""US-H4.4 (PRD-8.9, P-31) : jeu « Écran de surveillance » (G34), distinct, sur l'écran OLED du boîtier (US-D2).

- L'écran montre T ambiance, HP, BP et l'état (normal / alarme Fx), tirés d'une série à un instant (graine, NJ4) ;
  une mesure invalide s'affiche « ---- », jamais 0 (US-A1 CA4).
- Questions : ce que signale l'écran, la première action (catalogue), ou en F10 la mesure muette (US-B3).
- Attendu = diagnostic du moteur sur la série (US-H3.1 CA3) ; aucun terme interne (CF-DDF) à l'écran."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.ecran import question_ecran, serie_ecran
from enquetes.logique.modele import CODES_CAS
from enquetes.models import PartieEcran

from .test_vues import _connecte

REGLES = {"nb_questions": 8, "nb_choix": 4, "etoiles": [4, 6, 8]}


def _q(g):
    return question_ecran(g, donnees.series()[0], donnees.catalogue(), REGLES)


def test_meme_graine_meme_question_tous_les_cas_et_types():
    assert _q(5) == _q(5)
    qs = [_q(g) for g in range(1, 300)]
    assert {q.cas for q in qs} == set(CODES_CAS)
    assert {q.type for q in qs} == {"sens", "action", "voie"}


@pytest.mark.parametrize("g", range(1, 120))
def test_ecran_fidele_a_la_serie_et_reponse_du_moteur(g):
    q = _q(g)
    serie = next(s for s in donnees.series()[0] if s.id == q.serie_id)
    e = next(x for x in serie.echantillons if x.t == q.instant_t)
    assert q.cas == serie.diagnostic_attendu
    for voie in ("T_AMB", "P_HP", "P_BP"):
        assert q.ecran[voie] == (None if voie in e.invalides else e.v[voie])
    assert q.ecran["etat"] == q.cas
    assert len(q.choix) == len(set(q.choix)) == REGLES["nb_choix"] and q.reponse in q.choix
    if q.type == "voie":
        assert q.cas == "F10" and q.reponse in e.invalides
    else:
        assert q.reponse == q.cas


def test_serie_sans_doublon():
    s = serie_ecran(9, donnees.series()[0], donnees.catalogue(), REGLES)
    assert len(s) == REGLES["nb_questions"] == len({(q.cas, q.type) for q in s})


def test_reglages_dans_regles_jeu():
    assert donnees.regles()["ecran"] == REGLES


# ------------------------------------------------------------------ vues
def _partie(client):
    assert client.post(reverse("ecran_demarrer")).status_code == 302
    return PartieEcran.objects.latest("debut")


@pytest.mark.django_db
def test_partie_complete_bilan_et_revision(client):
    client = _connecte(client)
    p = _partie(client)
    serie = serie_ecran(p.graine, donnees.series()[0], donnees.catalogue(), REGLES)
    for k, q in enumerate(serie):
        client.post(reverse("ecran_partie", args=[p.pk]), {"choix": q.reponse if k else "x", "rang": k})
    p.refresh_from_db()
    assert p.fin is not None and p.bonnes == 7 and p.etoiles == 2
    html = client.get(reverse("ecran_partie", args=[p.pk])).content.decode()
    assert "7 / 8" in html and html.split('class="pt-revoir', 1)[1].split("</ul>", 1)[0].count("<li") == 1


@pytest.mark.django_db
def test_l_ecran_affiche_les_mesures_et_jamais_un_zero_pour_une_voie_muette(client):
    client = _connecte(client)
    p = _partie(client)
    p.graine = next(g for g in range(1, 400) if serie_ecran(g, donnees.series()[0], donnees.catalogue(), REGLES)[0].cas == "F10")
    p.save()
    html = client.get(reverse("ecran_partie", args=[p.pk])).content.decode()
    ecran = html.split('class="oled', 1)[1].split("</div>", 1)[0]
    assert "----" in ecran and "F10" in ecran
    jeu = html.split('id="ecran"', 1)[1].split("</section>", 1)[0]
    assert "CF-DDF" not in jeu


@pytest.mark.django_db
def test_catalogue_et_isolation(client):
    client = _connecte(client)
    accueil = client.get(reverse("accueil")).content.decode()
    accueil = client.get(reverse("quiz")).content.decode()  # G39 : quiz regroupés
    assert 'data-quiz="ecran"' in accueil and "Écran de surveillance" in accueil
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_eleve_ec", email="autre_eleve_ec@exemple.cm", password="givre-capillaire-2026")
    p = PartieEcran.objects.create(utilisateur=autre, graine=3)
    assert client.get(reverse("ecran_partie", args=[p.pk])).status_code == 404
