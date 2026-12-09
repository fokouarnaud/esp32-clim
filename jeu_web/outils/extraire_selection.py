"""Points de fonctionnement du banc de sélection du compresseur (US-H5.9, G41), calculés par CoolProp hors ligne.

Modèle (ordres de grandeur, à valider par l'encadreur) :
- compresseur à piston : débit = ρ_asp · Vs · n · ηv, ηv = 1 − c·((HP/BP)^(1/k) − 1) ; travail = (h2s − h1)/ηis ;
  la cylindrée Vs se déduit de la plaque : à la limite haute de sa plage (t_evap_max, t_cond_plaque), le moteur
  fournit facteur_plaque × sa puissance de plaque (CV × 735,5 W ; la plaque d'un hermétique est une étiquette
  commerciale, le facteur cale un 1/2 CV LBP R404A vers 14 cm³, ordre de grandeur des constructeurs). Un HBP a donc une petite cylindrée, un LBP une grande ;
- évaporateur : Q0 = UA_evap · (T_armoire − T_evap) ; condenseur : Q0 + P = UA_cond · (T_cond − T_ambiante) ;
- armoire : pertes = besoin × (T_ambiante − T_armoire)/(T_ambiante − T_consigne) ; si le compresseur fait plus que
  le besoin à la consigne, le thermostat le fait cycler (temps de marche = besoin / Q0), sinon il tourne sans arrêt
  et l'armoire se stabilise plus haut.
Entrée : donnees/banc_selection.json. Sortie : donnees/selection.json. La page ne fait que lire (NJ15).

Usage : python jeu_web/outils/extraire_selection.py [--verifier]
"""
from __future__ import annotations

import json
import math
import sys
from fractions import Fraction
from pathlib import Path

DONNEES = Path(__file__).resolve().parent.parent / "donnees"
ENTREE, SORTIE = DONNEES / "banc_selection.json", DONNEES / "selection.json"
CV_W = 735.5
P_ATM = 101325.0
K = 273.15


def _cycle(cp, fluide: str, te: float, tc: float, c: dict) -> dict:
    """Débit massique par unité de cylindrée (kg/m³ balayé) et grandeurs du cycle, sous-refroidissement et surchauffe nuls."""
    pe = cp.PropsSI("P", "T", te + K, "Q", 1, fluide)
    pc = cp.PropsSI("P", "T", tc + K, "Q", 0, fluide)
    h1 = cp.PropsSI("H", "P", pe, "Q", 1, fluide)
    s1 = cp.PropsSI("S", "P", pe, "Q", 1, fluide)
    rho1 = cp.PropsSI("D", "P", pe, "Q", 1, fluide)
    h4 = cp.PropsSI("H", "P", pc, "Q", 0, fluide)
    h2s = cp.PropsSI("H", "P", pc, "S", s1, fluide)
    eta_v = max(0.0, 1 - c["espace_mort"] * ((pc / pe) ** (1 / c["exposant_detente"]) - 1))
    return {"pe": pe, "pc": pc, "rho1": rho1, "q0": h1 - h4, "w": (h2s - h1) / c["rendement_isentropique"], "eta_v": eta_v}


def _cylindree(cp, fluide, plage, cv, banc) -> float:
    c, n = banc["compresseur"], banc["compresseur"]["vitesse_tr_min"] / 60
    cy = _cycle(cp, fluide, banc["plages"][plage]["t_evap_max_c"], c["t_cond_plaque_c"], c)
    debit_par_vs = cy["rho1"] * n * cy["eta_v"]
    return c["facteur_plaque"] * float(Fraction(cv)) * CV_W / (debit_par_vs * cy["w"])  # m³ par tour


def _compresseur(cp, fluide, vs, te, tc, banc):
    c = banc["compresseur"]
    cy = _cycle(cp, fluide, te, tc, c)
    m = cy["rho1"] * vs * c["vitesse_tr_min"] / 60 * cy["eta_v"]
    return m * cy["q0"], m * cy["w"], m, cy


