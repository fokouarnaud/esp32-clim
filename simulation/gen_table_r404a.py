"""Génère la table de saturation R404A embarquée (firmware/lib/ddf_core/src/ddf/r404a_table.h).

Source : CoolProp. Pas de 5 K de -50 à +65 °C. Pression ABSOLUE en bar ; le
firmware interpole la température linéairement en ln(P), ce qui reste à
moins de 0,1 K de CoolProp sur tout le domaine (vérifié par test_thermo).

Usage : python simulation/gen_table_r404a.py
"""
from pathlib import Path

import CoolProp
import CoolProp.CoolProp as CP

T_MIN, T_MAX, PAS = -50, 65, 5
SORTIE = Path(__file__).resolve().parent.parent / "firmware/lib/ddf_core/src/ddf/r404a_table.h"


def main() -> None:
    temps = list(range(T_MIN, T_MAX + 1, PAS))
    rosee = [CP.PropsSI("P", "T", t + 273.15, "Q", 1, "R404A") / 1e5 for t in temps]
    bulle = [CP.PropsSI("P", "T", t + 273.15, "Q", 0, "R404A") / 1e5 for t in temps]
    lignes = [
        "// FICHIER GÉNÉRÉ par simulation/gen_table_r404a.py — NE PAS MODIFIER À LA MAIN.",
        f"// Source : CoolProp {CoolProp.__version__}, R404A, pression absolue (bar).",
        "#pragma once",
        "",
        "namespace ddf {",
        "namespace r404a {",
        "",
        f"constexpr float T_MIN_C = {T_MIN}.0f;",
        f"constexpr float PAS_K = {PAS}.0f;",
        f"constexpr int NB_POINTS = {len(temps)};",
        "",
        "const float P_ROSEE_ABS_BAR[NB_POINTS] = {",
        *[f"    {p:.5f}f,  // {t} degC" for t, p in zip(temps, rosee)],
        "};",
        "",
        "const float P_BULLE_ABS_BAR[NB_POINTS] = {",
        *[f"    {p:.5f}f,  // {t} degC" for t, p in zip(temps, bulle)],
        "};",
        "",
        "}  // namespace r404a",
        "}  // namespace ddf",
        "",
    ]
    SORTIE.write_text("\n".join(lignes), encoding="utf-8")
    print(f"écrit : {SORTIE} ({len(temps)} points)")


if __name__ == "__main__":
    main()
