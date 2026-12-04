"""Génère la nomenclature du rapport depuis nomenclature.csv (source unique).

Sorties :
  nomenclature.tex          tableaux du chapitre 3 (prix unitaire + fournisseur) et budget
  nomenclature_sources.tex  annexe : liens des fiches produits et planche des captures d'écran

Prix : colonne vide = « à relever » (jamais de prix inventé ; DoD Rapport n°4 : chaque prix porte
sa source et sa date, les estimations sont marquées « est. »). Les captures sont dans
docs/preuves/prix/<capture>.jpg (plusieurs captures séparées par « + »).
"""
import csv
from collections import defaultdict
from pathlib import Path

ICI = Path(__file__).resolve().parent
CAPTURES = "../docs/preuves/prix/"  # chemin vu depuis rapport/main.tex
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


def fcfa(n: float) -> str:
    return f"{round(n):,}".replace(",", "\\,")


def fournisseur(l: dict) -> str:
    return l["source_prix"].split(",")[0].strip()


def estimation(l: dict) -> bool:
    return "estimation" in l["source_prix"]


def prix(l: dict) -> str:
    if not l["prix_unitaire_fcfa"]:
        return r"\textcolor{acompleter}{à relever}"
    court = fournisseur(l).split(" (")[0]
    return (fcfa(float(l["prix_unitaire_fcfa"])) + (r" \textit{est.}" if estimation(l) else "")
            + r"\newline{\color{gray}" + tex(court) + "}")


LIGNES_PAR_TABLEAU = 16  # tableaux flottants courts plutôt qu'une longtable (régression longtable v4.24)


def ligne_tex(l: dict) -> str:
    desig = tex(l["designation"])
    if l["reference"] not in ("", "—"):
        desig += r"\newline{\color{gray}" + tex(l["reference"]) + "}"
    return " & ".join([tex(l["repere"]), desig, l["qte"], tex(l["role"]), tex(l["statut"]), prix(l)]) + r"\\"


