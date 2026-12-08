"""Table d'enthalpies du R404A pour le diagramme P-h du jeu (US-H3.29, décision G34).

Source : CoolProp (calcul hors ligne, comme rapport/outils/diagramme_enthalpique.py) ; aucune page ne calcule une
propriété thermodynamique (NJ15). Mêmes températures que la table du firmware (tables_fluides.h : -50 à +60 °C,
pas de 5 °C) ; le test du jeu vérifie que les pressions concordent avec celle-ci.

Usage : python jeu_web/outils/extraire_enthalpie.py [--verifier]   (Python avec CoolProp, pas le .venv du jeu)
"""
import json
import sys
from pathlib import Path

import CoolProp
import CoolProp.CoolProp as CP

F, T_MIN, T_MAX, PAS, K = "R404A", -50, 60, 5, 273.15
SORTIE = Path(__file__).resolve().parent.parent / "donnees" / "enthalpie_r404a.json"


def table() -> dict:
    lignes = []
    for t in range(T_MIN, T_MAX + 1, PAS):
        tk = t + K
        lignes.append({
            "t_c": t,
            "p_rosee_abs_bar": round(CP.PropsSI("P", "T", tk, "Q", 1, F) / 1e5, 5),
            "p_bulle_abs_bar": round(CP.PropsSI("P", "T", tk, "Q", 0, F) / 1e5, 5),
            "h_liq_kj": round(CP.PropsSI("H", "T", tk, "Q", 0, F) / 1e3, 2),
            "h_vap_kj": round(CP.PropsSI("H", "T", tk, "Q", 1, F) / 1e3, 2),
            "cp_liq_kj": round(CP.PropsSI("C", "T", tk, "Q", 0, F) / 1e3, 4),
            "cp_vap_kj": round(CP.PropsSI("C", "T", tk, "Q", 1, F) / 1e3, 4),
        })
    return {"fluide": F, "source": f"CoolProp {CoolProp.__version__}, saturation (rosée Q=1, bulle Q=0)",
            "unites": {"p": "bar absolu", "h": "kJ/kg", "cp": "kJ/(kg.°C)"}, "lignes": lignes}


def main() -> int:
    texte = json.dumps(table(), ensure_ascii=False, indent=1) + "\n"
    if "--verifier" in sys.argv:
        if not SORTIE.exists() or SORTIE.read_text(encoding="utf-8") != texte:
            print("ERREUR : enthalpie_r404a.json périmé, relancer extraire_enthalpie.py")
            return 1
        print("OK : enthalpie_r404a.json à jour.")
        return 0
    SORTIE.write_text(texte, encoding="utf-8")
    print(f"Écrit {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
