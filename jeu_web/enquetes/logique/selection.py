"""Banc de sélection du compresseur (US-H5.9, G41) : juger un choix fluide / huile / plage / CV.

Le point de fonctionnement est lu dans selection.json (CoolProp, hors ligne, NJ15) ; les seuils dans
banc_selection.json ; le seuil de coupure HP vient de la sûreté du firmware (catalogue.json). Rien n'est calculé ici
en dehors des comparaisons."""
from __future__ import annotations

from dataclasses import dataclass, field

CONSEQUENCES = ("trop_petit", "trop_gros", "hp_coupure", "hors_plage", "huile", "bp_vide", "retour_huile",
                "condenseur", "capillaire")


@dataclass(frozen=True)
class Choix:
    fluide: str
    huile: str
    plage: str
    cv: str


@dataclass(frozen=True)
class Consequence:
    code: str
    valeurs: dict = field(default_factory=dict, hash=False)


def point_de(choix: Choix, selection: dict) -> dict:
    return next(p for p in selection["points"]
                if (p["fluide"], p["plage"], p["cv"]) == (choix.fluide, choix.plage, choix.cv))


def choix_valide(choix: Choix, banc: dict, fluides_huiles: dict) -> bool:
    return (choix.fluide in banc["fluides"] and choix.plage in banc["plages"] and choix.cv in banc["puissances_cv"]
            and choix.huile in fluides_huiles["huiles"])


def consequences(choix: Choix, banc: dict, selection: dict, fluides_huiles: dict, catalogue: dict) -> list[Consequence]:
    p, ref = point_de(choix, selection), point_de(Choix(**banc["origine"]), selection)
    s, a = banc["seuils"], banc["armoire"]
    sortie = []
    if p["t_armoire_c"] > a["t_consigne_c"] + s["ecart_consigne_c"]:
        sortie.append(Consequence("trop_petit", {"t": p["t_armoire_c"], "consigne": a["t_consigne_c"]}))
    elif p["temps_marche"] < s["temps_marche_min"]:
        sortie.append(Consequence("trop_gros", {"marche": p["temps_marche"], "te": p["t_evap_c"]}))
    hp_max = catalogue["surete"]["hp_max_bar"]
    if p["hp_bar"] > hp_max:
        sortie.append(Consequence("hp_coupure", {"hp": p["hp_bar"], "max": hp_max}))
    if not p["dans_plage"]:
        pl = banc["plages"][choix.plage]
        sortie.append(Consequence("hors_plage", {"te": p["t_evap_c"], "min": pl["t_evap_min_c"], "max": pl["t_evap_max_c"],
                                                 "plage": choix.plage}))
    if choix.huile not in fluides_huiles["fluides"][choix.fluide]["huiles"]:
        sortie.append(Consequence("huile", {"categorie": fluides_huiles["fluides"][choix.fluide]["categorie"]}))
    if p["bp_bar"] < s["bp_min_bar"]:
        sortie.append(Consequence("bp_vide", {"bp": p["bp_bar"]}))
    if p["vitesse_aspiration_m_s"] < banc["aspiration"]["v_min_montee_m_s"]:
        sortie.append(Consequence("retour_huile", {"v": p["vitesse_aspiration_m_s"], "min": banc["aspiration"]["v_min_montee_m_s"]}))
    e = s["ecart_dimensionnement"]
    if p["rejet_condenseur_w"] > ref["rejet_condenseur_w"] * (1 + e):
        sortie.append(Consequence("condenseur", {"rejet": p["rejet_condenseur_w"], "ref": ref["rejet_condenseur_w"]}))
    if choix.fluide != banc["origine"]["fluide"] or abs(p["debit_g_s"] / ref["debit_g_s"] - 1) > e:
        sortie.append(Consequence("capillaire", {"debit": p["debit_g_s"], "ref": ref["debit_g_s"]}))
    return sortie
