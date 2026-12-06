"""Instruments du technicien (US-H3.13) : logique pure, sans dessin.

Manomètres du manifold (bar relatif) avec double échelle de température « à titre indicatif » lue dans la table du
firmware (rosée côté BP, bulle côté HP : la même que l'appli P/T, qui seule fait foi pour la Tsat, G23) ; pinces et
multimètre à afficheur numérique (le texte de l'afficheur est celui du relevé, CA2).
"""
from __future__ import annotations

import math

from .atelier import COLONNE

INSTRUMENT_DE = {
    "P_BP": "manometre_bp", "P_HP": "manometre_hp",
    "T_ASP": "pince_thermo", "T_LIQ": "pince_thermo", "T_REF": "pince_thermo",
    "T_ACO": "thermometre", "T_AMB": "thermometre",
    "I_CMP": "pince_amperemetrique", "I_VEV": "pince_amperemetrique",
    "U_SEC": "multimetre",
}
COTE_DE = {"manometre_bp": "rosee", "manometre_hp": "bulle"}


def angle_aiguille(valeur: float | None, mini: float, maxi: float, balayage: float) -> float:
    """Angle depuis la butée basse ; l'aiguille bute hors échelle et reste au repos sans valeur."""
    if valeur is None or not math.isfinite(valeur):
        return 0
    return (min(max(valeur, mini), maxi) - mini) / (maxi - mini) * balayage


def echelle_pression(mini: float, maxi: float, majeur: float, mineur: float, balayage: float) -> list[dict]:
    """Graduations du cadran ; une majeure tombe sur un multiple du pas majeur (0, 5, 10… comme un vrai cadran)."""
    n = round((maxi - mini) / mineur)
    graduations = []
    for k in range(n + 1):
        bar = round(mini + k * mineur, 6)
        graduations.append({"bar": bar, "majeure": abs(bar / majeur - round(bar / majeur)) < 1e-9,
                            "angle": angle_aiguille(bar, mini, maxi, balayage)})
    return graduations


def echelle_temperature(table: dict, cote: str, mini: float, maxi: float, balayage: float, pas_c: float) -> list[dict]:
    """Repères de température aux pressions de la table (points exacts de la table : aucune interpolation)."""
    reperes = []
    for k, p_abs in enumerate(table[COLONNE[cote]]):
        t = table["t_min_c"] + table["pas_c"] * k
        p_rel = p_abs - table["p_atm_bar"]
        if abs(t / pas_c - round(t / pas_c)) < 1e-9 and mini <= p_rel <= maxi:
            reperes.append({"t": round(t), "bar": p_rel, "angle": angle_aiguille(p_rel, mini, maxi, balayage)})
    return reperes


def regle_instrument(voie: str, reglages: dict, fluides_pt: dict) -> dict:
    """Ce qu'il faut pour dessiner l'instrument de la voie (cadran et échelles pour un manomètre)."""
    type_ = INSTRUMENT_DE[voie]
    if type_ not in COTE_DE:
        return {"type": type_}
    g, balayage, fluide = reglages[type_], reglages["balayage_deg"], reglages["fluide_echelle"]
    return {"type": type_, "cote": COTE_DE[type_], "fluide": fluide, "balayage": balayage,
            "min": g["min_bar"], "max": g["max_bar"],
            "pression": echelle_pression(g["min_bar"], g["max_bar"], g["pas_majeur_bar"], g["pas_mineur_bar"], balayage),
            "temperature": echelle_temperature(fluides_pt[fluide], COTE_DE[type_], g["min_bar"], g["max_bar"], balayage,
                                               reglages["pas_temperature_c"])}
