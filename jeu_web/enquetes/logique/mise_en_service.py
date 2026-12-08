"""Jeu « Mise en service » (US-H4.3, P-21) : procédure ordonnée, jouée avec le moteur d'intervention (US-H3.11).

Les gestes déjà au catalogue (tirer au vide, recharger à la masse) y sont référencés par défaut et rang, jamais
recopiés ; les autres sont rédigés dans donnees/mise_en_service.json, sourcés, à valider par l'encadreur."""
from __future__ import annotations

from .alea import creer_alea, entier
from .intervention import Geste


def procedure_mes(donnees_mes: dict, catalogue: dict) -> tuple[Geste, ...]:
    actions = {d["code"]: d["actions_depannage"] for d in catalogue["defauts"]}
    valide = bool(donnees_mes.get("valide_encadreur", False))
    gestes = []
    for g in donnees_mes["gestes"]:
        if "catalogue" in g:
            liste = actions.get(g["defaut"], [])
            if not 0 <= g["catalogue"] < len(liste):
                raise ValueError(f"{g['defaut']} : rang {g['catalogue']} absent du catalogue")
            code, libelle = f"{g['defaut']}_ACTION_{g['catalogue']}", liste[g["catalogue"]]
        else:
            code, libelle = g["code"], g["libelle"]
        gestes.append(Geste(code, libelle, g.get("organe"), g["explication_erreur"], donnees_mes["source"], valide,
                            "catalogue" in g))
    return tuple(gestes)


def gestes_melanges(proc: tuple[Geste, ...], graine: int) -> list[Geste]:
    """Ordre de présentation tiré de la graine : la procédure n'est jamais affichée dans l'ordre."""
    alea, reste, sortie = creer_alea(graine), list(proc), []
    while reste:
        sortie.append(reste.pop(entier(alea, len(reste))))
    return sortie
