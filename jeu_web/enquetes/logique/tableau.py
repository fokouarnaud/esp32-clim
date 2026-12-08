"""Tableau des symptômes inversé (US-H3.26, P-27) : « compléter la ligne » et « trouver l'erreur ».

Tout vient de la matrice du catalogue généré (G3, NJ13) ; même graine = même exercice (NJ4)."""
from __future__ import annotations

from dataclasses import dataclass

from .alea import creer_alea, entier
from .modele import GRANDEURS

TYPES = ("completer", "erreurs")
TENDANCES = ("H", "N", "B")


@dataclass(frozen=True)
class Tableau:
    graine: int
    type: str
    defaut: str
    lignes: tuple  # dicts : grandeur, attendu, affiche (erreurs), fausse (erreurs)


@dataclass(frozen=True)
class Correction:
    juste: bool
    lignes: dict  # grandeur -> bool


def _melanger(alea, liste: list) -> list:
    liste = list(liste)
    for i in range(len(liste) - 1, 0, -1):
        j = entier(alea, i + 1)
        liste[i], liste[j] = liste[j], liste[i]
    return liste


def generer_tableau(graine: int, catalogue: dict, regles: dict) -> Tableau:
    alea = creer_alea(graine)
    type_ = TYPES[entier(alea, len(TYPES))]
    n = regles["nb_grandeurs"]
    # « X » (indifférent) ne se demande jamais : seules les lignes ↑ / = / ↓ de la panne servent
    pannes = [d for d in catalogue["defauts"] if sum(t in "HB" for t in d["symptomes"].values()) >= 2
              and sum(t in "HNB" for t in d["symptomes"].values()) >= n]
    d = pannes[entier(alea, len(pannes))]
    row = d["symptomes"]
    symptomes = _melanger(alea, [g for g in GRANDEURS if row[g] in "HB"])
    calmes = _melanger(alea, [g for g in GRANDEURS if row[g] == "N"])
    nb_sym = min(len(symptomes), max(2, n - len(calmes), 2 + entier(alea, n - 1)))
    choisies = symptomes[:nb_sym] + calmes[:n - nb_sym]
    choisies = [g for g in GRANDEURS if g in choisies]  # ordre habituel du tableau
    lignes = []
    if type_ == "completer":
        lignes = [{"grandeur": g, "attendu": row[g]} for g in choisies]
    else:
        nb_err = entier(alea, regles["max_erreurs"] + 1)
        fausses = set(_melanger(alea, choisies)[:nb_err])
        for g in choisies:
            affiche = row[g]
            if g in fausses:
                autres = [t for t in TENDANCES if t != row[g]]
                affiche = autres[entier(alea, len(autres))]
            lignes.append({"grandeur": g, "attendu": row[g], "affiche": affiche, "fausse": g in fausses})
    return Tableau(graine, type_, d["code"], tuple(lignes))


def corriger(t: Tableau, saisie) -> Correction:
    """`saisie` : {grandeur: tendance} pour « completer », ensemble des grandeurs cochées fausses pour « erreurs »."""
    if t.type == "completer":
        res = {l["grandeur"]: saisie.get(l["grandeur"]) == l["attendu"] for l in t.lignes}
    else:
        res = {l["grandeur"]: (l["grandeur"] in saisie) == l["fausse"] for l in t.lignes}
    return Correction(all(res.values()), res)
