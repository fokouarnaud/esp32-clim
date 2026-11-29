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


LIGNES_PAR_TABLEAU = 16  # tableaux flottants courts plutôt qu'une longtable (régression longtable v4.24)


def ligne_tex(l: dict) -> str:
    desig = tex(l["designation"])
    if l["reference"] not in ("", "—"):
        desig += r"\newline{\color{gray}" + tex(l["reference"]) + "}"
    return " & ".join([tex(l["repere"]), desig, l["qte"], tex(l["role"]), tex(l["statut"]), prix(l)]) + r"\\"


def main() -> None:
    lignes = list(csv.DictReader((ICI / "nomenclature.csv").open(encoding="utf-8"), delimiter=";"))
    blocs = []  # (titre de groupe, lignes) découpés en tableaux d'au plus LIGNES_PAR_TABLEAU lignes
    for code, titre in GROUPES.items():
        grp = [x for x in lignes if x["groupe"] == code]
        for i in range(0, len(grp), LIGNES_PAR_TABLEAU):
            blocs.append((titre + (" (suite)" if i else ""), grp[i:i + LIGNES_PAR_TABLEAU]))
    out = ["% GÉNÉRÉ par docs/schemas/gen_nomenclature.py depuis nomenclature.csv — ne pas éditer."]
    for n, (titre, grp) in enumerate(blocs, 1):
        out += [r"\begin{table}[H]\centering\scriptsize\renewcommand{\arraystretch}{1.15}",
                rf"\caption{{Nomenclature des composants ({n}/{len(blocs)})}}",
                r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{1.1cm}>{\raggedright\arraybackslash}p{5.1cm}c"
                r">{\raggedright\arraybackslash}p{4.2cm}>{\raggedright\arraybackslash}p{1.4cm}"
                r">{\raggedright\arraybackslash}p{1.6cm}@{}}",
                r"\toprule \textbf{Repère} & \textbf{Désignation / référence} & \textbf{Qté} & "
                r"\textbf{Rôle} & \textbf{Statut} & \textbf{Prix u. (FCFA)}\\ \midrule",
                rf"\rowcolor{{vertclair}}\multicolumn{{6}}{{@{{}}l}}{{\textbf{{{titre}}}}}\\"]
        out += [ligne_tex(l) for l in grp]
        out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (ICI / "nomenclature.tex").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK  nomenclature.tex ({len(lignes)} lignes)")


if __name__ == "__main__":
    main()
