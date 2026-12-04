"""Génère la matrice symptômes - défauts et les fiches F1..F10 du rapport (US-H2).

Usage : python rapport/outils/gen_matrice.py

Source UNIQUE : le cœur ddf_core du firmware (kMatrice de diagnostic/matrice.cpp et kCatalogue de
modele/modele.cpp). exporter_matrice.cpp est compilé avec ce cœur et imprime les données ; aucun
symbole ni texte n'est recopié ici. Sortie : rapport/figures/matrice_symptomes.tex.

Les textes du firmware sont en ASCII (ils partent aussi par SMS et sur l'écran OLED) : seuls les
accents sont rétablis pour l'impression, par une table de mots (ACCENTS) : après toute modification
du catalogue, relire les mots produits (python rapport/outils/gen_matrice.py --mots).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
ICI = Path(__file__).resolve().parent
CORE = RACINE / "firmware" / "lib" / "ddf_core" / "src"
SORTIE = RACINE / "rapport" / "figures" / "matrice_symptomes.tex"
GXX = Path.home() / ".platformio" / "packages" / "toolchain-gccmingw32" / "bin" / "g++.exe"

# Ordre de l'énumération Grandeur (diagnostic/reference.h) ; contrôlé par NB_GRANDEURS.
GRANDEURS = [
    ("BP", r"Tsat évap. (BP)"), ("HP", r"Tsat cond. (HP)"), ("SH", "Surchauffe"),
    ("SC", "Sous-refroid."), ("APP_CD", "Approche cond."), ("DT_REF", r"$\Delta T$ refoul."),
    ("I_CMP", "I comp. (norm.)"), ("I_VEV", "I ventil. évap."), ("T_AMB", "T enceinte"),
    ("U_SEC", "U secteur"),
]
SYMBOLE = {"H": r"$\uparrow$", "B": r"$\downarrow$", "N": r"$=$", "X": r"\textcolor{gray}{$\cdot$}"}

ACCENTS = {
    "a": "à", "abime": "abîmé", "arret": "arrêt", "prevoir": "prévoir", "confirme": "confirmé", "bloquee": "bloquée", "cablage": "câblage", "casses": "cassés",
    "Controler": "Contrôler", "controler": "contrôler", "coupee": "coupée", "debranchee": "débranchée",
    "Debit": "Débit", "declenchement": "déclenchement", "defaut": "défaut", "Defaut": "Défaut",
    "degager": "dégager", "Degivrage": "Dégivrage", "degivrage": "dégivrage", "degrade": "dégradée",
    "deshydrateur": "déshydrateur", "detecteur": "détecteur", "detente": "détente",
    "Echange": "Échange", "echangeur": "échangeur", "echauffement": "échauffement",
    "elevee": "élevée", "elevees": "élevées", "encrasse": "encrassé", "Entree": "Entrée",
    "Evaporateur": "Évaporateur", "evaporateur": "évaporateur", "excedent": "excédent",
    "fermee": "fermée", "givre": "givré", "grille": "grillé", "helice": "hélice",
    "Humidite": "Humidité", "impuretes": "impuretés", "liberer": "libérer", "mecanique": "mécanique",
    "necessaire": "nécessaire", "obstrue": "obstrué", "prolongee": "prolongée", "Recuperer": "Récupérer",
    "recycle": "recyclé", "reduit": "réduit", "regles": "règles", "regulateur": "régulateur",
    "remontee": "remontée", "reparer": "réparer", "Reseau": "Réseau", "resistance": "résistance",
    "sature": "saturé", "signalee": "signalée", "sous-alimente": "sous-alimenté",
    "Surintensite": "Surintensité", "temperature": "température", "tres": "très", "uses": "usés",
    "Verifier": "Vérifier", "verifier": "vérifier",
    "aeration": "aération", "aere": "aéré", "apres": "après", "arrete": "arrêté", "cable": "câble",
    "confirmee": "confirmée", "defectueux": "défectueux", "delestage": "délestage",
    "demarrage": "démarrage", "frequent": "fréquent", "grippe": "grippé", "rearmement": "réarmement",
    "severe": "sévère", "sous-dimensionne": "sous-dimensionné",
}
def accentuer(texte: str) -> str:
    def mot(m: re.Match) -> str:
        w = m.group(0)
        return ACCENTS.get(w, w)
    return re.sub(r"[A-Za-z][A-Za-z\-]*", mot, texte)


def tex(s: str) -> str:
    s = accentuer(s)
    for a, b in {"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#"}.items():
        s = s.replace(a, b)
    return s.replace(" ; ", "~; ").replace(" : ", "~: ")


def exporter() -> list[list[str]]:
    gxx = str(GXX) if GXX.exists() else shutil.which("g++")
    if not gxx:
        sys.exit("g++ introuvable (installer l'env native de PlatformIO)")
    env = dict(os.environ, PATH=str(Path(gxx).parent) + os.pathsep + os.environ.get("PATH", ""))
    (ICI / "_build").mkdir(exist_ok=True)
    exe = ICI / "_build" / ("exporter_matrice.exe" if os.name == "nt" else "exporter_matrice")
    sources = sorted(str(p) for p in (CORE / "ddf").rglob("*.cpp"))
    subprocess.run([gxx, "-std=gnu++14", "-O1", "-Wall", "-Wextra", "-Werror", f"-I{CORE}",
                    str(ICI / "exporter_matrice.cpp"), *sources, "-o", str(exe)], check=True, env=env)
    lignes = subprocess.run([str(exe)], check=True, env=env, capture_output=True,
                            text=True, encoding="ascii").stdout.splitlines()
    entete, *defauts = [l.split("\t") for l in lignes if not l.startswith("SURETE\t")]
    FICHES_SURETE[:] = [l.split("\t")[1:] for l in lignes if l.startswith("SURETE\t")]
    if entete != ["NB_GRANDEURS", str(len(GRANDEURS))]:
        sys.exit(f"Le firmware a {entete[1]} grandeurs, le générateur en connaît {len(GRANDEURS)}")
    return defauts


def tableau_matrice(defauts: list[list[str]]) -> list[str]:
    n = len(GRANDEURS)
    l = [r"\begin{table}[H]\centering\footnotesize\setlength{\tabcolsep}{3pt}",
         r"\caption{Matrice symptômes -- défauts~: tendance attendue de chaque grandeur par rapport à "
         r"la référence saine apprise ($\uparrow$ hausse, $\downarrow$ baisse, $=$ inchangée, "
         r"\textcolor{gray}{$\cdot$} non discriminante)}\label{tab:matrice}",
         r"\begin{tabularx}{\textwidth}{@{}l>{\raggedright\arraybackslash}X"
         + r">{\centering\arraybackslash}p{0.98cm}" * n + "@{}}",
         r"\toprule",
         r"\textbf{Code} & \textbf{Défaut} & "
         + " & ".join(r"\makebox[0pt][l]{\rotatebox{60}{" + lab + "}}" for _, lab in GRANDEURS) + r"\\",
         r"\midrule"]
    for i, d in enumerate(defauts):
        code, libelle, tendances = d[0], d[1], d[7:]
        couleur = r"\rowcolor{vertclair}" if i % 2 else ""
        if all(t == "X" for t in tendances):  # F10 : règle dédiée, hors matrice
            l.append(couleur + rf"\textbf{{{code}}} & {tex(libelle)} & \multicolumn{{{n}}}{{>{{\raggedright\arraybackslash}}p{{9.6cm}}}}"
                     r"{\textit{règle dédiée~: toute voie invalide lève F10 et désactive les règles qui l'utilisent}}\\")
        else:
            l.append(couleur + rf"\textbf{{{code}}} & {tex(libelle)} & "
                     + " & ".join(SYMBOLE[t] for t in tendances) + r"\\")
    l += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    return l


def tableaux_fiches(defauts: list[list[str]]) -> list[str]:
    l = []
    moities = [defauts[:5], defauts[5:]]
    for k, bloc in enumerate(moities, 1):
        l += [r"\begin{table}[H]\centering\scriptsize\renewcommand{\arraystretch}{1.25}",
              rf"\caption{{Fiche de dépannage des défauts ({k}/{len(moities)})~: causes, conséquences "
              r"et action (catalogue du firmware, affiché sur la page web et envoyé par SMS)}"
              + (r"\label{tab:fiches}" if k == 1 else ""),
              r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}p{2.3cm}"
              r">{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}X@{}}",
              r"\toprule \textbf{Défaut} & \textbf{Causes} & \textbf{Conséquences} & \textbf{Action de dépannage}\\",
              r"\midrule"]
        for i, d in enumerate(bloc):
            code, libelle, gravite, _coupure, causes, consequences, action = d[:7]
            couleur = r"\rowcolor{vertclair}" if i % 2 else ""
            l.append(couleur + rf"\textbf{{{code}}} {tex(libelle)}\newline\textcolor{{gray}}{{{gravite}}} & "
                     f"{tex(causes)} & {tex(consequences)} & {tex(action)}" + r"\\")
        l += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    return l


# Fiche des 3 coupures de sûreté (ddf/surete/fiche_surete.cpp), remplie par exporter().
FICHES_SURETE: list[list[str]] = []


def tableau_surete(fiches: list[list[str]]) -> list[str]:
    l = [r"\begin{table}[H]\centering\scriptsize\renewcommand{\arraystretch}{1.25}",
         r"\caption{Fiche des trois coupures de sûreté~: seules conditions qui ouvrent le relais du "
         r"compresseur (catalogue du firmware, affiché sur l'écran OLED et la page web)}\label{tab:fiche-surete}",
         r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}p{2.1cm}"
         r">{\raggedright\arraybackslash}p{2.6cm}>{\raggedright\arraybackslash}X"
         r">{\centering\arraybackslash}p{1.2cm}>{\raggedright\arraybackslash}X@{}}",
         r"\toprule \textbf{Coupure} & \textbf{Déclenchement} & \textbf{Causes probables} & "
         r"\textbf{Défauts à rechercher} & \textbf{Action}\\",
         r"\midrule"]
    for i, (code, libelle, declenchement, causes, defauts, action) in enumerate(fiches):
        couleur = r"\rowcolor{vertclair}" if i % 2 else ""
        l.append(couleur + rf"\textbf{{{tex(code)}}}\newline {tex(libelle)} & {tex(declenchement)} & "
                 f"{tex(causes)} & {tex(defauts)} & {tex(action)}" + r"\\")
    l += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    return l


def main() -> None:
    defauts = exporter()
    if "--mots" in sys.argv:
        texte = " ".join(accentuer(c) for d in defauts for c in d[1:7])
        texte += " " + " ".join(accentuer(c) for f in FICHES_SURETE for c in f[1:])
        print(" ".join(sorted(set(re.findall(r"[^\W\d_][\w'-]*", texte)), key=str.lower)))
        return
    coupures = [d[0] for d in defauts if d[3] == "1"]
    out = ["% GÉNÉRÉ par rapport/outils/gen_matrice.py depuis le cœur ddf_core — ne pas éditer.",
           rf"\newcommand{{\NbDefautsCoupure}}{{{len(coupures)}}}"]
    out += tableau_matrice(defauts) + tableaux_fiches(defauts) + tableau_surete(FICHES_SURETE)
    SORTIE.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK  {SORTIE.relative_to(RACINE)} ({len(defauts)} défauts, {len(GRANDEURS)} grandeurs, "
          f"{len(coupures)} défaut(s) autorisant la coupure)")


if __name__ == "__main__":
    main()
