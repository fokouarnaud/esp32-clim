"""Tirage d'une manche : cas, série et instant déterminés par la graine (US-H3.3 CA4).

Pas de bruit ajouté : un bruit proportionnel créait de faux symptômes (U_SEC sur NORMAL).
"""
from __future__ import annotations

from dataclasses import dataclass

from .alea import creer_alea, entier
from .modele import Niveau


@dataclass(frozen=True)
class MancheTiree:
    graine: int
    niveau_code: str
    serie_id: str
    scenario_code: str
    diagnostic_attendu: str
    instant_t: float
    voies: dict
    grandeurs: dict
    invalides: list


def tirer_manche(niveau: Niveau, series, graine: int) -> MancheTiree:
    alea = creer_alea(graine)
    cas = niveau.cas_possibles[entier(alea, len(niveau.cas_possibles))]
    candidates = [s for s in series if s.scenario_code == cas]
    if not candidates:
        raise ValueError(f"aucune série pour le cas {cas}")
    serie = candidates[entier(alea, len(candidates))]
    e = serie.echantillons[entier(alea, len(serie.echantillons))]
    return MancheTiree(graine, niveau.code, serie.id, serie.scenario_code, serie.diagnostic_attendu, e.t,
                       dict(e.v), dict(e.g), list(e.invalides))
