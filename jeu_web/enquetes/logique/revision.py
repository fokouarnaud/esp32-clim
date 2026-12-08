"""Révision espacée des pannes ratées (US-H3.21, P-05) : logique pure, sans date système (testable).

Une panne ratée revient après intervalles_j[0] jours ; réussie à l'échéance, elle passe à l'intervalle suivant,
puis sort de la file après le dernier ; ratée de nouveau, elle repart au premier. Rejouée avant l'échéance, rien
ne change (ce n'est pas encore une révision)."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .modele import NIVEAUX


@dataclass(frozen=True)
class EtatRevision:
    rang: int  # indice dans intervalles_j
    prochaine: dt.date
    ratees: int


def apres_reponse(etat: EtatRevision | None, juste: bool, aujourdhui: dt.date, intervalles: list[int]) -> EtatRevision | None:
    if not juste:
        return EtatRevision(0, aujourdhui + dt.timedelta(days=intervalles[0]), (etat.ratees if etat else 0) + 1)
    if etat is None or aujourdhui < etat.prochaine:
        return etat
    rang = etat.rang + 1
    if rang >= len(intervalles):
        return None  # acquise : sort de la file
    return EtatRevision(rang, aujourdhui + dt.timedelta(days=intervalles[rang]), etat.ratees)


def a_revoir(etats: dict[str, EtatRevision], aujourdhui: dt.date) -> list[str]:
    """Pannes dues aujourd'hui, la plus en retard d'abord."""
    dues = [(e.prochaine, cas) for cas, e in etats.items() if e.prochaine <= aujourdhui]
    return [cas for _, cas in sorted(dues)]


def niveau_du_cas(cas: str) -> str:
    """Niveau qui fait rejouer ce cas seul : N1–N10 pour F1–F10, l'atelier N0 pour NORMAL."""
    for n in NIVEAUX:
        if n.type == "defaut" and n.cas_possibles == (cas,):
            return n.code
    return "N0"
