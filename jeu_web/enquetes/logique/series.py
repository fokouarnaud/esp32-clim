"""Décodage de series.json (format tabulaire généré par jeu_web/outils/extraire_catalogue.py)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Echantillon:
    t: float
    v: dict  # voies PRD-4 ; None = invalide, jamais 0
    g: dict  # grandeurs de la matrice (BP…U_SEC)
    invalides: list = field(default_factory=list)


@dataclass(frozen=True)
class SerieJeu:
    id: str
    scenario_code: str
    pas_s: float
    diagnostic_attendu: str
    echantillons: tuple


def decoder_series(brut: dict) -> tuple[list[SerieJeu], dict]:
    cols = brut["colonnes"]

    def decoder(ligne: list) -> Echantillon:
        t, v, g, inval = 0.0, {}, {}, []
        for c, x in zip(cols, ligne):
            if c == "t":
                t = x
            elif c == "invalides":
                inval = list(x)
            elif c.startswith("g."):
                g[c[2:]] = x
            else:
                v[c] = x
        return Echantillon(t, v, g, inval)

    series = [
        SerieJeu(s["id"], s["scenario_code"], s["pas_s"], s["diagnostic_attendu"], tuple(decoder(l) for l in s["lignes"]))
        for s in brut["series"]
    ]
    return series, brut["reference_saine"]
