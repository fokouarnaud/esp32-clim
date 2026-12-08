"""Jeu « Électricité du groupe » (US-H4.5, P-21, G36) : multimètre, pinces, coupure et protections.

Mesures lues dans une série à un instant tiré de la graine (NJ4) ; tendances = codage du moteur (coder_symptome) par
rapport à la référence saine ; coupure = seuils ParametresSurete extraits du firmware (US-C1 : HP, I, U seulement) ;
protections = electricite.json, sourcé. Rien n'est recopié de la matrice ni du catalogue."""
from __future__ import annotations

from dataclasses import dataclass, field

from .alea import creer_alea, entier
from .manche import tirer_manche
from .modele import Niveau
from .symptomes import coder_symptome

TYPES = ("tension", "courant", "ventilateur", "coupure", "protection")
CAS_DE = {"tension": ("NORMAL", "F9", "F3", "F1"), "courant": ("NORMAL", "F1", "F2", "F3", "F6", "F7", "F9"),
          "ventilateur": ("NORMAL", "F5", "F4"), "coupure": ("NORMAL", "F9", "F2", "F3", "F1")}
CHOIX_DE = {"tension": ("normale", "basse", "haute", "coupe"), "courant": ("H", "N", "B"),
            "ventilateur": ("marche", "arret"), "coupure": ("non", "u_min", "hp_max", "i_max")}
VOIES = ("U_SEC", "I_CMP", "I_VEV", "P_HP")


@dataclass(frozen=True)
class QuestionElec:
    graine: int
    type: str
    cas: str
    serie_id: str
    instant_t: float
    mesures: dict = field(hash=False)
    choix: tuple
    reponse: str
    protection: str | None = None


def _melanger(alea, choix) -> tuple:
    """Ordre des boutons tiré de la graine : appuyer toujours au même endroit ne doit pas rapporter."""
    reste, sortie = list(choix), []
    while reste:
        sortie.append(reste.pop(entier(alea, len(reste))))
    return tuple(sortie)


def reponse_coupure(m: dict, surete: dict) -> str:
    """Le boîtier ne coupe que sur HP excessive, surintensité ou sous-tension sévère ; une mesure invalide ne coupe jamais."""
    if m.get("P_HP") is not None and m["P_HP"] > surete["hp_max_bar"]:
        return "hp_max"
    if m.get("I_CMP") is not None and m["I_CMP"] > surete["i_max_a"]:
        return "i_max"
    if m.get("U_SEC") is not None and m["U_SEC"] < surete["u_min_v"]:
        return "u_min"
    return "non"


def _reponse(type_: str, m: dict, ref: dict, catalogue: dict) -> str:
    moteur = catalogue["moteur"]

    def code(voie, x):
        return coder_symptome(x, ref[voie], moteur["k_sigma"], moteur["planchers"][voie])
    if type_ == "tension":
        if m["U_SEC"] is not None and m["U_SEC"] < catalogue["surete"]["u_min_v"]:
            return "coupe"
        return {"N": "normale", "B": "basse", "H": "haute"}[code("U_SEC", m["U_SEC"])]
    if type_ == "courant":
        return code("I_CMP", m["I_CMP"] / moteur["courant_nominal_a"])
    if type_ == "ventilateur":
        return "arret" if code("I_VEV", m["I_VEV"]) == "B" else "marche"
    return reponse_coupure(m, catalogue["surete"])


def question_elec(graine: int, series, ref: dict, catalogue: dict, elec: dict, regles: dict) -> QuestionElec:
    alea = creer_alea(graine ^ 0xE1EC)
    type_ = TYPES[entier(alea, len(TYPES))]
    if type_ == "protection":
        item = elec["protections"][entier(alea, len(elec["protections"]))]
        choix = _melanger(alea, ["0", *(str(i + 1) for i in range(len(item["distracteurs"])))])
        return QuestionElec(graine, type_, "", "", 0.0, {}, choix, "0", item["code"])
    tiree = tirer_manche(Niveau("ELEC", "examen", CAS_DE[type_], None), series, graine)
    m = {v: (None if v in tiree.invalides else tiree.voies[v]) for v in VOIES}
    return QuestionElec(graine, type_, tiree.diagnostic_attendu, tiree.serie_id, tiree.instant_t, m,
                        _melanger(alea, CHOIX_DE[type_]), _reponse(type_, m, ref, catalogue))


def serie_elec(graine: int, series, ref: dict, catalogue: dict, elec: dict, regles: dict) -> list[QuestionElec]:
    """Questions d'une partie : graines successives, sans reposer la même situation ni la même protection."""
    vues, serie, g = set(), [], graine
    while len(serie) < regles["nb_questions"]:
        q = question_elec(g, series, ref, catalogue, elec, regles)
        cle = (q.type, q.protection or q.cas)
        if cle not in vues:
            vues.add(cle)
            serie.append(q)
        g += 1
    return serie
