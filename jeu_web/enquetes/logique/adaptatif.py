"""Difficulté adaptative (US-H3.23, P-04) : choisir un instant plus ou moins lisible, sans changer les attendus.

La lisibilité d'un instant est la marge du symptôme le plus faible : écart à la référence saine divisé par le seuil
max(k·σ, plancher) du codage (mêmes constantes que `coder_symptome`). 0 si aucun symptôme (NORMAL, F10)."""
from __future__ import annotations

import math

from .symptomes import coder_symptome


def marge(grandeurs: dict, reference: dict, moteur: dict) -> float:
    rapports = []
    for g, ref in reference.items():
        x = grandeurs.get(g)
        if x is None or not math.isfinite(x) or g not in moteur["planchers"]:
            continue
        seuil = max(moteur["k_sigma"] * ref["ecart_type"], moteur["planchers"][g])
        if coder_symptome(x, ref, moteur["k_sigma"], moteur["planchers"][g]) in ("H", "B"):
            rapports.append(abs(x - ref["moyenne"]) / seuil)
    return min(rapports) if rapports else 0.0


def choisir_lisibilite(etoiles_recentes: list[int], regles: dict) -> str:
    """`etoiles_recentes` : étoiles des manches terminées du niveau, plus ancienne d'abord."""
    if etoiles_recentes and etoiles_recentes[-1] == 0:
        return "lisible"
    fenetre = regles["fenetre"]
    if len(etoiles_recentes) >= fenetre and all(e == 3 for e in etoiles_recentes[-fenetre:]):
        return "subtil"
    return ""


def restreindre(echantillons, lisibilite: str, reference: dict, moteur: dict, part: float):
    """Tiers (part) des instants aux marges les plus fortes (lisible) ou les plus faibles (subtil), ordre stable."""
    if lisibilite not in ("lisible", "subtil"):
        return echantillons
    tries = sorted(echantillons, key=lambda e: (marge(e.g, reference, moteur), e.t), reverse=lisibilite == "lisible")
    return tries[:max(1, math.ceil(part * len(tries)))]
