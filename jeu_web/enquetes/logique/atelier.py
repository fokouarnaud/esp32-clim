"""Atelier N0 (G22, révisé G23) : la tournée du technicien.

Fonctions pures. L'élève mesure (manifold, pinces), consulte une appli P/T, touche et regarde, calcule SH et SC.
Valeurs attendues : grandeurs calculées par le firmware dans la série tirée (thermo.cpp : SH = T_ASP − Tsat évap,
SC = Tsat cond − T_LIQ) et état de la figure ; l'appli lit la table du firmware avec la même interpolation que
tsatDepuisTable (T linéaire en ln P absolue) : aucun second modèle du fluide.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .modele import VOIES_DE_GRANDEUR

QUESTIONS = ("tsat_evap", "tsat_cond", "sh", "sc")
RELEVES = ("P_BP", "P_HP", "T_ASP", "T_LIQ")  # ce que donne l'onglet Mesures en atelier
# Trousse des tournées sur panne (G24, G25) : manifold, pinces thermométriques, thermomètres, pinces ampèremétriques,
# multimètre.
RELEVES_PANNE = (*RELEVES, "T_REF", "T_ACO", "T_AMB", "I_CMP", "I_VEV", "U_SEC")
TENDANCES_SAISIES = ("H", "N", "B", "X")  # X : voie invalide (G25)
GRANDEUR_DE = {"tsat_evap": "BP", "tsat_cond": "HP", "sh": "SH", "sc": "SC"}
VOIE_DE = {"tsat_evap": "P_BP", "tsat_cond": "P_HP", "sh": "T_ASP", "sc": "T_LIQ"}
COTE_DE = {"tsat_evap": "rosee", "tsat_cond": "bulle"}
COTES = ("rosee", "bulle")
COLONNE = {"rosee": "rosee_abs_bar", "bulle": "bulle_abs_bar"}
SENSATIONS = ("chaud", "tiede", "froid", "glace")
GIVRES_EVA = ("aucun", "leger", "entree", "total")
VENTILATEURS = ("marche", "arret")


@dataclass(frozen=True)
class Correction:
    saisie: float | None
    attendu: float | None  # None : grandeur invalide (une voie muette), réponse attendue « invalide »
    juste: bool
    mesure: bool = True            # la voie nécessaire a-t-elle été mesurée ?
    consultation: bool | None = None  # Tsat : l'appli a-t-elle été consultée au bon point ?


@dataclass(frozen=True)
class PointTerrain:
    organe: str
    saisie: str | None
    attendu: str
    fait: bool
    juste: bool


@dataclass(frozen=True)
class CorrectionTerrain:
    points: tuple[PointTerrain, ...]
    juste: bool


def lire_nombre(texte: str | None) -> float | None:
    """Saisie d'un élève : virgule ou point, signe « − » typographique, unité « °C » tolérée."""
    if not texte:
        return None
    t = texte.strip().replace("−", "-").replace(",", ".").replace("°C", "").replace("°", "").strip()
    try:
        x = float(t)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def tsat_appli(table: dict, cote: str, p_rel: float) -> float | None:
    """Tsat lue par l'appli P/T : portage de tsatDepuisTable (thermo.cpp), None hors table."""
    t = table[COLONNE[cote]]
    p_abs = p_rel + table["p_atm_bar"]
    if not math.isfinite(p_abs) or p_abs < t[0] or p_abs > t[-1]:
        return None
    lp = math.log(p_abs)
    for i in range(1, len(t)):
        if p_abs <= t[i]:
            l0, l1 = math.log(t[i - 1]), math.log(t[i])
            t0 = table["t_min_c"] + table["pas_c"] * (i - 1)
            return t0 + table["pas_c"] * (lp - l0) / (l1 - l0)
    return None


def a_consulte(consultations: list[dict], fluide: str, cote: str, p_voie: float | None, tolerance_bar: float) -> bool:
    return p_voie is not None and any(
        c.get("fluide") == fluide and c.get("cote") == cote and abs(c.get("p_rel", math.inf) - p_voie) <= tolerance_bar + 1e-9
        for c in consultations)


def _proche(x: float | None, y: float | None, tolerance: float) -> bool:
    return x is not None and y is not None and abs(x - y) <= tolerance + 1e-9


