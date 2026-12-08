"""Série de bonnes réponses et efficacité (US-H3.20, P-03) : logique pure, sans classement entre élèves."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BilanSerie:
    courante: int  # bonnes réponses consécutives, les plus récentes
    meilleure: int
    justes: int
    total: int
    efficacite: int | None  # % de bonnes réponses ; None avant la première
    palier: bool  # la série courante vient d'atteindre un multiple du palier (bonus de série)


def bilan_serie(reussites: list[bool], regles: dict) -> BilanSerie:
    """`reussites` : une réponse par question, dans l'ordre chronologique ; juste ET à temps = True."""
    courante = meilleure = 0
    for ok in reussites:
        courante = courante + 1 if ok else 0
        meilleure = max(meilleure, courante)
    total, justes = len(reussites), sum(reussites)
    palier = courante > 0 and courante % regles["palier_serie"] == 0
    return BilanSerie(courante, meilleure, justes, total, round(100 * justes / total) if total else None, palier)
