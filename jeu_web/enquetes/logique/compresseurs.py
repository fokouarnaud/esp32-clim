"""Jeu « Types de compresseurs » (US-H5.10, G43, PRD-8.10).

Chaque question montre un compresseur (une figure anatomy par modèle) et demande sa technologie de compression, son
enveloppe, le nom de l'organe repéré ou la conduite à tenir quand son moteur grille. Réponses lues dans
compresseurs_types.json ; tirage déterministe par la graine."""
from __future__ import annotations

from dataclasses import dataclass

from .alea import creer_alea, entier
from .electricite import _melanger

TYPES = ("technologie", "enveloppe", "organe", "panne")


@dataclass(frozen=True)
class QuestionCompresseur:
    graine: int
    type: str
    figure: str      # modèle dessiné (clé de « modeles »)
    organe: str      # organe repéré (question « organe »), sinon ""
    choix: tuple
    reponse: str


def _parmi(alea, bonne: str, toutes: list[str], n: int) -> tuple:
    autres = [x for x in dict.fromkeys(toutes) if x != bonne]
    pris = []
    while autres and len(pris) < n - 1:
        pris.append(autres.pop(entier(alea, len(autres))))
    return _melanger(alea, [bonne, *pris])


def question_compresseur(graine: int, donnees: dict, regles: dict) -> QuestionCompresseur:
    alea = creer_alea(graine ^ 0x5C70)
    type_ = TYPES[entier(alea, len(TYPES))]
    modeles = [n for n, m in donnees["modeles"].items() if type_ != "organe" or m["organes"]]
    figure = modeles[entier(alea, len(modeles))]
    m = donnees["modeles"][figure]
    if type_ == "organe":
        organe = m["organes"][entier(alea, len(m["organes"]))]
        return QuestionCompresseur(graine, type_, figure, organe, _parmi(alea, organe, list(donnees["organes"]), regles["nb_choix"]), organe)
    if type_ == "panne":
        bonne = donnees["panne_moteur"]["par_enveloppe"][m["enveloppe"]]
        return QuestionCompresseur(graine, type_, figure, "", _melanger(alea, list(donnees["panne_moteur"]["choix"])), bonne)
    bonne = m[type_]
    toutes = list(donnees["technologies" if type_ == "technologie" else "enveloppes"])
    return QuestionCompresseur(graine, type_, figure, "", _melanger(alea, toutes), bonne)


def serie_compresseurs(graine: int, donnees: dict, regles: dict) -> list[QuestionCompresseur]:
    vues, serie, g = set(), [], graine
    while len(serie) < regles["nb_questions"]:
        q = question_compresseur(g, donnees, regles)
        if (q.type, q.figure, q.organe) not in vues:
            vues.add((q.type, q.figure, q.organe))
            serie.append(q)
        g += 1
    return serie
