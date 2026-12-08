"""US-H3.23 (PRD-8.9, P-04, priorité C) : difficulté adaptative.

CA : l'instant de la série est choisi selon l'écart au seuil max(k·σ, plancher) ; les attendus restent ceux du moteur.
- Marge d'un instant = rapport écart / seuil du symptôme le plus faible (0 si aucun symptôme : NORMAL, F10).
- Après une manche ratée (0 étoile) au même niveau : instant « lisible » (tiers des marges les plus fortes) ;
  après `adaptatif.fenetre` manches à 3 étoiles : instant « subtil » (tiers des marges les plus faibles).
- Examens et tests (US-H3.7, US-H3.22) ne s'adaptent jamais : la mesure reste équitable."""
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.adaptatif import choisir_lisibilite, marge
from enquetes.logique.manche import tirer_manche
from enquetes.logique.modele import niveau
from enquetes.models import Manche
from enquetes.services import enquete

from .test_vues import _connecte, jouer

REGLES = {"fenetre": 2, "part": 0.34}


def _contexte():
    series, reference = donnees.series()
    return series, reference, donnees.catalogue()["moteur"]


def test_la_lisibilite_suit_les_dernieres_manches_du_niveau():
    assert choisir_lisibilite([], REGLES) == ""
    assert choisir_lisibilite([3, 0], REGLES) == "lisible"
    assert choisir_lisibilite([1, 3, 3], REGLES) == "subtil"
    assert choisir_lisibilite([3, 2], REGLES) == ""
    assert choisir_lisibilite([3], REGLES) == ""  # pas assez de manches


def test_marge_nulle_sans_symptome_et_superieure_a_1_sinon():
    series, reference, moteur = _contexte()
    normal = next(s for s in series if s.scenario_code == "NORMAL")
    f1 = next(s for s in series if s.scenario_code == "F1")
    assert marge(normal.echantillons[0].g, reference, moteur) == 0
    assert all(marge(e.g, reference, moteur) > 1 for e in f1.echantillons)


@pytest.mark.parametrize("code", ["N1", "N3", "N7", "P1", "P5"])
def test_lisible_donne_des_marges_plus_fortes_que_subtil_et_les_memes_attendus(code):
    series, reference, moteur = _contexte()
    n = niveau(code)
    for graine in range(1, 40):
        base = tirer_manche(n, series, graine)
        lis = tirer_manche(n, series, graine, "lisible", reference, moteur, REGLES["part"])
        sub = tirer_manche(n, series, graine, "subtil", reference, moteur, REGLES["part"])
        assert base.diagnostic_attendu == lis.diagnostic_attendu == sub.diagnostic_attendu  # attendus du moteur
        assert base.serie_id == lis.serie_id == sub.serie_id
        assert marge(lis.grandeurs, reference, moteur) >= marge(sub.grandeurs, reference, moteur)


def test_meme_graine_meme_lisibilite_meme_manche():
    series, reference, moteur = _contexte()
    n = niveau("N6")
    a = tirer_manche(n, series, 77, "subtil", reference, moteur, REGLES["part"])
    b = tirer_manche(n, series, 77, "subtil", reference, moteur, REGLES["part"])
    assert a == b


def test_les_regles_adaptatives_sont_dans_regles_jeu():
    r = donnees.regles()["adaptatif"]
    assert r["fenetre"] >= 2 and 0 < r["part"] <= 0.5


# ------------------------------------------------------------------ vues
def _finir(client, m, juste):
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas if juste else ("F2" if cas != "F2" else "F3"), "action": "x"})


@pytest.mark.django_db
def test_apres_une_erreur_la_manche_suivante_est_lisible(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    _finir(client, m, juste=False)
    client.post(reverse("jouer", args=["P1"]))
    suivante = Manche.objects.filter(niveau_code="P1", fin__isnull=True).get()
    assert suivante.lisibilite == "lisible"
    assert enquete(suivante).tiree.diagnostic_attendu in niveau("P1").cas_possibles


@pytest.mark.django_db
def test_les_reussites_d_un_autre_eleve_ne_comptent_pas(client):
    autre = get_user_model().objects.create_user("autre_eleve_q9", email="autre_eleve_q9@exemple.cm", password="givre-capillaire-2026")
    for _ in range(3):
        Manche.objects.create(utilisateur=autre, niveau_code="P1", graine=1, etoiles=3, fin="2026-12-08T10:00:00Z")
    client = _connecte(client)
    jouer(client, "P1")
    assert Manche.objects.filter(utilisateur__username="eleve").get().lisibilite == ""


@pytest.mark.django_db
def test_l_examen_ne_s_adapte_jamais(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    _finir(client, m, juste=False)
    client.post(reverse("examen"))
    assert Manche.objects.filter(niveau_code="EX").get().lisibilite == ""


@pytest.mark.django_db
def test_la_manche_dit_en_une_ligne_qu_elle_est_adaptee(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    assert 'class="lisibilite"' not in client.get(reverse("manche", args=[m.pk])).content.decode()
    m.lisibilite = "lisible"
    m.save()
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert 'class="lisibilite" data-lisibilite="lisible"' in html
