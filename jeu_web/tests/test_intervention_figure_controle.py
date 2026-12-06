"""US-H3.11 (point 2) : gestes joués sur la figure et tournée de contrôle après la réparation. Logique pure.

PRD-8.8 : « l'élève exécute la procédure du catalogue, geste par geste et dans l'ordre, sur la figure » ;
CA4 : « la remise en service se prouve par une tournée de contrôle sur la série NORMAL : les grandeurs comparées
reviennent dans max(k·σ, plancher) ».
"""
import pytest

from enquetes import donnees
from enquetes.logique.etat_figure import etat_figure
from enquetes.logique.intervention import (
    ARMOIRE, attendus_controle, corriger_controle, etat_figure_intervention, gestes_par_organe, procedure,
)
from enquetes.logique.modele import CODES_ORGANES


@pytest.fixture(scope="module")
def proc_f6(catalogue):
    return procedure("F6", catalogue, donnees.interventions())


# ------------------------------------------------------------------ la figure suit la réparation
def test_la_figure_montre_la_panne_tant_que_la_procedure_n_est_pas_finie(proc_f6):
    faits = tuple(g.code for g in proc_f6[:-1])
    assert etat_figure_intervention("F6", proc_f6, faits) == etat_figure("F6")


def test_la_figure_redevient_saine_une_fois_la_procedure_finie(proc_f6):
    faits = tuple(g.code for g in proc_f6)
    assert etat_figure_intervention("F6", proc_f6, faits) == etat_figure("NORMAL")


# ------------------------------------------------------------------ gestes rangés par organe de la figure
def test_les_gestes_sont_ranges_par_organe_dans_l_ordre_de_la_figure(proc_f6):
    groupes = gestes_par_organe(proc_f6)
    organes = [o for o, _ in groupes]
    assert organes == sorted(organes, key=lambda o: (CODES_ORGANES + (ARMOIRE,)).index(o))
    assert {"MANIFOLD", "FDS", "CAP"} <= set(organes)
    assert sum(len(g) for _, g in groupes) == len(proc_f6)


def test_un_geste_sans_organe_va_dans_le_groupe_armoire(catalogue):
    p = procedure("F3", catalogue, donnees.interventions())
    groupes = dict(gestes_par_organe(p))
    assert {g.code for g in groupes[ARMOIRE]} == {"CONSIGNER", "DECONSIGNER"}


# ------------------------------------------------------------------ tournée de contrôle
def _normal(jeu_series):
    return next(s for s in jeu_series[0] if s.scenario_code == "NORMAL").echantillons[0].g


def test_sur_la_serie_normal_toutes_les_grandeurs_attendues_sont_egales(jeu_series, catalogue, regles):
    att = attendus_controle(_normal(jeu_series), jeu_series[1], catalogue["moteur"], regles["intervention"]["controle"])
    assert att == {g: "N" for g in regles["intervention"]["controle"]}


def test_la_remise_en_service_est_juste_si_tout_est_mesure_et_bien_juge():
    att = {"BP": "N", "SH": "N"}
    c = corriger_controle({"BP", "SH"}, {"BP": "N", "SH": "N"}, att)
    assert c.juste and c.manquantes == () and c.fausses == ()


def test_une_grandeur_non_mesuree_empeche_de_conclure():
    c = corriger_controle({"BP"}, {"BP": "N", "SH": "N"}, {"BP": "N", "SH": "N"})
    assert not c.juste and c.manquantes == ("SH",)


def test_un_jugement_faux_est_signale():
    c = corriger_controle({"BP", "SH"}, {"BP": "N", "SH": "H"}, {"BP": "N", "SH": "N"})
    assert not c.juste and c.fausses == ("SH",)


def test_un_jugement_absent_compte_comme_faux():
    c = corriger_controle({"BP", "SH"}, {"BP": "N"}, {"BP": "N", "SH": "N"})
    assert not c.juste and c.fausses == ("SH",)
