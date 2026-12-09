"""US-H5.9 (G41) : banc de sélection du compresseur. Points de fonctionnement calculés hors ligne par CoolProp
(selection.json) ; la page ne fait que lire et juger. Seuil HP = sûreté du firmware (catalogue.json)."""
import json
from pathlib import Path

import pytest

from enquetes import donnees
from enquetes.logique.selection import CONSEQUENCES, Choix, consequences, point_de

DONNEES = Path(__file__).resolve().parents[1] / "donnees"
BANC = json.loads((DONNEES / "banc_selection.json").read_text(encoding="utf-8"))
SEL = json.loads((DONNEES / "selection.json").read_text(encoding="utf-8"))
ORIGINE = Choix(**BANC["origine"])


def _c(**k):
    return consequences(Choix(**{**BANC["origine"], **k}), BANC, SEL, donnees.fluides_huiles(), donnees.catalogue())


def test_chaque_combinaison_a_son_point():
    attendus = {(f, pl, cv) for f in BANC["fluides"] for pl in BANC["plages"] for cv in BANC["puissances_cv"]}
    assert {(p["fluide"], p["plage"], p["cv"]) for p in SEL["points"]} == attendus
    assert SEL["source"].startswith("CoolProp")


def test_le_groupe_d_origine_n_a_aucune_consequence():
    assert _c() == []
    p = point_de(ORIGINE, SEL)
    assert p["t_armoire_c"] == BANC["armoire"]["t_consigne_c"] and p["dans_plage"]


def test_trop_petit_l_armoire_ne_descend_pas():
    assert "trop_petit" in [c.code for c in _c(cv="1/4")]


def test_trop_gros_cycles_courts_et_hp_coupee():
    codes = [c.code for c in _c(cv="1")]
    assert "trop_gros" in codes and "hp_coupure" in codes and "condenseur" in codes and "capillaire" in codes


def test_plage_hbp_en_froid_negatif():
    assert "hors_plage" in [c.code for c in _c(plage="HBP")]


def test_huile_minerale_avec_un_hfc():
    assert "huile" in [c.code for c in _c(huile="MIN")]
    assert "huile" not in [c.code for c in _c(fluide="R290", huile="MIN")]


def test_r134a_bp_sous_vide():
    assert "bp_vide" in [c.code for c in _c(fluide="R134a")]


def test_retour_d_huile_lu_dans_le_tableau():
    p = point_de(Choix(**{**BANC["origine"], "cv": "1/4"}), SEL)
    codes = [c.code for c in _c(cv="1/4")]
    assert ("retour_huile" in codes) == (p["vitesse_aspiration_m_s"] < BANC["aspiration"]["v_min_montee_m_s"])


@pytest.mark.parametrize("p", SEL["points"], ids=lambda p: f'{p["fluide"]}-{p["plage"]}-{p["cv"]}')
def test_codes_connus_et_valeurs_physiques(p):
    assert -60 < p["t_evap_c"] < p["t_armoire_c"] < p["t_cond_c"]
    assert 0 < p["temps_marche"] <= 1 and p["courant_a"] > 0
    for c in consequences(Choix(p["fluide"], "POE", p["plage"], p["cv"]), BANC, SEL, donnees.fluides_huiles(), donnees.catalogue()):
        assert c.code in CONSEQUENCES
