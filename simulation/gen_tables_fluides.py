"""Génère les tables de saturation embarquées (firmware/lib/ddf_core/src/ddf/modele/tables_fluides.h).

Source : CoolProp. Fluides retenus : ceux que CoolProp calcule de façon fiable et réalistes pour
une enceinte négative au Cameroun. R448A / R449A / R452A ne sont pas dans CoolProp : à ajouter
plus tard depuis les abaques P-T publiés par les fabricants (jamais inventés).
Pas de 5 °C de -50 à +65 °C ; pression ABSOLUE en bar ; le firmware interpole T en ln(P).

Usage : python simulation/gen_tables_fluides.py
"""
from pathlib import Path

import CoolProp
import CoolProp.CoolProp as CP

FLUIDES = ["R404A", "R507A", "R22", "R134a", "R290", "R407C"]
T_MIN, T_MAX, PAS = -50, 65, 5
SORTIE = Path(__file__).resolve().parent.parent / "firmware/lib/ddf_core/src/ddf/modele/tables_fluides.h"


def ident(nom: str) -> str:
    return nom.replace("-", "_")


def main() -> None:
    temps = list(range(T_MIN, T_MAX + 1, PAS))
    l = [
        "// FICHIER GÉNÉRÉ par simulation/gen_tables_fluides.py — NE PAS MODIFIER À LA MAIN.",
        f"// Source : CoolProp {CoolProp.__version__}, pression absolue (bar), {T_MIN}..{T_MAX} degC par pas de {PAS} degC.",
        "#pragma once",
        "",
        '#include "ddf/modele/thermo.h"',
        "",
        "namespace ddf {",
        "namespace fluides {",
        "",
        f"constexpr int NB_POINTS = {len(temps)};",
        "",
    ]
    for f in FLUIDES:
        for cote, q in (("ROSEE", 1), ("BULLE", 0)):
            l.append(f"const float {ident(f)}_{cote}[NB_POINTS] = {{")
            for t in temps:
                p = CP.PropsSI("P", "T", t + 273.15, "Q", q, f) / 1e5
                l.append(f"    {p:.5f}f,  // {t} degC")
            l.append("};")
        l.append("")
    l.append(f"const TableFluide TABLES[{len(FLUIDES)}] = {{")
    for f in FLUIDES:
        l.append(f'    {{"{f}", {T_MIN}.0f, {PAS}.0f, NB_POINTS, {ident(f)}_ROSEE, {ident(f)}_BULLE}},')
    l += ["};", "", "}  // namespace fluides", "}  // namespace ddf", ""]
    SORTIE.write_text("\n".join(l), encoding="utf-8")
    print(f"écrit : {SORTIE} ({len(FLUIDES)} fluides, {len(temps)} points)")


if __name__ == "__main__":
    main()
