"""Supprime les bouts de fil et étiquettes laissés par des composants supprimés du schéma.

Usage : python docs/schemas/kicad/nettoyer_orphelins.py cf-ddf.kicad_sch
Boucle : ERC (kicad-cli, JSON) -> pour chaque extrémité de fil non connectée, supprime le fil et
l'étiquette posée à son autre extrémité ; étiquettes isolées supprimées aussi.
"""
import json
import re
import subprocess
import sys

CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"


def blocs(s, mot):
    """(début, fin) des blocs de premier niveau « (mot ... ) »."""
    out, i = [], 0
    while True:
        i = s.find("\n\t(" + mot, i)
        if i < 0:
            return out
        if s[i + 3 + len(mot)] not in "\n \t":
            i += 1
            continue
        d, j = 0, i + 1
        while True:
            if s[j] == "(":
                d += 1
            elif s[j] == ")":
                d -= 1
                if d == 0:
                    break
            j += 1
        out.append((i, j + 1))
        i = j


def erc(chemin):
    subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", "erc.json", chemin],
                   capture_output=True)
    r = json.load(open("erc.json", encoding="utf-8"))
    pts = []
    for feuille in r["sheets"]:
        for v in feuille["violations"]:
            if v["type"] in ("unconnected_wire_endpoint", "label_dangling"):
                for it in v["items"]:
                    pts.append((v["type"], round(it["pos"]["x"] * 100, 2), round(it["pos"]["y"] * 100, 2)))
    return pts


def main(chemin):
    for _ in range(10):
        pts = erc(chemin)
        if not pts:
            print("Aucun fil ni étiquette orphelin.")
            return
        s = open(chemin, encoding="utf-8").read()
        retirer = set()
        cibles = {(x, y) for _, x, y in pts}
        autres = set()
        for a, b in blocs(s, "wire"):
            xy = [(round(float(x), 2), round(float(y), 2)) for x, y in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", s[a:b])]
            if any(p in cibles for p in xy):
                retirer.add((a, b))
                autres.update(xy)
        for a, b in blocs(s, "label"):
            m = re.search(r"\(at ([-\d.]+) ([-\d.]+)", s[a:b])
            p = (round(float(m.group(1)), 2), round(float(m.group(2)), 2))
            if p in cibles or p in autres:
                retirer.add((a, b))
        for a, b in sorted(retirer, reverse=True):
            s = s[:a] + s[b:]
        open(chemin, "w", encoding="utf-8", newline="\n").write(s)
        print(f"{len(retirer)} éléments retirés")


if __name__ == "__main__":
    main(sys.argv[1])
