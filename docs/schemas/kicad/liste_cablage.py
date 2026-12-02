"""Liste de câblage point à point de la carte CF-DDF sur plaque pastillée (pas 2,54 mm).

Usage (Python de KiCad 9) :
  "C:\\Program Files\\KiCad\\9.0\\bin\\python.exe" docs/schemas/kicad/liste_cablage.py

Pour chaque réseau, donne les points à relier (repère.broche) avec la position du trou
« colonne-ligne » comptée depuis le coin haut gauche de la plaque, vue CÔTÉ COMPOSANTS
(colonne 0 à gauche, ligne 0 en haut). Les points sont ordonnés de proche en proche
(chaîne la plus courte trouvée par plus proche voisin) : un fil par segment de la chaîne.
Sorties : production/liste_cablage.csv et production/liste_cablage.md.
"""
import csv
import math
import os

import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
P = 2.54
OX, OY = 20.0, 20.0


def trou(pad):
    x = (pcbnew.ToMM(pad.GetPosition().x) - OX) / P
    y = (pcbnew.ToMM(pad.GetPosition().y) - OY) / P
    hors = abs(x - round(x)) > 0.1 or abs(y - round(y)) > 0.1
    return round(x), round(y), hors


def chaine(points):
    """Ordre de proche en proche, en partant du point le plus à gauche puis le plus haut."""
    reste = sorted(points, key=lambda p: (p[1], p[2]))
    ordre = [reste.pop(0)]
    while reste:
        x, y = ordre[-1][1], ordre[-1][2]
        i = min(range(len(reste)), key=lambda k: math.hypot(reste[k][1] - x, reste[k][2] - y))
        ordre.append(reste.pop(i))
    return ordre


def main():
    carte = pcbnew.LoadBoard(os.path.join(ICI, "cf-ddf.kicad_pcb"))
    reseaux = {}
    for fp in carte.GetFootprints():
        for pad in fp.Pads():
            nom = pad.GetNetname()
            if not nom or pad.GetNumber() == "":
                continue
            c, l, hors = trou(pad)
            reseaux.setdefault(nom.lstrip("/"), []).append((f"{fp.GetReference()}.{pad.GetNumber()}", c, l, hors))
    os.makedirs(os.path.join(ICI, "production"), exist_ok=True)
    lignes, md = [], ["# Liste de câblage — carte CF-DDF sur plaque pastillée 12 x 18 cm", "",
                      "Trous comptés depuis le coin haut gauche, vue côté composants (C = colonne, L = ligne).",
                      "Un fil par flèche ; `*` = broche hors grille (pattes à cambrer ou trou à percer).",
                      "Rails +5V, +3V3 et GND : fil étamé nu côté soudure (bus) ; signaux : fil isolé.", "",
                      "| Réseau | Points | Chaîne de câblage | Longueur (trous) |", "|---|---|---|---|"]
    ordre_rails = {"GND": 0, "+5V": 1, "+3V3": 2, "+4V_GSM": 3}
    for nom in sorted(reseaux, key=lambda n: (ordre_rails.get(n, 9), n)):
        pts = chaine(reseaux[nom])
        if len(pts) < 2:
            continue
        long = sum(abs(a[1] - b[1]) + abs(a[2] - b[2]) for a, b in zip(pts, pts[1:]))
        for i, (a, b) in enumerate(zip(pts, pts[1:]), 1):
            lignes.append([nom, i, a[0], f"C{a[1]}-L{a[2]}", b[0], f"C{b[1]}-L{b[2]}",
                           abs(a[1] - b[1]) + abs(a[2] - b[2])])
        texte = " → ".join(f"{p[0]} (C{p[1]}-L{p[2]}){'*' if p[3] else ''}" for p in pts)
        md.append(f"| {nom} | {len(pts)} | {texte} | {long} |")
    with open(os.path.join(ICI, "production", "liste_cablage.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["reseau", "fil", "de", "trou_de", "vers", "trou_vers", "longueur_trous"])
        w.writerows(lignes)
    open(os.path.join(ICI, "production", "liste_cablage.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"OK  {len(lignes)} fils, {len(reseaux)} réseaux -> production/liste_cablage.csv / .md")


if __name__ == "__main__":
    main()
