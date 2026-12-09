"""Propriétés des fluides du jeu « Fluides, huiles et moteurs » (US-H5.1, PRD-8.10), calculées par CoolProp.

Hors ligne seulement (NJ15) : à lancer avec un Python qui a CoolProp ; la page ne fait que lire le JSON produit.
La liste des fluides vient de donnees/fluides_huiles.json (rédigé, sourcé).

Usage : python jeu_web/outils/extraire_fluides.py [--verifier]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

DONNEES = Path(__file__).resolve().parent.parent / "donnees"
SORTIE = DONNEES / "fluides.json"
P_ATM = 101325.0
T_EVAP_C = -25.0   # point de rosée côté BP d'un froid négatif
T_COND_C = 40.0    # point de bulle côté HP


def _r(x: float | None, n: int = 2):
    return None if x is None else round(x, n)


def construire() -> dict:
    import CoolProp
    import CoolProp.CoolProp as CP

    codes = json.loads((DONNEES / "fluides_huiles.json").read_text(encoding="utf-8"))["fluides"]
    sortie = {}
    for code in codes:
        t_crit = CP.PropsSI("Tcrit", code) - 273.15
        p_triple = CP.PropsSI("ptriple", code)
        if p_triple < P_ATM:
            t_bulle = CP.PropsSI("T", "P", P_ATM, "Q", 0, code) - 273.15
            t_rosee = CP.PropsSI("T", "P", P_ATM, "Q", 1, code) - 273.15
            t_eb, glissement = t_bulle, t_rosee - t_bulle
        else:  # le CO2 n'a pas de liquide à la pression atmosphérique : il sublime
            t_eb, glissement = None, 0.0
        p_bp = CP.PropsSI("P", "T", T_EVAP_C + 273.15, "Q", 1, code) if T_EVAP_C + 273.15 > CP.PropsSI("Ttriple", code) else None
        p_hp = CP.PropsSI("P", "T", T_COND_C + 273.15, "Q", 0, code) if T_COND_C < t_crit else None
        sortie[code] = {
            "t_ebullition_c": _r(t_eb),
            "glissement_c": _r(glissement),
            "p_rosee_bp_bar": _r(None if p_bp is None else (p_bp - P_ATM) / 1e5),
            "p_bulle_hp_bar": _r(None if p_hp is None else (p_hp - P_ATM) / 1e5),
            "t_critique_c": _r(t_crit, 1),
            "p_critique_bar": _r(CP.PropsSI("pcrit", code) / 1e5, 1),
            "p_triple_bar": _r(p_triple / 1e5),
        }
    return {"version": 1,
            "source": f"CoolProp {CoolProp.__version__} (outils/extraire_fluides.py) ; pressions relatives en bar",
            "reperes": {"t_evap_c": T_EVAP_C, "t_cond_c": T_COND_C, "p_atm_pa": P_ATM},
            "fluides": sortie}


def main(argv: list[str]) -> int:
    texte = json.dumps(construire(), ensure_ascii=False, indent=1) + "\n"
    if "--verifier" in argv:
        if not SORTIE.exists() or SORTIE.read_text(encoding="utf-8").replace("\r\n", "\n") != texte:
            print("ERREUR : fluides.json périmé, relancer extraire_fluides.py")
            return 1
        print("OK : fluides.json à jour.")
        return 0
    SORTIE.write_text(texte, encoding="utf-8")
    print(f"Écrit {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
