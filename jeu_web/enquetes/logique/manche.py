"""Tirage d'une manche : cas, série et instant déterminés par la graine (US-H3.3 CA4).

Pas de bruit ajouté : un bruit proportionnel créait de faux symptômes (U_SEC sur NORMAL).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .adaptatif import restreindre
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


def tirer_manche(niveau: Niveau, series, graine: int, lisibilite: str = "", reference: dict | None = None,
                 moteur: dict | None = None, part: float = 1.0) -> MancheTiree:
    """`lisibilite` (US-H3.23) restreint les instants tirés ; cas, série et attendu ne changent pas."""
    alea = creer_alea(graine)
    cas = niveau.cas_possibles[entier(alea, len(niveau.cas_possibles))]
    candidates = [s for s in series if s.scenario_code == cas]
    if not candidates:
        raise ValueError(f"aucune série pour le cas {cas}")
    serie = candidates[entier(alea, len(candidates))]
    instants = restreindre(serie.echantillons, lisibilite, reference, moteur, part) if lisibilite else serie.echantillons
    e = instants[entier(alea, len(instants))]
    return MancheTiree(graine, niveau.code, serie.id, serie.scenario_code, serie.diagnostic_attendu, e.t,
                       dict(e.v), dict(e.g), list(e.invalides))


def circuit(tiree: MancheTiree, series) -> MancheTiree:
    """Ce que mesurent les instruments du technicien (G26) : le circuit, pas les transmetteurs du CF-DDF.

    En F10, scenario.cpp n'applique aucune dérive : seul le transmetteur devient invalide, et la série F10 est la série
    NORMAL hors cette voie. Le manifold lit donc la série NORMAL au même instant ; les voies invalides restent connues
    (écran du CF-DDF). Sans voie invalide, la manche est rendue telle quelle."""
    if not tiree.invalides:
        return tiree
    normal = next(s for s in series if s.scenario_code == "NORMAL")
    e = next((x for x in normal.echantillons if x.t == tiree.instant_t), None)
    if e is None:
        raise ValueError(f"série NORMAL sans l'instant {tiree.instant_t} : impossible de reconstituer le circuit")
    return replace(tiree, voies=dict(e.v), grandeurs=dict(e.g))
