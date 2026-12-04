"""État de la figure isométrique par cas (EtatFigure, PRD-8.4) : ce que la figure anime.

Physique : brief F1/F6 et catalogue du firmware ; validation par l'encadreur à faire (US-H3.9).
"""
from __future__ import annotations

import copy

_SAIN = {
    "front_evaporation": 0.95,
    # titre de vapeur à l'entrée de l'évaporateur après la détente au capillaire (vapeur « flash »)
    "titre_entree": 0.20,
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
    e["titre_entree"] = 0.45  # SC ↓ : liquide à peine saturé, beaucoup de vapeur de détente
    e["givre"]["EVA"] = "entree"
    e["teintes"].update(CMP="tiede", CDS="tiede", FDS="tiede", CAP="tiede", ASP="tiede", EVA="froid")  # givré à l'entrée seulement
    e["huile"] = ["CDS", "FDS"]


def _f2(e):  # surcharge : évaporateur noyé, aspiration givrée
    e["front_evaporation"] = 1
    e["titre_entree"] = 0.12  # SC ↑ : liquide bien sous-refroidi, peu de vapeur de détente
    e["titre_sortie"] = 0.90  # du liquide sort de l'évaporateur (retour liquide)
    e["givre"]["ASP"] = "total"
    e["teintes"]["ASP"] = "glace"


def _f3(e):  # condenseur encrassé
    e["encrasse"] = "CDS"
    e["front_evaporation"] = 0.8
    e["titre_entree"] = 0.30  # HP ↑ : liquide plus chaud, détente plus vaporisante


def _f4(e):  # évaporateur pris en glace
    e["givre"]["EVA"] = "total"
    e["front_evaporation"] = 1
    e["titre_sortie"] = 0.97  # échange gêné par la glace : un peu de liquide atteint la sortie


def _f5(e):  # ventilateur évaporateur arrêté
    e["ventilateurs"]["VEV"] = "arret"
    e["front_evaporation"] = 1
    e["titre_sortie"] = 0.95  # sans air brassé, le liquide ne s'évapore plus entièrement
    e["givre"]["EVA"] = "total"
    e["teintes"]["VEV"] = "glace"


def _f6(e):  # bouchon : détente au filtre (givré), liquide accumulé au condenseur
    e["front_evaporation"] = 0.15
    e["titre_entree"] = 0.40  # détente amorcée dans la restriction : mélange déjà très vaporisé
    e["givre"]["FDS"] = "total"
    e["givre"]["EVA"] = "entree"
    e["teintes"].update(CDS="chaud", FDS="glace", CAP="glace", ASP="tiede", EVA="froid")  # givré à l'entrée seulement


def _f7(e):  # compresseur inefficace
    e["front_evaporation"] = 0.6
    e["titre_entree"] = 0.25
    e["teintes"].update(CDS="tiede", EVA="froid")


def _f8(e):  # porte / joint
    e["porte_ouverte"] = True
    e["teintes"]["PORTE"] = "tiede"
    e["givre"]["EVA"] = "total"


def _f9(e):  # sous-tension
    e["alimentation"] = "sous_tension"
    e["front_evaporation"] = 0.8
    e["titre_entree"] = 0.22


def _f10(e):  # sonde P_BP débranchée, machine saine
    e["sondes_debranchees"] = ["P_BP"]


_ECARTS = {"NORMAL": lambda e: None, "F1": _f1, "F2": _f2, "F3": _f3, "F4": _f4, "F5": _f5, "F6": _f6,
           "F7": _f7, "F8": _f8, "F9": _f9, "F10": _f10}


def etat_figure(cas: str) -> dict:
    e = copy.deepcopy(_SAIN)
    _ECARTS[cas](e)
    return e


def titre_vapeur(e: dict, s: float) -> float:
    """Titre de vapeur x (0 = tout liquide, 1 = vapeur sèche) à l'abscisse s (0 entrée, 1 sortie) du serpentin.

    Le mélange entre avec le titre de détente `titre_entree` (NORMAL : 20 % de vapeur, 80 % de liquide), le
    liquide s'évapore progressivement jusqu'au front, où la vapeur est saturée sèche (x = 1) ; au-delà, vapeur
    surchauffée. Évaporateur noyé (front = 1) : il sort encore du liquide (`titre_sortie` < 1).
    Profil linéaire : simplification pédagogique (flux de chaleur supposé uniforme).
    """
    front = e["front_evaporation"]
    x0, x1 = e["titre_entree"], e.get("titre_sortie", 1.0)
    if s >= front:
        return x1 if front >= 1 else 1.0
    return x0 + (x1 - x0) * s / front


def profil_titre(e: dict, n: int = 20) -> list[float]:
    return [round(titre_vapeur(e, k / n), 3) for k in range(n + 1)]
