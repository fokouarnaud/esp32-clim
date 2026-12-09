"""Jeu « Moteur et cheval-vapeur » (US-H5.6, PRD-8.10, JF3).

- CV → W : 1 CV = 735,5 W (constante nommée) ;
- ordre de grandeur du courant : I ≈ P / (η · U · cos φ), facteurs lus dans banc_selection.json (même source que le
  banc de sélection, US-H5.9) ;
- bornes : C-R = bobinage de marche, C-S = bobinage de démarrage, R-S = les deux en série (C-R + C-S = R-S) ; le
  commun est la borne qui n'appartient pas à la plus grande lecture, le démarrage est l'autre bout de la plus grande
  lecture prise depuis le commun ; une lecture infinie désigne le bobinage coupé.
Valeurs des bobinages tirées dans les plages de regles_jeu.json (estimation, à valider par l'encadreur)."""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from .alea import creer_alea, entier
from .electricite import _melanger

CV_W = 735.5
TYPES = ("watts", "courant", "commun", "demarrage", "bobinage")
ETATS_BOBINAGE = ("sain", "marche", "demarrage")


@dataclass(frozen=True)
class QuestionMoteur:
    graine: int
    type: str
    cle: str
    choix: tuple
    reponse: str
    cv: str = ""
    mesures: dict = field(default_factory=dict, hash=False)  # paire de bornes ("12", "C-R"…) → Ω, None = infini
    bornes: dict = field(default_factory=dict, hash=False)  # étiquette → C / R / S (pour la correction)


def watts(cv: str) -> int:
    return round(float(Fraction(cv)) * CV_W)


def courant(cv: str, banc: dict) -> float:
    c = banc["compresseur"]
    return round(float(Fraction(cv)) * CV_W / (c["rendement_moteur"] * c["tension_v"] * c["cos_phi"]), 1)


def _resistance(alea, plage, pas) -> float:
    n = int(round((plage[1] - plage[0]) / pas))
    return plage[0] + entier(alea, n + 1) * pas


def _parmi(alea, bonne: str, toutes: list[str], n: int) -> tuple:
    autres = [x for x in dict.fromkeys(toutes) if x != bonne]
    pris = []
    while autres and len(pris) < n - 1:
        pris.append(autres.pop(entier(alea, len(autres))))
    return _melanger(alea, [bonne, *pris])


def question_moteur(graine: int, banc: dict, regles: dict) -> QuestionMoteur:
    alea = creer_alea(graine ^ 0x3070)
    type_ = TYPES[entier(alea, len(TYPES))]
    cvs = banc["puissances_cv"]
    if type_ in ("watts", "courant"):
        cv = cvs[entier(alea, len(cvs))]
        f = (lambda x: str(watts(x))) if type_ == "watts" else (lambda x: str(courant(x, banc)))
        return QuestionMoteur(graine, type_, cv, _parmi(alea, f(cv), [f(x) for x in cvs], regles["nb_choix"]), f(cv), cv=cv)
    r_marche = _resistance(alea, regles["r_marche_ohm"], regles["pas_ohm"])
    r_dem = _resistance(alea, regles["r_demarrage_ohm"], regles["pas_ohm"])
    if type_ == "bobinage":
        etat = ETATS_BOBINAGE[entier(alea, len(ETATS_BOBINAGE))]
        m = {"C-R": None if etat == "marche" else r_marche, "C-S": None if etat == "demarrage" else r_dem,
             "R-S": None if etat != "sain" else r_marche + r_dem}
        return QuestionMoteur(graine, type_, etat, _melanger(alea, list(ETATS_BOBINAGE)), etat, mesures=m)
    # bornes non marquées 1, 2, 3 : on tire quelle étiquette porte C, R et S
    lettres = ["C", "R", "S"]
    ordre = [lettres.pop(entier(alea, len(lettres))) for _ in range(3)]
    bornes = {str(i + 1): l for i, l in enumerate(ordre)}
    valeur = {frozenset("CR"): r_marche, frozenset("CS"): r_dem, frozenset("RS"): r_marche + r_dem}
    m = {a + b: valeur[frozenset(bornes[a] + bornes[b])] for a, b in (("1", "2"), ("1", "3"), ("2", "3"))}
    cherche = "C" if type_ == "commun" else "S"
    reponse = next(k for k, v in bornes.items() if v == cherche)
    return QuestionMoteur(graine, type_, "".join(ordre), _melanger(alea, ["1", "2", "3"]), reponse, mesures=m, bornes=bornes)


def serie_moteur(graine: int, banc: dict, regles: dict) -> list[QuestionMoteur]:
    vues, serie, g = set(), [], graine
    while len(serie) < regles["nb_questions"]:
        q = question_moteur(g, banc, regles)
        if (q.type, q.cle) not in vues:
            vues.add((q.type, q.cle))
            serie.append(q)
        g += 1
    return serie
