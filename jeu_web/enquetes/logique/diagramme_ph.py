"""Diagramme P-h (US-H3.29, G34) : cycle sain et cycle en panne, construits côté serveur.

Enthalpies de saturation et capacités thermiques lues dans la table R404A générée par CoolProp hors ligne
(donnees/enthalpie_r404a.json) ; le cycle part des grandeurs du firmware sur la série : BP et HP (Tsat), SH, SC,
DT_REF, et des pressions relatives mesurées. Vapeur surchauffée et liquide sous-refroidi : h ≈ h_sat ± cp · écart
(estimation au voisinage de la saturation, dite comme telle à l'écran). Détente isenthalpique : h4 = h3."""
from __future__ import annotations


def _a_t(table: dict, t: float, cle: str) -> float:
    lignes = table["lignes"]
    t = min(max(t, lignes[0]["t_c"]), lignes[-1]["t_c"])
    for a, b in zip(lignes, lignes[1:]):
        if a["t_c"] <= t <= b["t_c"]:
            x = (t - a["t_c"]) / (b["t_c"] - a["t_c"])
            return a[cle] + x * (b[cle] - a[cle])
    return lignes[-1][cle]


def cycle(echantillon, table: dict, p_atm: float) -> dict:
    g, v = echantillon.g, echantillon.v
    t_ev, t_cd = g["BP"], g["HP"]
    p_ev, p_cd = v["P_BP"] + p_atm, v["P_HP"] + p_atm
    h1 = _a_t(table, t_ev, "h_vap_kj") + _a_t(table, t_ev, "cp_vap_kj") * g["SH"]
    h2 = _a_t(table, t_cd, "h_vap_kj") + _a_t(table, t_cd, "cp_vap_kj") * g["DT_REF"]
    h3 = _a_t(table, t_cd, "h_liq_kj") - _a_t(table, t_cd, "cp_liq_kj") * g["SC"]
    return {"points": [(h1, p_ev), (h2, p_cd), (h3, p_cd), (h3, p_ev)], "sh": g["SH"], "sc": g["SC"],
            "t_ev": t_ev, "t_cd": t_cd}


def dome(table: dict) -> dict:
    return {"liquide": [(l["h_liq_kj"], l["p_bulle_abs_bar"]) for l in table["lignes"]],
            "vapeur": [(l["h_vap_kj"], l["p_rosee_abs_bar"]) for l in table["lignes"]]}
