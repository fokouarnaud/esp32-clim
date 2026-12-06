"""US-H3.13 : instruments réalistes. Logique pure (aucun dessin) : quel instrument pour quelle voie, où pointe
l'aiguille, quelle double échelle de température (à titre indicatif) et quel texte sur l'afficheur.

CA2 : la valeur affichée est celle du relevé (même arrondi, même unité que le texte).
CA3 : manomètres en bar relatif ; échelle de température lue dans la table du firmware (rosée côté BP, bulle côté HP).
"""
import pytest

from enquetes.logique.atelier import tsat_appli
from enquetes.logique.instruments import (
    INSTRUMENT_DE, angle_aiguille, echelle_pression, echelle_temperature, regle_instrument,
)
from enquetes.logique.modele import valider_regles


def test_chaque_voie_de_la_trousse_a_son_instrument():
    assert INSTRUMENT_DE == {
        "P_BP": "manometre_bp", "P_HP": "manometre_hp",
        "T_ASP": "pince_thermo", "T_LIQ": "pince_thermo", "T_REF": "pince_thermo",
        "T_ACO": "thermometre", "T_AMB": "thermometre",
        "I_CMP": "pince_amperemetrique", "I_VEV": "pince_amperemetrique",
        "U_SEC": "multimetre",
    }


def test_les_reglages_des_instruments_sont_dans_regles_jeu(regles, catalogue):
    i = regles["instruments"]
    assert i["manometre_bp"]["min_bar"] < 0 < i["manometre_bp"]["max_bar"] < i["manometre_hp"]["max_bar"]
    assert valider_regles(regles, fluides=tuple(catalogue["fluides_pt"])) == []


@pytest.mark.parametrize("casse", [
    {"balayage_deg": 400}, {"pas_temperature_c": 0}, {"fluide_echelle": "R999"},
    {"manometre_bp": {"min_bar": 5, "max_bar": 1, "pas_majeur_bar": 1, "pas_mineur_bar": 0.5}},
])
def test_des_reglages_incoherents_sont_refuses(regles, casse):
    r = {**regles, "instruments": {**regles["instruments"], **casse}}
    assert valider_regles(r, fluides=("R404A",)) != []


# ------------------------------------------------------------------ aiguille
def test_l_aiguille_part_du_minimum_et_finit_au_maximum():
    assert angle_aiguille(-1, -1, 10, 270) == 0
    assert angle_aiguille(10, -1, 10, 270) == 270
    assert angle_aiguille(4.5, -1, 10, 270) == pytest.approx(135)


def test_l_aiguille_bute_hors_echelle_et_reste_au_repos_sans_valeur():
    assert angle_aiguille(99, -1, 10, 270) == 270
    assert angle_aiguille(-5, -1, 10, 270) == 0
    assert angle_aiguille(None, -1, 10, 270) == 0


# ------------------------------------------------------------------ échelles
def test_l_echelle_de_pression_a_ses_majeures_et_ses_mineures():
    e = echelle_pression(-1, 10, 1, 0.5, 270)
    majeures = [g for g in e if g["majeure"]]
    assert [g["bar"] for g in majeures] == list(range(-1, 11))
    assert len(e) == 23 and e[0]["angle"] == 0 and e[-1]["angle"] == 270
    hp = echelle_pression(-1, 35, 5, 1, 270)  # majeures sur les multiples du pas, comme un vrai cadran
    assert [g["bar"] for g in hp if g["majeure"]] == [0, 5, 10, 15, 20, 25, 30, 35]


def test_l_echelle_de_temperature_suit_la_table_du_firmware(catalogue):
    table = catalogue["fluides_pt"]["R404A"]
    bp = echelle_temperature(table, "rosee", -1, 10, 270, 10)
    assert [g["t"] for g in bp] == [-50, -40, -30, -20, -10, 0, 10, 20]
    for g in bp:  # chaque repère se relit dans l'appli P/T à la même pression (même table, même interpolation)
        assert tsat_appli(table, "rosee", g["bar"]) == pytest.approx(g["t"], abs=1e-6)
    hp = echelle_temperature(table, "bulle", -1, 35, 270, 10)
    assert hp[-1]["t"] == 60 and all(0 <= g["angle"] <= 270 for g in hp)


def test_regle_instrument_rassemble_ce_que_dessine_un_manometre(regles, catalogue):
    m = regle_instrument("P_BP", regles["instruments"], catalogue["fluides_pt"])
    assert m["type"] == "manometre_bp" and m["cote"] == "rosee" and m["fluide"] == "R404A"
    assert m["pression"] and m["temperature"]
    assert regle_instrument("I_CMP", regles["instruments"], catalogue["fluides_pt"]) == {"type": "pince_amperemetrique"}