def _bissection(f, a, b, n=20):
    fa = f(a)
    for _ in range(n):
        m = (a + b) / 2
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def _equilibre(cp, fluide, vs, t_armoire, banc):
    """T_evap et T_cond qui équilibrent compresseur, évaporateur et condenseur pour une armoire à t_armoire."""
    a = banc["armoire"]
    tc = a["t_ambiante_c"] + 10
    for _ in range(30):
        def ecart(te):
            q0, _, _, _ = _compresseur(cp, fluide, vs, te, tc, banc)
            return q0 - a["ua_evap_w_k"] * (t_armoire - te)
        te = _bissection(ecart, -60.0, t_armoire - 0.01)
        q0, p, m, cy = _compresseur(cp, fluide, vs, te, tc, banc)
        tc_neuf = a["t_ambiante_c"] + (q0 + p) / a["ua_cond_w_k"]
        if abs(tc_neuf - tc) < 1e-3:
            break
        tc = tc_neuf
    return te, tc, q0, p, m, cy


def point(cp, fluide, plage, cv, banc) -> dict:
    a, c = banc["armoire"], banc["compresseur"]
    vs = _cylindree(cp, fluide, plage, cv, banc)
    pertes = lambda t: a["besoin_w"] * (a["t_ambiante_c"] - t) / (a["t_ambiante_c"] - a["t_consigne_c"])  # noqa: E731
    te, tc, q0, p, m, cy = _equilibre(cp, fluide, vs, a["t_consigne_c"], banc)
    if q0 >= pertes(a["t_consigne_c"]):
        t_armoire, marche = a["t_consigne_c"], pertes(a["t_consigne_c"]) / q0
    else:  # tourne sans arrêt : l'armoire se stabilise où la puissance égale les pertes
        t_armoire = _bissection(lambda t: _equilibre(cp, fluide, vs, t, banc)[2] - pertes(t), a["t_consigne_c"], a["t_ambiante_c"] - 0.5)
        te, tc, q0, p, m, cy = _equilibre(cp, fluide, vs, t_armoire, banc)
        marche = 1.0
    courant = p / (c["rendement_moteur"] * c["tension_v"] * c["cos_phi"])
    section = math.pi * (banc["aspiration"]["diametre_int_mm"] / 2000) ** 2
    pl = banc["plages"][plage]
    return {"fluide": fluide, "plage": plage, "cv": cv,
            "cylindree_cm3": round(vs * 1e6, 1), "puissance_plaque_w": round(float(Fraction(cv)) * CV_W),
            "t_armoire_c": round(t_armoire, 1), "t_evap_c": round(te, 1), "t_cond_c": round(tc, 1),
            "bp_bar": round((cy["pe"] - P_ATM) / 1e5, 2), "hp_bar": round((cy["pc"] - P_ATM) / 1e5, 2),
            "puissance_froid_w": round(q0), "puissance_absorbee_w": round(p / c["rendement_moteur"]),
            "rejet_condenseur_w": round(q0 + p), "courant_a": round(courant, 2),
            "temps_marche": round(marche, 3), "debit_g_s": round(m * 1000, 2),
            "vitesse_aspiration_m_s": round(m / (cy["rho1"] * section), 2),
            "dans_plage": pl["t_evap_min_c"] <= te <= pl["t_evap_max_c"]}


def construire() -> dict:
    import CoolProp
    import CoolProp.CoolProp as cp
    banc = json.loads(ENTREE.read_text(encoding="utf-8"))
    points = [point(cp, f, pl, cv, banc) for f in banc["fluides"] for pl in banc["plages"] for cv in banc["puissances_cv"]]
    return {"version": 1, "source": f"CoolProp {CoolProp.__version__} (outils/extraire_selection.py)", "points": points}


def main(argv: list[str]) -> int:
    texte = json.dumps(construire(), ensure_ascii=False, indent=1) + "\n"
    if "--verifier" in argv:
        if not SORTIE.exists() or SORTIE.read_text(encoding="utf-8").replace("\r\n", "\n") != texte:
            print("ERREUR : selection.json périmé, relancer extraire_selection.py")
            return 1
        print("OK : selection.json à jour.")
        return 0
    SORTIE.write_text(texte, encoding="utf-8")
    print(f"Écrit {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
