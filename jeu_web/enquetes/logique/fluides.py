"""Jeu « Fluides, huiles et moteurs », JF2 (US-H5.2, US-H5.3, PRD-8.10) : classer un fluide, choisir son huile.

Réponses lues dans fluides_huiles.json (rédigé, sourcé) et fluides.json (CoolProp) : rien n'est écrit dans le code.
Question tirée de la graine (NJ4), boutons mélangés (même règle que le jeu Électricité)."""
from __future__ import annotations

from dataclasses import dataclass

from .alea import creer_alea, entier
from .electricite import _melanger

TYPES = ("categorie", "type", "statut", "securite", "huile", "glissement")
CHOIX = {"type": ("pur", "azeotrope", "quasi_azeotrope", "zeotrope"), "statut": ("interdit", "transition", "actuel"),
         "securite": ("A1", "A2L", "A3"), "glissement": ("constante", "monte")}
NB_CHOIX = 4


@dataclass(frozen=True)
class QuestionFluide:
    graine: int
    type: str
    fluide: str
    choix: tuple
    reponse: str


def _fluides_pour(type_: str, redige: dict, props: dict) -> list[str]:
    codes = sorted(redige["fluides"])
    if type_ in ("type", "glissement"):  # le CO2 n'a pas de liquide à 1,013 bar : pas de question de glissement
        codes = [c for c in codes if props["fluides"][c]["t_ebullition_c"] is not None] if type_ == "glissement" else codes
    return codes


def question_fluide(graine: int, redige: dict, props: dict) -> QuestionFluide:
    alea = creer_alea(graine ^ 0xF1D0)
    type_ = TYPES[entier(alea, len(TYPES))]
    codes = _fluides_pour(type_, redige, props)
    code = codes[entier(alea, len(codes))]
    f = redige["fluides"][code]
    if type_ == "huile":
        reponse = f["huiles"][entier(alea, len(f["huiles"]))]
        autres = [h for h in sorted(redige["huiles"]) if h not in f["huiles"]]
        choix = [reponse, *autres][:NB_CHOIX]
    elif type_ == "categorie":
        reponse = f["categorie"]
        autres = [c for c in sorted(redige["categories"]) if c != reponse]
        pris = []
        while len(pris) < NB_CHOIX - 1:
            pris.append(autres.pop(entier(alea, len(autres))))
        choix = [reponse, *pris]
    else:
        reponse = "monte" if (type_ == "glissement" and f["type"] == "zeotrope") else (
            "constante" if type_ == "glissement" else f[type_])
        choix = list(CHOIX[type_])
    return QuestionFluide(graine, type_, code, _melanger(alea, choix), reponse)


def serie_fluides(graine: int, redige: dict, props: dict, regles: dict) -> list[QuestionFluide]:
    """Questions d'une partie : graines successives, sans reposer la même question sur le même fluide."""
    vues, serie, g = set(), [], graine
    while len(serie) < regles["nb_questions"]:
        q = question_fluide(g, redige, props)
        if (q.type, q.fluide) not in vues:
            vues.add((q.type, q.fluide))
            serie.append(q)
        g += 1
    return serie