def corriger(saisies: dict, voies: dict, grandeurs: dict, regles_atelier: dict, consultations: list[dict],
             fluide: str, mesurees: set[str]) -> dict[str, Correction]:
    """Un calcul est juste si la valeur l'est, si la mesure a été prise et, pour une Tsat, si l'appli a été
    consultée avec le bon fluide au bon point. SH et SC sont aussi justes s'ils découlent d'une Tsat acceptée."""
    s = {q: lire_nombre(saisies.get(q)) for q in QUESTIONS}
    att = {q: grandeurs[GRANDEUR_DE[q]] for q in QUESTIONS}
    tol_t, tol_e, tol_p = (regles_atelier[k] for k in ("tolerance_tsat_c", "tolerance_ecart_c", "tolerance_pression_bar"))
    # Une grandeur invalide (sonde muette, F10) dépend de toutes ses voies : il faut les avoir relevées.
    voies_de = {"tsat_evap": ("P_BP",), "tsat_cond": ("P_HP",), "sh": ("T_ASP", "P_BP"), "sc": ("P_HP", "T_LIQ")}
    mesure = {q: (VOIE_DE[q] in mesurees) if att[q] is not None else set(voies_de[q]) <= mesurees for q in QUESTIONS}
    # G25 : sur une voie invalide, la réponse attendue est « invalide » (texte non numérique), sans appli.
    invalide_ok = {q: att[q] is None and s[q] is None and bool((saisies.get(q) or "").strip()) for q in QUESTIONS}
    consult = {q: a_consulte(consultations, fluide, COTE_DE[q], voies.get(VOIE_DE[q]), tol_p) for q in COTE_DE}
    ok = {q: mesure[q] and (invalide_ok[q] or (consult[q] and _proche(s[q], att[q], tol_t))) for q in COTE_DE}
    for q, tsat, signe in (("sh", "tsat_evap", 1), ("sc", "tsat_cond", -1)):
        v = voies.get(VOIE_DE[q])
        coherent = att[q] is not None and ok[tsat] and v is not None and s[tsat] is not None and _proche(s[q], signe * (v - s[tsat]), tol_e)
        ok[q] = mesure[q] and (invalide_ok[q] or _proche(s[q], att[q], tol_e) or coherent)
    return {q: Correction(s[q], att[q], ok[q], mesure[q], None if att[q] is None else consult.get(q)) for q in QUESTIONS}


def vu(etat: dict, organe: str) -> str:
    """Ce qu'on voit d'un organe : ventilateur (marche / arrêt), condenseur (propre / encrassé), porte (plaquée /
    ouverte), sinon le givre."""
    if organe in etat["ventilateurs"]:
        return etat["ventilateurs"][organe]
    if organe == "CDS":
        return "encrasse" if etat.get("encrasse") == "CDS" else "propre"
    if organe == "PORTE":
        return "ouverte" if etat.get("porte_ouverte") else "plaquee"
    return etat["givre"].get(organe, "aucun")


def organes_tournee(regles_atelier: dict, code_niveau: str | None = None) -> dict[str, list[str]]:
    """Organes à toucher et à regarder : tournée commune, plus les gestes propres au niveau (G25)."""
    plus = regles_atelier.get("gestes_niveau", {}).get(code_niveau or "", {})
    return {"toucher": [*regles_atelier["tournee_toucher"], *plus.get("toucher", [])],
            "regarder": [*regles_atelier["tournee_regarder"], *plus.get("regarder", [])]}


def releve_attendu(etat: dict, regles_atelier: dict, code_niveau: str | None = None) -> dict[str, dict[str, str]]:
    """Ce que l'élève doit sentir et voir sur la tournée, lu dans l'état de la figure du cas tiré."""
    o = organes_tournee(regles_atelier, code_niveau)
    return {"toucher": {x: etat["teintes"][x] for x in o["toucher"]}, "regarder": {x: vu(etat, x) for x in o["regarder"]}}


def corriger_terrain(saisies: dict, touches: set[str], vus: set[str], attendu: dict) -> dict[str, CorrectionTerrain]:
    """Un relevé n'est juste que si le geste a été fait (organe touché / regardé) et la valeur bien reportée."""
    res = {}
    for famille, faits in (("toucher", touches), ("regarder", vus)):
        points = tuple(PointTerrain(o, saisies.get(f"{famille}_{o}") or None, v, o in faits,
                                    o in faits and saisies.get(f"{famille}_{o}") == v)
                       for o, v in attendu[famille].items())
        res[famille] = CorrectionTerrain(points, all(p.juste for p in points))
    return res


def corriger_comparaison(saisies: dict, attendu: dict[str, str], mesurees: set[str]) -> CorrectionTerrain:
    """Comparer au sain (G24) : chaque tendance ↑ / = / ↓ doit être celle du moteur, et toutes les voies dont dépend
    la grandeur doivent avoir été mesurées (on ne compare pas ce qu'on n'a pas relevé)."""
    points = []
    for g, v in attendu.items():
        fait = set(VOIES_DE_GRANDEUR[g]) <= mesurees
        s = saisies.get(f"comparer_{g}") or None
        points.append(PointTerrain(g, s, v, fait, fait and s == v))
    return CorrectionTerrain(tuple(points), all(p.juste for p in points))


def etoiles_atelier(nb_justes: int, defaut_ok: bool, total: int = 6) -> int:
    """Toutes les compétences → 3 étoiles, jusqu'à 2 manquées → 2, au moins une → 1, aucune → 0 ;
    au plus 1 si le défaut ou l'action est faux. N0 : 6 compétences (G23) ; N1 : 7, avec « comparer » (G24)."""
    etoiles = 3 if nb_justes >= total else 2 if nb_justes >= total - 2 else 1 if nb_justes >= 1 else 0
    return etoiles if defaut_ok else min(etoiles, 1)
