"""US-H3.12 : trois difficultés par panne (guidée, aidée, autonome). Logique pure, règles dans regles_jeu.json."""
import pytest

from enquetes import donnees
from enquetes.logique.intervention import aide, noter_intervention, procedure


@pytest.fixture(scope="module")
def proc(catalogue):
    return procedure("F1", catalogue, donnees.interventions())


@pytest.mark.parametrize("difficulte, plafond", [("guidee", 2), ("aidee", 2), ("autonome", 3)])
def test_seule_l_autonomie_donne_trois_etoiles(difficulte, plafond, regles):
    assert noter_intervention(0, regles, difficulte) == plafond


def test_le_plafond_s_applique_apres_les_erreurs(regles):
    assert noter_intervention(1, regles, "guidee") == 2
    assert noter_intervention(2, regles, "guidee") == 1


def test_le_deblocage_reste_a_deux_etoiles(regles):
    assert regles["etoiles_deblocage"] == 2
    assert noter_intervention(0, regles, "guidee") >= regles["etoiles_deblocage"]


def test_en_guide_la_consigne_du_prochain_geste_est_toujours_donnee(proc, regles):
    assert aide("guidee", proc, (), 0, regles) == proc[0].libelle
    assert aide("guidee", proc, (proc[0].code,), 0, regles) == proc[1].libelle


def test_en_aide_le_rappel_ne_vient_qu_apres_un_blocage(proc, regles):
    seuil = regles["difficultes"]["aidee"]["rappel_apres_erreurs"]
    assert aide("aidee", proc, (), seuil - 1, regles) is None
    assert aide("aidee", proc, (), seuil, regles) == proc[0].libelle


def test_en_autonome_aucune_aide(proc, regles):
    assert aide("autonome", proc, (), 99, regles) is None


def test_aucune_aide_une_fois_l_intervention_terminee(proc, regles):
    assert aide("guidee", proc, tuple(g.code for g in proc), 0, regles) is None


def test_une_difficulte_inconnue_est_refusee(regles):
    with pytest.raises(KeyError):
        noter_intervention(0, regles, "facile")


def test_un_bloc_difficultes_incoherent_est_signale(regles):
    from enquetes.logique.modele import valider_regles
    casse = dict(regles["difficultes"], autonome={"plafond_etoiles": 4, "aide": "aucune"})
    assert any(e.startswith("difficultes") for e in valider_regles(dict(regles, difficultes=casse)))
