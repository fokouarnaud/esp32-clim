"""Pannes compatibles avec des tendances (US-H3.16 grille, US-H3.30 recherche) : lues dans la matrice générée.

« Indifférent » (X) s'accorde avec tout ; NORMAL est la ligne toute « = » ; F10 (ligne toute « indifférent ») ne se
lit qu'à une voie invalide (US-B3) : il n'est compatible que si une tendance « X » est donnée."""
from __future__ import annotations

from .modele import CODES_CAS


def compatibles(grille: dict, catalogue: dict) -> list[str]:
    lignes = {d["code"]: d["symptomes"] for d in catalogue["defauts"]}
    invalide = any(t == "X" for t in grille.values())
    res = []
    for code in CODES_CAS:
        if code == "F10":
            if invalide:
                res.append(code)
            continue
        ligne = lignes[code] if code != "NORMAL" else {}
        if all(ligne.get(g, "N") in ("X", t) for g, t in grille.items() if t in "HNB"):
            res.append(code)
    return res
