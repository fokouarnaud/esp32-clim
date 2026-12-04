"""Compile les schémas TikZ/circuitikz de docs/schemas en PDF + PNG autonomes.

Usage : python docs/schemas/construire.py [nom ...]
Sorties dans docs/schemas/_build/ (ignoré par git) : <nom>.pdf et <nom>.png.
La nomenclature (nomenclature.csv -> nomenclature.tex) est régénérée à chaque appel.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
BUILD = ICI / "_build"
FIGURES = ["circuit_frigorifique", "schema_puissance", "schema_commande", "schema_raccordement"]

ENVELOPPE = r"""\documentclass[border=8pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[french]{babel}
\usepackage[scaled=0.95]{helvet}\renewcommand{\familydefault}{\sfdefault}
\usepackage{xcolor,tikz,amsmath,amssymb}
\usepackage[locale=FR]{siunitx}
\input{../styles_schemas}
\begin{document}
\input{../%s}
\end{document}
"""


def compiler(nom: str) -> None:
    src = BUILD / f"{nom}_autonome.tex"
    src.write_text(ENVELOPPE % nom, encoding="utf-8")
    r = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", src.name],
        cwd=BUILD, capture_output=True, text=True, encoding="latin-1",
    )
    if r.returncode != 0:
        lignes = [l for l in r.stdout.splitlines() if l.startswith("!") or l.startswith("l.")]
        sys.exit(f"ÉCHEC {nom} :\n" + "\n".join(lignes[:20]))
    pdf = BUILD / f"{nom}_autonome.pdf"
    shutil.move(pdf, BUILD / f"{nom}.pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "170", "-singlefile", f"{nom}.pdf", nom],
                   cwd=BUILD, check=True)
    print(f"OK  {nom}.pdf / {nom}.png")


# Test d'intégration : préambule identique au gabarit du rapport (tex_export_src/config/preambule.tex)
TEST_RAPPORT = r"""\documentclass[12pt,a4paper]{report}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage[french]{babel}
\usepackage[scaled=0.95]{helvet}\renewcommand{\familydefault}{\sfdefault}
\usepackage[a4paper,top=3cm,bottom=2.8cm,left=2.5cm,right=2.5cm]{geometry}
\usepackage[table]{xcolor}\usepackage{graphicx}\usepackage{tikz}
\usepackage{array,tabularx,longtable,booktabs,multirow}\usepackage{float}
\usepackage{amsmath,amssymb}\usepackage[locale=FR]{siunitx}\usepackage{pdflscape}
\usepackage[hidelinks]{hyperref}
\input{../styles_schemas}
\begin{document}
\chapter{Méthodologie et conception (test d'intégration)}
Voir figures~\ref{fig:circuit-frigorifique}, \ref{fig:schema-puissance} et \ref{fig:schema-commande}.
\def\schemas{../}\input{../inclure_rapport}
\end{document}
"""


def tester_rapport() -> None:
    src = BUILD / "test_rapport.tex"
    src.write_text(TEST_RAPPORT, encoding="utf-8")
    for _ in range(2):  # 2 passes pour les références
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", src.name],
                           cwd=BUILD, capture_output=True, text=True, encoding="latin-1")
    if r.returncode != 0:
        sys.exit("ÉCHEC test_rapport :\n" + "\n".join(l for l in r.stdout.splitlines() if l.startswith("!")))
    alertes = [l for l in r.stdout.splitlines() if "undefined" in l or "Overfull" in l]
    print("OK  test_rapport.pdf" + (" — alertes :\n  " + "\n  ".join(alertes) if alertes else " (0 référence indéfinie, 0 overfull)"))


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    sys.path.insert(0, str(ICI))
    import gen_nomenclature  # noqa: E402  (même dossier)

    gen_nomenclature.main()
    for nom in sys.argv[1:] or FIGURES:
        compiler(nom)
    if not sys.argv[1:]:
        tester_rapport()


if __name__ == "__main__":
    main()