def budget(lignes: list) -> list:
    """Budget CF-DDF : achats à faire et matériel déjà possédé, par fournisseur."""
    cf = [l for l in lignes if l["groupe"] == "cfddf"]
    par_fourn = defaultdict(lambda: [0, 0])  # total, nombre de lignes
    possede = sum(int(l["qte"]) * float(l["prix_unitaire_fcfa"]) for l in cf
                  if l["statut"] == "possédé" and l["prix_unitaire_fcfa"])
    est = 0
    for l in cf:
        if l["statut"] != "à acheter" or not l["prix_unitaire_fcfa"]:
            continue
        m = int(l["qte"]) * float(l["prix_unitaire_fcfa"])
        par_fourn[fournisseur(l)][0] += m
        par_fourn[fournisseur(l)][1] += 1
        if estimation(l):
            est += m
    a_relever = [l["repere"] if l["repere"] != "—" else l["designation"].split(",")[0]
                 for l in cf if l["statut"] == "à acheter" and not l["prix_unitaire_fcfa"]]
    total = sum(v[0] for v in par_fourn.values())
    o = [rf"\newcommand{{\BudgetAchats}}{{{fcfa(total)}}}",
         rf"\newcommand{{\BudgetEstime}}{{{fcfa(est)}}}",
         rf"\newcommand{{\BudgetPossede}}{{{fcfa(possede)}}}",
         rf"\newcommand{{\BudgetARelever}}{{{len(a_relever)}}}",
         r"\begin{table}[H]\centering\small",
         r"\caption{Budget des achats CF-DDF par fournisseur (prix relevés en ligne le 02/12/2026, "
         r"hors livraison)}\label{tab:budget}",
         r"\begin{tabular}{@{}l c r@{}}", r"\toprule",
         r"\textbf{Fournisseur} & \textbf{Lignes} & \textbf{Montant (FCFA)}\\ \midrule"]
    for f, (m, n) in sorted(par_fourn.items(), key=lambda x: -x[1][0]):
        o.append(rf"{tex(f)} & {n} & {fcfa(m)}\\")
    o += [r"\midrule",
          rf"\textbf{{Total des achats chiffrés}} & {sum(v[1] for v in par_fourn.values())} & \textbf{{{fcfa(total)}}}\\",
          rf"\quad dont estimations (\textit{{est.}}) & & {fcfa(est)}\\",
          rf"Matériel déjà possédé (valeur de remplacement) & & {fcfa(possede)}\\",
          rf"Lignes encore à relever & {len(a_relever)} & \\",
          rf"\multicolumn{{3}}{{@{{}}l}}{{\footnotesize\quad {tex(', '.join(a_relever))}}}\\",
          r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return o


# Recadrage des captures (pixels, image 1280 x 860) : nom du produit et prix lisibles.
CADRES = {"kameu-cm.com": (20, 240, 1240, 640), "komtech.app": (60, 130, 1200, 560),
          "composantsfaciles": (320, 280, 1260, 610), "ubuy.cm": (330, 180, 1260, 700)}
LIGNES_SOURCES = 13
CAPTURES_PAR_FIGURE = 6


def lien(u: str) -> str:
    """Lien cliquable complet, texte court lisible à l'impression (domaine + fin du chemin)."""
    hote = u.split("/")[2].replace("www.", "")
    fin = u.rstrip("/").split("/")[-1].replace("search/?q=", "")
    if "?q=" in fin:
        fin = "recherche " + fin.split("?q=")[1]
    fin = fin.replace("%20", " ").replace(".html", "")
    fin = fin if len(fin) <= 34 else fin[:32] + "…"
    return r"\href{" + u.replace("%", r"\%").replace("#", r"\#") + "}{" + tex(hote + " : " + fin) + "}"


def cadre(url: str) -> str:
    for cle, (x0, y0, x1, y1) in CADRES.items():
        if cle in url:
            return f"trim={x0} {860 - y1} {1280 - x1} {y0},clip,"
    return ""


def sources(lignes: list) -> list:
    # Lignes chiffrées, et lignes « à relever » qui citent une offre de référence capturée.
    cf = [l for l in lignes if l["groupe"] == "cfddf" and (l["prix_unitaire_fcfa"] or l["capture"])]
    o = ["% GÉNÉRÉ par docs/schemas/gen_nomenclature.py depuis nomenclature.csv — ne pas éditer."]
    for i in range(0, len(cf), LIGNES_SOURCES):
        n, tot = i // LIGNES_SOURCES + 1, (len(cf) + LIGNES_SOURCES - 1) // LIGNES_SOURCES
        o += [r"\begin{table}[H]\centering\scriptsize\renewcommand{\arraystretch}{1.15}",
              rf"\caption{{Sources des prix de la nomenclature ({n}/{tot}), relevés le 02/12/2026}}"
              + (r"\label{tab:sources-prix}" if n == 1 else ""),
              r"\begin{tabularx}{\textwidth}{@{}l>{\raggedright\arraybackslash}p{2.9cm}"
              r">{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}p{5.6cm}@{}}",
              r"\toprule \textbf{Repère} & \textbf{Fournisseur} & \textbf{Remarque} & \textbf{Fiche produit}\\ \midrule"]
        for l in cf[i:i + LIGNES_SOURCES]:
            rem = l["source_prix"].split(";", 1)[1].strip() if ";" in l["source_prix"] else ""
            liens = r"\newline ".join(lien(u) for u in l["url"].split())
            o.append(rf"{tex(l['repere'])} & {tex(fournisseur(l))} & {tex(rem)} & {liens}\\")
        o += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    # Planche des captures recadrées, 2 par ligne
    vues, caps = set(), []
    for l in cf:
        urls = l["url"].split()
        for j, c in enumerate(l["capture"].split("+")):
            if c and c not in vues:
                vues.add(c)
                caps.append((c, l["repere"], fournisseur(l), urls[min(j, len(urls) - 1)]))
    nb = (len(caps) + CAPTURES_PAR_FIGURE - 1) // CAPTURES_PAR_FIGURE
    for i in range(0, len(caps), CAPTURES_PAR_FIGURE):
        o += [r"\begin{figure}[H]\centering"]
        for k, (c, rep, f, u) in enumerate(caps[i:i + CAPTURES_PAR_FIGURE]):
            o.append(rf"\begin{{minipage}}[t]{{0.485\textwidth}}\centering"
                     rf"\fbox{{\includegraphics[{cadre(u)}width=0.92\linewidth]{{{CAPTURES}{c}.jpg}}}}\\[1pt]"
                     rf"{{\scriptsize {tex(rep)} -- {tex(f)}}}\end{{minipage}}"
                     + (r"\hfill" if k % 2 == 0 else r"\\[8pt]"))
        o.append(rf"\caption{{Captures des fiches produits ({i // CAPTURES_PAR_FIGURE + 1}/{nb}), "
                 r"relevées le 02/12/2026}")
        o.append(r"\end{figure}")
    return o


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
    out += budget(lignes)
    (ICI / "nomenclature.tex").write_text("\n".join(out) + "\n", encoding="utf-8")
    (ICI / "nomenclature_sources.tex").write_text("\n".join(sources(lignes)) + "\n", encoding="utf-8")
    print(f"OK  nomenclature.tex ({len(lignes)} lignes) + nomenclature_sources.tex")


if __name__ == "__main__":
    main()
