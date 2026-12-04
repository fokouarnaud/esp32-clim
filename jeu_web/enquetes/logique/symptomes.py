"""Codage des symptômes ↑/=/↓ : portage de coderSymptome (firmware diagnostic/matrice.cpp)."""
from __future__ import annotations

import math

from .modele import GRANDEURS


def coder_symptome(x: float | None, ref: dict, k_sigma: float, plancher: float) -> str:
    """Hausse/baisse si l'écart à la moyenne dépasse strictement max(k·σ, plancher) ; X si invalide."""
    if x is None or not math.isfinite(x):
        return "X"
    seuil = max(k_sigma * ref["ecart_type"], plancher)
    ecart = x - ref["moyenne"]
    if ecart > seuil:
        return "H"
    if ecart < -seuil:
        return "B"
    return "N"


def coder_symptomes(valeurs: dict, reference: dict, moteur: dict) -> dict:
    return {g: coder_symptome(valeurs.get(g), reference[g], moteur["k_sigma"], moteur["planchers"][g]) for g in GRANDEURS}
