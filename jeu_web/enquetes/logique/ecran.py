"""Jeu « Écran de surveillance » (US-H4.4, P-31, G34) : lire l'écran OLED du boîtier (US-D2).

L'écran montre T ambiance, HP, BP et l'état, pris dans une série du jeu à un instant tiré de la graine (NJ4) ;
une mesure invalide reste « invalide » (None), jamais 0 (US-A1 CA4). L'état affiché est le diagnostic du moteur
sur la série (US-H3.1 CA3) ; rien n'est recopié de la matrice ni du catalogue."""
from __future__ import annotations

from dataclasses import dataclass

from .alea import creer_alea, entier
from .manche import tirer_manche
from .modele import CODES_CAS, Niveau

VOIES_ECRAN = ("T_AMB", "P_HP", "P_BP")
VOIES_MUETTES = ("P_BP", "P_HP", "T_AMB", "T_ASP", "T_LIQ", "I_CMP")  # choix de la question « mesure muette »
_TOUS = Niveau("ECRAN", "examen", CODES_CAS, None)


@dataclass(frozen=True)
class QuestionEcran:
    graine: int
    serie_id: str
    instant_t: float
    cas: str
    type: str  # sens | action | voie
    ecran: dict
    choix: tuple
    reponse: str


def _tirer(alea, possibles: list, n: int, impose: str) -> list:
    reste = [c for c in possibles if c != impose]
    autres = []
    while reste and len(autres) < n - 1:
        autres.append(reste.pop(entier(alea, len(reste))))
    choix = [impose, *autres]
    melange = []
    while choix:
        melange.append(choix.pop(entier(alea, len(choix))))
    return melange


def question_ecran(graine: int, series, catalogue: dict, regles: dict) -> QuestionEcran:
    tiree = tirer_manche(_TOUS, series, graine)
    alea = creer_alea(graine ^ 0x5EC0)
    cas = tiree.diagnostic_attendu
    ecran = {v: (None if v in tiree.invalides else tiree.voies[v]) for v in VOIES_ECRAN}
    ecran["etat"] = cas
    types = ("voie", "action") if tiree.invalides else ("sens", "action")
    type_ = types[entier(alea, len(types))]
    if type_ == "voie":
        reponse = tiree.invalides[0]
        choix = _tirer(alea, list(VOIES_MUETTES), regles["nb_choix"], reponse)
    else:
        reponse = cas
        choix = _tirer(alea, list(CODES_CAS), regles["nb_choix"], reponse)
    return QuestionEcran(graine, tiree.serie_id, tiree.instant_t, cas, type_, ecran, tuple(choix), reponse)


def serie_ecran(graine: int, series, catalogue: dict, regles: dict) -> list[QuestionEcran]:
    """Questions d'une partie : graines successives, sans reposer le même cas avec le même type de question."""
    vues, serie, g = set(), [], graine
    while len(serie) < regles["nb_questions"]:
        q = question_ecran(g, series, catalogue, regles)
        if (q.cas, q.type) not in vues:
            vues.add((q.cas, q.type))
            serie.append(q)
        g += 1
    return serie
