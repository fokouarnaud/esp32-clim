"""Examen chronométré (US-H3.7) : ordre des cas, bilan (ResultatExamen, PRD-8.4) et export CSV."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .alea import creer_alea, entier
from .modele import CODES_CAS
from .notation import _arrondi

EN_TETE_CSV = "date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s"


@dataclass(frozen=True)
class ManchePassee:
    cas_reel: str
    cas_choisi: str
    action_ok: bool
    etoiles: int
    duree_s: float


def ordre_examen(graine: int, nb_manches: int) -> list[str]:
    """Paquets mélangés des 11 cas (Fisher-Yates) : chaque cas sort une fois par paquet."""
    alea = creer_alea(graine)
    ordre: list[str] = []
    while len(ordre) < nb_manches:
        paquet = list(CODES_CAS)
        for i in range(len(paquet) - 1, 0, -1):
            j = entier(alea, i + 1)
            paquet[i], paquet[j] = paquet[j], paquet[i]
        ordre += paquet
    return ordre[:nb_manches]


def bilan_examen(manches) -> dict:
    confusion = {r: {c: 0 for c in CODES_CAS} for r in CODES_CAS}
    bonnes = 0
    duree = 0
    for m in manches:
        confusion[m.cas_reel][m.cas_choisi] += 1
        bonnes += m.cas_reel == m.cas_choisi
        duree += m.duree_s
    total = len(manches)
    return {"bonnes": bonnes, "total": total, "score_pct": _arrondi(100 * bonnes / total) if total else 0,
            "duree_s": duree, "confusion": confusion}


def _cellule(texte: str) -> str:
    """Neutralise une cellule pour un tableur : retire le séparateur, échappe =, +, -, @ en tête."""
    t = re.sub(r"[;\r\n]", " ", texte)
    return f"'{t}" if t[:1] in ("=", "+", "-", "@") else t


def _nombre(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


def exporter_csv(manches, date: str, profil: str) -> str:
    lignes = [";".join([_cellule(date), _cellule(profil), m.cas_reel, m.cas_choisi, "1" if m.action_ok else "0",
                        str(m.etoiles), _nombre(m.duree_s)]) for m in manches]
    return "\n".join([EN_TETE_CSV, *lignes]) + "\n"
