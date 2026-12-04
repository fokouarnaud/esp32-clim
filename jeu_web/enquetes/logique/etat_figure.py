"""État de la figure isométrique par cas (EtatFigure, PRD-8.4) : ce que la figure anime.

Physique : brief F1/F6 et catalogue du firmware ; validation par l'encadreur à faire (US-H3.9).
"""
from __future__ import annotations

import copy

_SAIN = {
    "front_evaporation": 0.95,
    "givre": {"EVA": "leger", "FDS": "aucun", "ASP": "aucun"},
    "teintes": {"CMP": "chaud", "CDS": "chaud", "VCD": "tiede", "FDS": "tiede", "CAP": "tiede", "EVA": "glace",
                "VEV": "froid", "ASP": "froid", "PORTE": "froid", "RES_DEG": "froid", "MANIFOLD": "tiede"},
    "huile": [],
    "ventilateurs": {"VCD": "marche", "VEV": "marche"},
    "encrasse": None,
    "porte_ouverte": False,
    "alimentation": "normale",
    "sondes_debranchees": [],
}


def _f1(e):  # fuite : liquide évaporé en quelques cm, condenseur et filtre tièdes, huile aux brasures
    e["front_evaporation"] = 0.15
    e["givre"]["EVA"] = "entree"
    e["teintes"].update(CMP="tiede", CDS="tiede", FDS="tiede", CAP="tiede", ASP="tiede")
    e["huile"] = ["CDS", "FDS"]


def _f2(e):  # surcharge : évaporateur noyé, aspiration givrée
    e["front_evaporation"] = 1
    e["givre"]["ASP"] = "total"
    e["teintes"]["ASP"] = "glace"


def _f3(e):  # condenseur encrassé
    e["encrasse"] = "CDS"
    e["front_evaporation"] = 0.8


def _f4(e):  # évaporateur pris en glace
    e["givre"]["EVA"] = "total"
    e["front_evaporation"] = 1


def _f5(e):  # ventilateur évaporateur arrêté
    e["ventilateurs"]["VEV"] = "arret"
    e["givre"]["EVA"] = "total"
    e["teintes"]["VEV"] = "glace"


def _f6(e):  # bouchon : détente au filtre (givré), liquide accumulé au condenseur
    e["front_evaporation"] = 0.15
    e["givre"]["FDS"] = "total"
    e["givre"]["EVA"] = "entree"
    e["teintes"].update(CDS="chaud", FDS="glace", CAP="glace", ASP="tiede")


def _f7(e):  # compresseur inefficace
    e["front_evaporation"] = 0.6
    e["teintes"].update(CDS="tiede", EVA="froid")


def _f8(e):  # porte / joint
    e["porte_ouverte"] = True
    e["teintes"]["PORTE"] = "tiede"
    e["givre"]["EVA"] = "total"


def _f9(e):  # sous-tension
    e["alimentation"] = "sous_tension"
    e["front_evaporation"] = 0.8


def _f10(e):  # sonde P_BP débranchée, machine saine
    e["sondes_debranchees"] = ["P_BP"]


_ECARTS = {"NORMAL": lambda e: None, "F1": _f1, "F2": _f2, "F3": _f3, "F4": _f4, "F5": _f5, "F6": _f6,
           "F7": _f7, "F8": _f8, "F9": _f9, "F10": _f10}


def etat_figure(cas: str) -> dict:
    e = copy.deepcopy(_SAIN)
    _ECARTS[cas](e)
    return e
