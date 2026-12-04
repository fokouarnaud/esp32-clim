"""Progression (US-H3.2) : ResultatNiveau par niveau, déblocage à N étoiles, fusion session → compte."""
from __future__ import annotations

from .modele import niveau


def enregistrer(resultats: dict, code: str, etoiles: int, date: str) -> dict:
    if niveau(code) is None:
        raise ValueError(f"niveau inconnu : {code}")
    if etoiles not in (0, 1, 2, 3):
        raise ValueError(f"étoiles hors 0..3 : {etoiles}")
    avant = resultats.get(code, {})
    return {**resultats, code: {
        "meilleures_etoiles": max(avant.get("meilleures_etoiles", 0), etoiles),
        "tentatives": avant.get("tentatives", 0) + 1,
        "derniere_date": date,
    }}


def niveau_debloque(resultats: dict, code: str, etoiles_deblocage: int) -> bool:
    n = niveau(code)
    if n is None:
        return False
    if n.prerequis is None:
        return True
    return resultats.get(n.prerequis, {}).get("meilleures_etoiles", 0) >= etoiles_deblocage


def fusionner(a: dict, b: dict) -> dict:
    """Progression d'un visiteur rattachée à un compte : meilleur score, tentatives cumulées, date la plus récente."""
    f = dict(a)
    for code, r in b.items():
        x = f.get(code)
        f[code] = dict(r) if x is None else {
            "meilleures_etoiles": max(x["meilleures_etoiles"], r["meilleures_etoiles"]),
            "tentatives": x["tentatives"] + r["tentatives"],
            "derniere_date": max(x["derniere_date"], r["derniere_date"]),
        }
    return f
