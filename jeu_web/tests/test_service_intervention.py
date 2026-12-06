"""US-H3.11 / US-H3.12 : service qui relie la logique d'intervention aux tables Intervention et GesteJoue."""
import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from enquetes import donnees
from enquetes.logique.intervention import procedure
from enquetes.models import GesteJoue, Manche
from enquetes.service_intervention import conclure_controle, demarrer_intervention, jouer, mesurer_controle, phase

pytestmark = pytest.mark.django_db


def _manche(niveau="N1", defaut="F1", fin=True):
    u, _ = get_user_model().objects.get_or_create(username="eleve", defaults={"email": "eleve@exemple.cm"})
    return Manche.objects.create(utilisateur=u, niveau_code=niveau, graine=7, defaut_choisi=defaut,
                                 fin=timezone.now() if fin else None)


def _proc(code):
    return procedure(code, donnees.catalogue(), donnees.interventions())


CONTROLE = donnees.regles()["intervention"]["controle"]


def _reparer(i, code):
    r = None
    for g in _proc(code):
        r = jouer(i, g.code)
    return r


def _controler(i, jugement="N"):
    for g in CONTROLE:
        mesurer_controle(i, g)
    return conclure_controle(i, {g: jugement for g in CONTROLE})


# ------------------------------------------------------------------ démarrage
def test_un_bon_diagnostic_ouvre_l_intervention():
    i = demarrer_intervention(_manche(), "guidee")
    assert i.difficulte == "guidee" and i.fin is None


def test_redemarrer_rend_la_meme_intervention():
    m = _manche()
    assert demarrer_intervention(m) == demarrer_intervention(m)


@pytest.mark.parametrize("kwargs", [{"defaut": "F6"}, {"fin": False}])
def test_pas_d_intervention_sur_un_mauvais_diagnostic_ou_une_manche_en_cours(kwargs):
    with pytest.raises(ValueError):
        demarrer_intervention(_manche(**kwargs))


def test_pas_d_intervention_sur_un_cycle_sain():
    with pytest.raises(ValueError):  # NORMAL : rien à réparer
        demarrer_intervention(_manche("N0", "NORMAL"))


def test_chaque_panne_des_niveaux_n1_a_n10_s_ouvre_a_l_intervention():
    for k in range(1, 11):
        assert demarrer_intervention(_manche(f"N{k}", f"F{k}")).fin is None


def test_une_difficulte_inconnue_est_refusee():
    with pytest.raises(ValueError):
        demarrer_intervention(_manche(), "facile")


# ------------------------------------------------------------------ gestes
def test_chaque_geste_est_enregistre_avec_son_rang_accepte_ou_non():
    i = demarrer_intervention(_manche())
    p = _proc("F1")
    r1 = jouer(i, p[1].code)  # trop tôt : le manifold n'est pas raccordé
    r2 = jouer(i, p[0].code)
    assert (r1.accepte, r2.accepte) == (False, True)
    assert r1.explication == p[1].explication_erreur
    assert list(i.gestes.values_list("rang", "geste_code", "accepte")) == [
        (1, p[1].code, False), (2, p[0].code, True)]


def test_finir_les_gestes_ouvre_la_tournee_de_controle_sans_clore():
    i = demarrer_intervention(_manche("N6", "F6"))
    r = _reparer(i, "F6")
    i.refresh_from_db()
    assert r.terminee is False and phase(i) == "controle" and i.fin is None


def test_la_tournee_juste_clot_avec_trois_etoiles_et_remise_en_service():
    i = demarrer_intervention(_manche("N6", "F6"))
    _reparer(i, "F6")
    c = _controler(i)
    i.refresh_from_db()
    assert c.juste and phase(i) == "terminee"
    assert i.fin is not None and i.etoiles == 3 and i.remise_en_service_ok is True
    assert sorted(i.mesures_controle) == sorted(CONTROLE)


def test_conclure_sans_avoir_tout_mesure_est_refuse_et_coute_une_etoile():
    i = demarrer_intervention(_manche("N6", "F6"))
    _reparer(i, "F6")
    mesurer_controle(i, CONTROLE[0])
    c = conclure_controle(i, {g: "N" for g in CONTROLE})
    assert not c.juste and set(c.manquantes) == set(CONTROLE[1:])
    assert phase(i) == "controle"
    assert i.gestes.last().geste_code == "CONTROLE" and i.gestes.last().accepte is False
    _controler(i)
    i.refresh_from_db()
    assert i.etoiles == 2


def test_un_jugement_faux_est_refuse():
    i = demarrer_intervention(_manche("N6", "F6"))
    _reparer(i, "F6")
    c = _controler(i, "H")
    assert not c.juste and set(c.fausses) == set(CONTROLE) and phase(i) == "controle"


def test_pas_de_mesure_de_controle_avant_la_fin_des_gestes():
    i = demarrer_intervention(_manche("N6", "F6"))
    with pytest.raises(ValueError):
        mesurer_controle(i, CONTROLE[0])


def test_une_grandeur_hors_de_la_tournee_est_refusee():
    i = demarrer_intervention(_manche("N6", "F6"))
    _reparer(i, "F6")
    with pytest.raises(ValueError):
        mesurer_controle(i, "U_SEC")


def test_les_erreurs_de_gestes_coutent_des_etoiles_a_la_cloture():
    i = demarrer_intervention(_manche("N3", "F3"))
    jouer(i, _proc("F3")[-1].code)  # déconsigner d'emblée : refusé
    _reparer(i, "F3")
    _controler(i)
    i.refresh_from_db()
    assert i.etoiles == 2


def test_en_guide_l_etoile_est_plafonnee_et_la_consigne_suit():
    i = demarrer_intervention(_manche("N5", "F5"), "guidee")
    p = _proc("F5")
    assert jouer(i, p[0].code).aide == p[1].libelle
    for g in p[1:]:
        r = jouer(i, g.code)
    assert r.aide is None
    _controler(i)
    i.refresh_from_db()
    assert i.etoiles == 2


def test_en_aide_le_rappel_arrive_apres_les_erreurs_consecutives():
    i = demarrer_intervention(_manche(), "aidee")
    p = _proc("F1")
    seuil = donnees.regles()["difficultes"]["aidee"]["rappel_apres_erreurs"]
    for k in range(seuil):
        r = jouer(i, p[-1].code)
    assert r.aide == p[0].libelle
    assert jouer(i, p[0].code).aide is None  # un geste juste remet le compteur à zéro


def test_on_ne_joue_plus_de_geste_une_fois_la_procedure_finie():
    i = demarrer_intervention(_manche("N6", "F6"))
    _reparer(i, "F6")
    with pytest.raises(ValueError):
        jouer(i, "RACCORDER_MANIFOLD")
    _controler(i)
    with pytest.raises(ValueError):
        conclure_controle(i, {g: "N" for g in CONTROLE})
    assert GesteJoue.objects.filter(intervention=i).count() == len(_proc("F6"))
