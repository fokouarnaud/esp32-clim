"""Jeu « P/T éclair » (US-H4.2, P-19) : lire une Tsat sur la table pression / température d'un fluide, ou l'inverse.

Valeurs tirées des nœuds de la table du firmware (`fluides_pt`, généré depuis tables_fluides.h, NJ13) : aucune
interpolation, aucune valeur inventée. Point de rosée côté BP, de bulle côté HP ; pression en bar relatif."""
from __future__ import annotations

from dataclasses import dataclass

from .alea import creer_alea, entier

P_LISIBLE_BAR = 0.05  # en dessous, l'aiguille du manifold est sur le zéro : question illisible
VOISINS = 3  # les distracteurs sont pris à 3 nœuds au plus de la réponse (5 °C par nœud)


@dataclass(frozen=True)
class QuestionPT:
    fluide: str
    sens: str  # p_vers_t | t_vers_p
    cote: str  # rosee (BP) | bulle (HP)
    noeud: int
    donnee: float
    reponse: str
    choix: tuple


def _p_rel(table: dict, cote: str, i: int) -> float:
    return table["rosee_abs_bar" if cote == "rosee" else "bulle_abs_bar"][i] - table["p_atm_bar"]


def _texte(table: dict, cote: str, sens: str, i: int) -> str:
    return str(round(table["t_min_c"] + table["pas_c"] * i)) if sens == "p_vers_t" else f"{_p_rel(table, cote, i):.2f}"


def question_pt(graine: int, catalogue: dict, regles: dict) -> QuestionPT:
    alea = creer_alea(graine)
    fluides = sorted(catalogue["fluides_pt"])
    fluide = fluides[entier(alea, len(fluides))]
    table = catalogue["fluides_pt"][fluide]
    cote = ("rosee", "bulle")[entier(alea, 2)]
    sens = ("p_vers_t", "t_vers_p")[entier(alea, 2)]
    n = len(table["rosee_abs_bar"])
    bas, haut = regles["plage_c"][cote]  # rosée : Tsat d'évaporation (BP) ; bulle : de condensation (HP)
    lisibles = [i for i in range(n) if _p_rel(table, cote, i) > P_LISIBLE_BAR
                and bas <= table["t_min_c"] + table["pas_c"] * i <= haut]
    noeud = lisibles[entier(alea, len(lisibles))]
    reponse = _texte(table, cote, sens, noeud)
    pas = regles["ecart_noeuds"]
    voisins = [noeud + pas * k for k in range(-VOISINS, VOISINS + 1) if k and (noeud + pas * k) in lisibles]
    autres = []
    while voisins and len(autres) < regles["nb_choix"] - 1:
        t = _texte(table, cote, sens, voisins.pop(entier(alea, len(voisins))))
        if t != reponse and t not in autres:
            autres.append(t)
    choix = [reponse, *autres]
    melange = []
    while choix:
        melange.append(choix.pop(entier(alea, len(choix))))
    donnee = round(_p_rel(table, cote, noeud), 2) if sens == "p_vers_t" else round(table["t_min_c"] + table["pas_c"] * noeud)
    return QuestionPT(fluide, sens, cote, noeud, donnee, reponse, tuple(melange))


def etoiles_pt(bonnes: int, regles: dict) -> int:
    return sum(bonnes >= s for s in regles["etoiles"])


def serie_pt(graine: int, catalogue: dict, regles: dict) -> list[QuestionPT]:
    """Les questions d'une partie : graines graine, graine + 1… en sautant un point de table déjà posé."""
    vues, serie, g = set(), [], graine
    while len(serie) < regles["nb_questions"]:
        q = question_pt(g, catalogue, regles)
        if (q.fluide, q.cote, q.noeud) not in vues:
            vues.add((q.fluide, q.cote, q.noeud))
            serie.append(q)
        g += 1
    return serie
