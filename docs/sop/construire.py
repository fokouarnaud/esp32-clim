"""Construit les guides en PDF par LaTeX (pandoc puis lualatex/latexmk) depuis leurs sources Markdown.

Source unique : le Markdown de docs/. Usage (depuis la racine) : python docs/sop/construire.py
Sorties : docs/sop/<code>.pdf ; fichiers de compilation dans docs/sop/_build/ (ignorés par git)."""
import pathlib
import re
import shutil
import subprocess
import sys

RACINE = pathlib.Path(__file__).resolve().parents[2]
ICI = RACINE / "docs" / "sop"
BUILD = ICI / "_build"
GUIDES = [  # (source, nom du PDF, code en en-tête, titre)
    ("docs/SOP_firmware_velxio.md", "SOP_firmware_velxio", "SOP-FW-01",
     "SOP -- Comprendre, tester et simuler le firmware CF-DDF"),
    ("docs/reproduire_demos.md", "reproduire_demos", "SOP-FW-02",
     "Reproduire les démonstrations CF-DDF"),
    ("docs/guide_debutant_firmware.md", "guide_debutant_firmware", "SOP-FW-03",
     "Guide du débutant -- du capteur à l'alerte"),
]
AUTEURS = "Fokou Arnaud, Naoussi Leonel -- CFP La Vocation, Froid et climatisation"


def construire(source: str, nom: str, code: str, titre: str) -> pathlib.Path:
    BUILD.mkdir(parents=True, exist_ok=True)
    tex = BUILD / f"{nom}.tex"
    texte = (RACINE / source).read_text(encoding="utf-8")
    lignes = texte.splitlines()
    if lignes and lignes[0].startswith("# "):  # le titre du Markdown devient le titre du document
        texte = "\n".join(lignes[1:])
    subprocess.run(["pandoc", "-f", "markdown-implicit_figures", "-t", "latex", "-s", "-o", str(tex),
                    "--shift-heading-level-by=-1", "--toc", "--toc-depth=2",
                    "--syntax-highlighting=none",
                    "-M", f"title={titre}", "-M", f"author={AUTEURS}", "-M", "date=Version du 11/12/2026",
                    "-M", "lang=fr-FR",
                    "-V", "documentclass=article", "-V", "papersize=a4", "-V", "fontsize=11pt",
                    "-V", "geometry=top=2.4cm,bottom=2.4cm,left=2cm,right=2cm,headheight=15pt",
                    "-V", "colorlinks=true", "-V", "linkcolor=vertfonce", "-V", "urlcolor=vertfonce",
                    "-V", "toccolor=vertnuit",
                    "-H", str(ICI / "entete.tex"),
                    "-V", f"header-includes=\\newcommand{{\\guidecode}}{{{code}}}"],
                   input=texte.encode("utf-8"), check=True, cwd=RACINE)
    # chemins et commandes en ligne : coupure permise après / \\ . _ (tableaux étroits)
    corps = tex.read_text(encoding="utf-8")
    def coupable(m):
        x = m.group(1).replace("/", "/\\allowbreak{}").replace("\\textbackslash{}", "\\textbackslash{}\\allowbreak{}")
        x = x.replace("\\_", "\\_\\allowbreak{}").replace(".", ".\\allowbreak{}")
        return "\\texttt{" + x + "}"
    corps = re.sub(r"\\texttt\{((?:[^{}]|\{[^{}]*\})*)\}", coupable, corps)
    # un bloc de code (schéma, commandes) n'est jamais coupé entre deux pages
    def bloc(m):
        n = m.group(0).count("\n")
        return "\\needspace{" + str(n + 2) + "\\baselineskip}\n" + m.group(0)
    corps = re.sub(r"\\begin\{verbatim\}.*?\\end\{verbatim\}", bloc, corps, flags=re.S)
    tex.write_text(corps, encoding="utf-8")
    for _ in range(1):
        subprocess.run(["latexmk", "-lualatex", "-interaction=nonstopmode", "-halt-on-error",
                        f"-outdir={BUILD}", str(tex)], check=True, cwd=BUILD,
                       stdout=subprocess.DEVNULL)
    pdf = ICI / f"{nom}.pdf"
    shutil.copyfile(BUILD / f"{nom}.pdf", pdf)
    journal = (BUILD / f"{nom}.log").read_text(encoding="utf-8", errors="replace")
    manquants = [l for l in journal.splitlines() if "Missing character" in l]
    if manquants:
        print(f"ATTENTION {nom} : {len(manquants)} caractères absents des polices", *sorted(set(manquants))[:8], sep="\n  ")
    print(f"{pdf.relative_to(RACINE)} construit")
    return pdf


if __name__ == "__main__":
    choix = sys.argv[1:]
    for g in GUIDES:
        if not choix or g[1] in choix:
            construire(*g)
