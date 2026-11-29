"""Génère nomenclature.tex (longtable du rapport) depuis nomenclature.csv (source unique).

Prix : colonne vide = « à relever » (jamais de prix inventé ; DoD Rapport n°4 :
chaque prix porte sa source et sa date, les estimations sont marquées).
"""
import csv
from pathlib import Path

ICI = Path(__file__).resolve().parent
GROUPES = {
    "armoire": "Équipements existants de l'armoire (relevés sur photos, à confirmer sur site)",
    "cfddf": "Équipements ajoutés par le système CF-DDF",
}
ECHAPPE = {"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#", "Ω": r"\si{\ohm}",
           "µ": r"\textmu{}", "×": r"$\times$", "≥": r"$\geq$", "≈": r"$\approx$",
           "–": "--", "—": "---", "«": r"\og{}", "»": r"\fg{}"}


def tex(s: str) -> str:
    for a, b in ECHAPPE.items():
        s = s.replace(a, b)
    return s.replace(" \\fg{}", "\\fg{}").replace("\\og{} ", "\\og{}")


def prix(ligne: dict) -> str:
    if not ligne["prix_unitaire_fcfa"]:
        return r"\textcolor{acompleter}{à relever}"
    return f"{ligne['prix_unitaire_fcfa']} ({tex(ligne['source_prix'])})"


def main() -> None:
    lignes = list(csv.DictReader((ICI / "nomenclature.csv").open(encoding="utf-8"), delimiter=";"))
    out = [
        "% GÉNÉRÉ par docs/schemas/gen_nomenclature.py depuis nomenclature.csv — ne pas éditer.",
        r"{\scriptsize\ifdefined\singlespacing\singlespacing\fi\renewcommand{\arraystretch}{1.15}",
        r"\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}",
        r"\begin{longtable}{@{}L{1.1cm}L{5.1cm}c L{4.2cm}L{1.4cm}L{1.6cm}@{}}",
        r"\toprule \textbf{Repère} & \textbf{Désignation / référence} & \textbf{Qté} & "
        r"\textbf{Rôle} & \textbf{Statut} & \textbf{Prix u. (FCFA)}\\ \midrule\endhead",
        r"\bottomrule\endfoot",
    ]
    for code, titre in GROUPES.items():
        out.append(rf"\rowcolor{{vertclair}}\multicolumn{{6}}{{@{{}}l}}{{\textbf{{{titre}}}}}\\*")
        for l in (x for x in lignes if x["groupe"] == code):
            desig = tex(l["designation"])
            if l["reference"] not in ("", "—"):
                desig += r"\newline{\color{gray}" + tex(l["reference"]) + "}"
            out.append(" & ".join([tex(l["repere"]), desig, l["qte"], tex(l["role"]),
                                   tex(l["statut"]), prix(l)]) + r"\\")
        out.append(r"\addlinespace")
    out += [r"\end{longtable}}"]
    (ICI / "nomenclature.tex").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK  nomenclature.tex ({len(lignes)} lignes)")


if __name__ == "__main__":
    main()
