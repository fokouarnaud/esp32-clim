"""Temps virtuel du technicien (US-H3.24, P-25, G33) : chaque geste coûte le temps qu'il prend sur le terrain.

Regarder et toucher ont une durée fixe ; une mesure coûte ses voies encore jamais relevées : la première pression
demande de raccorder et purger le manifold, les suivantes une minute ; une température, un courant ou une tension
se relèvent à la pince. Une grandeur calculée à partir de voies déjà relevées ne coûte rien.
Sans bloc `temps_virtuel` dans les règles, on garde l'ancien coût en points (`cout_par_famille`)."""
from __future__ import annotations

from .modele import VOIES_DE_GRANDEUR


def actif(regles: dict) -> bool:
    return "temps_virtuel" in regles


def budget(regles: dict) -> int:
    return regles["temps_virtuel"]["budget_min"] if actif(regles) else regles["budget_points"]


def _voies(indice) -> tuple:
    return VOIES_DE_GRANDEUR.get(indice.cible, (indice.cible,))


def cout_indice(indices: tuple, indice, regles: dict) -> int:
    if not actif(regles):
        return regles["cout_par_famille"][indice.famille]
    tv = regles["temps_virtuel"]
    if indice.famille == "visuel":
        return tv["regarder_min"]
    if indice.famille == "toucher":
        return tv["toucher_min"]
    relevees = {v for i in indices if i.famille == "mesure" for v in _voies(i)}
    manifold = any(v.startswith("P_") for v in relevees)
    cout = 0
    for v in _voies(indice):
        if v in relevees:
            continue
        if v.startswith("P_"):
            cout += tv["pression_min"] if manifold else tv["raccordement_min"]
            manifold = True
        else:
            cout += tv["pince_min"]
        relevees.add(v)
    return cout
