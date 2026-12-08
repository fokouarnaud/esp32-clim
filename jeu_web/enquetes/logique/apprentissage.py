"""Pré-test et post-test (US-H3.22, P-17) : logique pure (gain, export CSV des tests de l'élève)."""
from __future__ import annotations

from .examen import _cellule, _nombre

EN_TETE_CSV_TESTS = "date;profil;type;score_pct;bonnes;total;duree_s"
TYPES_TEST = ("pre", "post")


def gain(pre: float | None, post: float | None) -> float | None:
    """Écart en points de pourcentage entre le post-test et le pré-test ; None s'il en manque un."""
    if pre is None or post is None:
        return None
    return post - pre


def exporter_tests_csv(lignes: list[dict], profil: str) -> str:
    sortie = [EN_TETE_CSV_TESTS]
    for l in lignes:
        sortie.append(";".join([_cellule(l["date"]), _cellule(profil), l["type"], _nombre(l["score_pct"]),
                                str(l["bonnes"]), str(l["total"]), _nombre(l["duree_s"])]))
    return "\n".join(sortie) + "\n"
