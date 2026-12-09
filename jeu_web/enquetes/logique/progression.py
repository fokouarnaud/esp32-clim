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


def jeux_ouverts(resultats: dict, regles: dict) -> dict:
    """G44 : un jeu du catalogue s'ouvre quand son niveau-clé des Enquêtes au capillaire est débloqué."""
    seuil = regles["etoiles_deblocage"]
    return {"capillaire": True, **{cle: niveau_debloque(resultats, code, seuil) for cle, code in regles["catalogue"].items()}}
