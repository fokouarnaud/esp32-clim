"""Atelier N0 (G22) : l'élève calcule Tsat, SH et SC à partir des relevés bruts et de la table R404A.

Fonctions pures. Les valeurs attendues sont les grandeurs calculées par le firmware dans la série tirée
(thermo.cpp : SH = T_ASP − Tsat évap, SC = Tsat cond − T_LIQ) ; aucun second modèle du fluide ici.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

QUESTIONS = ("tsat_evap", "tsat_cond", "sh", "sc")
RELEVES = ("P_BP", "P_HP", "T_ASP", "T_LIQ")
GRANDEUR_DE = {"tsat_evap": "BP", "tsat_cond": "HP", "sh": "SH", "sc": "SC"}
COLONNE = {"rosee": "rosee_abs_bar", "bulle": "bulle_abs_bar"}


@dataclass(frozen=True)
class Correction:
    saisie: float | None
    attendu: float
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


def _proche(x: float | None, y: float | None, tolerance: float) -> bool:
    return x is not None and y is not None and abs(x - y) <= tolerance + 1e-9


def corriger(saisies: dict, voies: dict, grandeurs: dict, regles_atelier: dict) -> dict[str, Correction]:
    """SH et SC sont aussi justes s'ils découlent correctement d'une Tsat saisie et acceptée."""
    s = {q: lire_nombre(saisies.get(q)) for q in QUESTIONS}
    att = {q: grandeurs[GRANDEUR_DE[q]] for q in QUESTIONS}
    tol_t, tol_e = regles_atelier["tolerance_tsat_c"], regles_atelier["tolerance_ecart_c"]
    ok_te = _proche(s["tsat_evap"], att["tsat_evap"], tol_t)
    ok_tc = _proche(s["tsat_cond"], att["tsat_cond"], tol_t)
    ok_sh = _proche(s["sh"], att["sh"], tol_e) or (
        ok_te and voies.get("T_ASP") is not None and _proche(s["sh"], voies["T_ASP"] - s["tsat_evap"], tol_e))
    ok_sc = _proche(s["sc"], att["sc"], tol_e) or (
        ok_tc and voies.get("T_LIQ") is not None and _proche(s["sc"], s["tsat_cond"] - voies["T_LIQ"], tol_e))
    juste = {"tsat_evap": ok_te, "tsat_cond": ok_tc, "sh": ok_sh, "sc": ok_sc}
    return {q: Correction(s[q], att[q], juste[q]) for q in QUESTIONS}


def etoiles_atelier(nb_justes: int, defaut_ok: bool) -> int:
    """4 calculs justes → 3 étoiles, 3 → 2, 1 ou 2 → 1, aucun → 0 ; au plus 1 si le cycle est mal jugé."""
    etoiles = 3 if nb_justes >= 4 else 2 if nb_justes == 3 else 1 if nb_justes >= 1 else 0
    return etoiles if defaut_ok else min(etoiles, 1)


def table_relative(table: dict, cote: str, t_min: float, t_max: float) -> list[tuple[float, float]]:
    """Lignes (T °C, pression relative bar) de la table du firmware, comme on la lit au manifold."""
    lignes = []
    for i, p_abs in enumerate(table[COLONNE[cote]]):
        t = table["t_min_c"] + i * table["pas_c"]
        if t_min <= t <= t_max:
            lignes.append((t, round(p_abs - table["p_atm_bar"], 2)))
    return lignes


def table_absolue(table: dict, cote: str, t_min: float, t_max: float) -> list[tuple[float, float]]:
    """Lignes (T °C, pression absolue bar) telles que le firmware les tient : l'élève ajoute lui-même 1,013 bar."""
    return [(table["t_min_c"] + i * table["pas_c"], round(p, 2)) for i, p in enumerate(table[COLONNE[cote]])
            if t_min <= table["t_min_c"] + i * table["pas_c"] <= t_max]


def encadrer(table: dict, cote: str, p_abs: float) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Les deux lignes de la table qui encadrent une pression absolue (pour la démarche corrigée)."""
    lignes = table_absolue(table, cote, -math.inf, math.inf)
    return next(((a, b) for a, b in zip(lignes, lignes[1:]) if a[1] <= p_abs <= b[1]), None)
