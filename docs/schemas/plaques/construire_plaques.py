"""Plan de montage CF-DDF sur plaques perforées 4 x 6 cm (KAMEU SHOPs, Yaoundé).

Usage (Python de KiCad 9, depuis la racine du dépôt) :
  "C:\\Program Files\\KiCad\\9.0\\bin\\python.exe" docs/schemas/plaques/construire_plaques.py

Source : la netlist du schéma KiCad (docs/schemas/kicad/cf-ddf.net). Le montage est réparti sur
8 plaques pastillées 4 x 6 cm (14 x 20 trous, pas 2,54 mm), reliées par des câbles Dupont :
  A  ESP32 enfiché + barrettes mâles de sortie      B  pressions HP/BP (ponts, filtres RC)
  C  courants SCT-013 et tension ZMPT101B           D  arrivée 5 V, relais, opto dégivrage
  E  bus I2C/SPI (écran, horloge, microSD)          F  contact de porte, bypass S2
  G  sondes DS18B20, DHT11, façade (buzzer, voyant) H  GSM SIM800L
Chaque plaque reçoit une barrette mâle « H » (signaux venant de l'ESP32 et rails d'alimentation).
Les empreintes KiCad donnent la position exacte des broches ; chaque composant est placé broche 1
sur un trou, sans chevauchement (grille d'occupation).

Sorties (docs/schemas/plaques/) :
  plaques_abcd.tex, plaques_efgh.tex dessins TikZ (vue côté composants, fils côté soudure)
  cablage_plaques.md               fils de chaque plaque et câbles Dupont entre plaques
"""
import math
import os
import re

import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
NETLIST = os.path.join(ICI, "..", "kicad", "cf-ddf.net")
BIB = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
P = 2.54
COLS, LIGS = 14, 20  # plaque 4 x 6 cm (KAMEU « Plaque perforée 4*6 »), pour toutes les plaques
FORMATS = {}

PLAQUES = {
    "A": "ESP32",
    "B": "Pressions HP / BP",
    "C": "Courants et tension secteur",
    "D": "Arrivée 5 V, relais, opto dégivrage",
    "E": "Bus I2C / SPI : écran, horloge, microSD",
    "F": "Porte, bypass S2",
    "G": "Sondes DS18B20, DHT11, façade (buzzer, voyant)",
    "H": "GSM SIM800L (alimentation 4,0 V, pont RXD)",
}
# Composants de chaque plaque, dans l'ordre de placement (borniers d'abord, vers les bords).
GROUPES = {
    # Plaque A : découplages bas, entre les supports, sous la carte ESP32 enfichée.
    "A": ["C11", "C12"],
    "B": ["J6", "J7", "R7", "R10", "R8", "R11", "R9", "R12", "C3", "C4"],
    "C": ["J8", "J9", "J10", "R13", "R14", "R15", "R16", "C5", "C6"],
    "D": ["J3", "J4", "J5", "C1", "C2", "R2", "R5"],
    "E": ["J15", "J16", "J17", "R26", "R27", "R28"],
    "F": ["J13", "J14", "R19", "R20", "C8", "R21", "R22", "C9"],
    "G": ["J20", "J11", "J12", "Q4", "R17", "C7", "R18", "R23", "R24", "R25"],
    "H": ["J18", "J19", "C10", "R29", "R30"],
}
# Barrette « H » de chaque plaque : signaux reçus par câble Dupont (ordre des broches).
HARNAIS = {
    "B": ["+5V", "GND", "P_HP", "P_BP"],
    "C": ["+3V3", "GND", "I_CMP", "I_VEV", "U_SEC"],
    "D": ["+5V", "+3V3", "GND", "RELAIS", "DEGIV"],
    "E": ["+5V", "+3V3", "GND", "SDA", "SCL", "MOSI", "MISO", "SCK", "SD_CS"],
    "F": ["+3V3", "GND", "PORTE", "BYPASS"],
    "G": ["+5V", "+3V3", "GND", "ONEWIRE", "DHT", "BUZ", "VOY"],
    "H": ["+5V", "GND", "TX2", "RX2"],
}
# Rotations (degrés) : résistances verticales pour gagner de la place.
ROTATIONS = {r: 90 for r in ["R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16",
                             "R2", "R5", "R17", "R18", "R19", "R20", "R21", "R22",
                             "R23", "R26", "R27", "R28", "R30"]}
# Borniers à vis verticaux : deux par rangée sur une plaque de 14 trous de large.
ROTATIONS.update({r: 90 for r in ["J3", "J4", "J5", "J11", "J13", "J14"]})
COULEURS = {"GND": "black", "+5V": "red", "+3V3": "orange", "+4V_GSM": "magenta"}


def lire_netlist():
    t = open(NETLIST, encoding="utf-8").read()
    comps = {r: (v, f) for r, v, f in re.findall(
        r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]+)"\)', t)}
    nets = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)\)\)\s*(?=\(net |\)\s*\)\s*$)', t, re.S):
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
            nets[(ref, pin)] = m.group(1).lstrip("/")
    return comps, nets


class Plaque:
    def __init__(self, nom):
        self.nom = nom
        self.cols, self.ligs = FORMATS.get(nom, (COLS, LIGS))
        self.occupe = [[False] * self.ligs for _ in range(self.cols)]
        self.parts = []  # (ref, valeur, cadre (c0,l0,c1,l1), [(broche, col, lig, net, hors_grille)])

    def libre(self, c0, l0, c1, l1):
        """Le corps peut déborder d'un trou au-delà du bord ; les cases dans la plaque doivent être libres."""
        if c0 < -1 or l0 < -1 or c1 > self.cols or l1 > self.ligs:
            return False
        return not any(self.occupe[c][l] for c in range(max(c0, 0), min(c1, self.cols - 1) + 1)
                       for l in range(max(l0, 0), min(l1, self.ligs - 1) + 1))

    def marquer(self, c0, l0, c1, l1):
        for c in range(max(c0, 0), min(c1, self.cols - 1) + 1):
            for l in range(max(l0, 0), min(l1, self.ligs - 1) + 1):
                self.occupe[c][l] = True


def empreinte(nom_complet):
    lib, nom = nom_complet.split(":")
    return pcbnew.FootprintLoad(os.path.join(BIB, lib + ".pretty"), nom)


def geometrie(m, rot):
    """Cadre (en trous, relatif à la broche 1) et broches (col, lig relatives)."""
    m.SetOrientationDegrees(rot)
    m.SetPosition(pcbnew.VECTOR2I_MM(0, 0))
    bb = m.GetBoundingBox(False)
    cadre = (math.floor(pcbnew.ToMM(bb.GetLeft()) / P + 0.05), math.floor(pcbnew.ToMM(bb.GetTop()) / P + 0.05),
             math.ceil(pcbnew.ToMM(bb.GetRight()) / P - 0.05), math.ceil(pcbnew.ToMM(bb.GetBottom()) / P - 0.05))
    broches = []
    for pad in m.Pads():
        if pad.GetNumber() == "":
            continue
        x, y = pcbnew.ToMM(pad.GetPosition().x) / P, pcbnew.ToMM(pad.GetPosition().y) / P
        broches.append((pad.GetNumber(), x, y, abs(x - round(x)) > 0.1 or abs(y - round(y)) > 0.1))
    return cadre, broches


def placer(pl, ref, valeur, m, rot, nets, col=None, lig=None, force=False):
    cadre, broches = geometrie(m, rot)
    essais = [(col, lig)] if col is not None else [(c, l) for l in range(pl.ligs) for c in range(pl.cols)]
    for c, l in essais:
        cad = (c + cadre[0], l + cadre[1], c + cadre[2], l + cadre[3])
        dedans = all(0 <= c + x < pl.cols + 0.1 and 0 <= l + y < pl.ligs + 0.1 for _, x, y, _ in broches)
        if dedans and (force or pl.libre(*cad)):
            pl.marquer(*cad)
            pl.parts.append((ref, valeur, cad, [(n, c + x, l + y, nets.get((ref, n), ""), h) for n, x, y, h in broches]))
            return
    for l in range(pl.ligs):
        print("%2d " % l + "".join("#" if pl.occupe[c][l] else "." for c in range(pl.cols)))
    raise SystemExit(f"Plaque {pl.nom} : pas de place pour {ref}")


def construire():
    comps, nets = lire_netlist()
    plaques = {k: Plaque(k) for k in PLAQUES}
    # --- Plaque A : supports de l'ESP32 et barrettes mâles juste à côté (pont de soudure) ---
    a = plaques["A"]
    for ref, col in (("J1", 2), ("J2", 12)):
        placer(a, ref, comps[ref][0], empreinte(comps[ref][1]), 0, nets, col, 0, force=True)
    sortie = {}
    for ref, src, col in (("HA1", "J1", 0), ("HA2", "J2", 13)):
        m = empreinte("Connector_PinHeader_2.54mm:PinHeader_1x19_P2.54mm_Vertical")
        ann = {(ref, str(i)): nets.get((src, str(i)), "") for i in range(1, 20)}
        placer(a, ref, f"barrette mâle 1x19 (pont vers {src})", m, 0, ann, col, 0, force=True)
        sortie.update({(ref, i): net for (r, i), net in ann.items()})
    # --- Plaques B à E : barrette H puis groupe fonctionnel ---
    for k, refs in GROUPES.items():
        pl = plaques[k]
        if k == "A":
            for ref in refs:
                placer(pl, ref, comps[ref][0], empreinte(comps[ref][1]), 0, nets)
            continue
        h = f"H{k}"
        n = len(HARNAIS[k])
        m = empreinte(f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical")
        ann = {(h, str(i + 1)): net for i, net in enumerate(HARNAIS[k])}
        placer(pl, h, f"barrette mâle 1x{n} (câbles Dupont)", m, 90, ann, 0, pl.ligs - 1)
        for ref in refs:
            placer(pl, ref, comps[ref][0], empreinte(comps[ref][1]), ROTATIONS.get(ref, 0), nets)
    return plaques, sortie


def chaine(pts):
    reste = sorted(pts, key=lambda p: (p[1], p[2]))
    ordre = [reste.pop(0)]
    while reste:
        x, y = ordre[-1][1], ordre[-1][2]
        i = min(range(len(reste)), key=lambda j: abs(reste[j][1] - x) + abs(reste[j][2] - y))
        ordre.append(reste.pop(i))
    return ordre


def fils(pl):
    par_net = {}
    for ref, _, _, broches in pl.parts:
        for n, c, l, net, _ in broches:
            if net:
                par_net.setdefault(net, []).append((f"{ref}.{n}", c, l))
    return {net: chaine(p) for net, p in par_net.items() if len(p) > 1}


def tex_echappe(s):
    return s.replace("_", r"\_").replace("#", r"\#").replace("%", r"\%").replace("&", r"\&")


ECHELLE = 0.4  # cm par pas de 2,54 mm sur le dessin


def dessin(pl, ox):
    """TikZ d'une plaque ; 1 trou = ECHELLE cm ; origine (ox, 0), lignes vers le bas."""
    k = ECHELLE
    o = [rf"\begin{{scope}}[shift={{({ox},0)}}]",
         rf"\fill[green!12] (-0.35,0.35) rectangle ({(pl.cols - 1) * k + 0.35},{-(pl.ligs - 1) * k - 0.35});",
         rf"\draw[green!45!black, line width=0.6pt] (-0.35,0.35) rectangle ({(pl.cols - 1) * k + 0.35},{-(pl.ligs - 1) * k - 0.35});",
         rf"\node[anchor=south, font=\footnotesize\bfseries] at ({(pl.cols - 1) * k / 2},0.4) {{Plaque {pl.nom}}};",
         rf"\node[anchor=south, font=\scriptsize, text width=4.6cm, align=center] at ({(pl.cols - 1) * k / 2},0.75) "
         rf"{{{tex_echappe(PLAQUES[pl.nom])}}};"]
    for c in range(pl.cols):
        for l in range(pl.ligs):
            o.append(rf"\fill[gray!55] ({c * k},{-l * k}) circle (0.035);")
    for ref, val, (c0, l0, c1, l1), broches in pl.parts:
        o.append(rf"\draw[blue!50!black, fill=white, fill opacity=0.85, rounded corners=1pt] "
                 rf"({c0 * k - 0.12},{-l0 * k + 0.12}) rectangle ({c1 * k + 0.12},{-l1 * k - 0.12});")
        o.append(rf"\node[font=\tiny\bfseries, blue!50!black] at ({(c0 + c1) * k / 2},{-(l0 + l1) * k / 2}) {{{tex_echappe(ref)}}};")
    for net, pts in fils(pl).items():
        coul = COULEURS.get(net, "blue!70")
        for (_, x0, y0), (_, x1, y1) in zip(pts, pts[1:]):
            o.append(rf"\draw[{coul}, line width=0.7pt, opacity=0.75] ({x0 * k},{-y0 * k}) -- ({x1 * k},{-y0 * k}) -- ({x1 * k},{-y1 * k});")
    for ref, val, _, broches in pl.parts:
        for n, c, l, net, hors in broches:
            forme = "rectangle" if n == "1" else "circle"
            if forme == "circle":
                o.append(rf"\fill[black] ({c * k},{-l * k}) circle (0.06);")
            else:
                o.append(rf"\fill[black] ({c * k - 0.06},{-l * k - 0.06}) rectangle ({c * k + 0.06},{-l * k + 0.06});")
            if hors:
                o.append(rf"\draw[red] ({c * k},{-l * k}) circle (0.1);")
    o.append(r"\end{scope}")
    return o


def main():
    plaques, sortie = construire()
    entete = [r"% GÉNÉRÉ par docs/schemas/plaques/construire_plaques.py — ne pas éditer.",
              r"\begin{tikzpicture}[x=1cm,y=1cm]"]
    legende = (r"\node[anchor=north west, font=\scriptsize, text width=16cm] at (0,-6.5) {Vue côté composants, "
               r"1 point = 1 trou (pas 2,54\,mm). Carré = broche 1. Fils côté soudure : "
               r"\textcolor{black}{\textbf{noir} GND}, \textcolor{red}{\textbf{rouge} +5\,V}, "
               r"\textcolor{orange}{\textbf{orange} +3,3\,V}, \textcolor{magenta}{\textbf{magenta} +4\,V GSM}, "
               r"\textcolor{blue!70}{\textbf{bleu} signaux}. Cercle rouge : broche hors grille (pattes à cambrer).};")
    for nom, lot in (("plaques_abcd.tex", "ABCD"), ("plaques_efgh.tex", "EFGH")):
        corps, ox = [], 0.0
        for k in lot:
            corps += dessin(plaques[k], ox)
            ox += (plaques[k].cols - 1) * ECHELLE + 1.6
        bas = -(max(plaques[k].ligs for k in lot) - 1) * ECHELLE - 0.7
        texte = legende.replace("at (0,-6.5)", f"at (-0.35,{bas:.2f})").replace("text width=16cm", f"text width={ox - 1.2:.1f}cm")
        open(os.path.join(ICI, nom), "w", encoding="utf-8").write("\n".join(entete + corps + [texte, r"\end{tikzpicture}"]) + "\n")
    # Liste de câblage
    md = ["# Câblage CF-DDF sur 8 plaques perforées 4 x 6 cm (KAMEU SHOPs)", "",
          "Trous comptés depuis le coin haut gauche, vue côté composants (C = colonne 0–13, L = ligne 0–19).",
          "Plaque A : chaque broche du support J1 (col. 2) / J2 (col. 12) est reliée par un pont de soudure",
          "à la broche de même numéro de la barrette mâle HA1 (col. 0) / HA2 (col. 13).", ""]
    for k, pl in plaques.items():
        md += [f"## Plaque {k} — {PLAQUES[k]}", "", "| Réseau | Chaîne de câblage |", "|---|---|"]
        for net, pts in sorted(fils(pl).items()):
            md.append(f"| {net} | " + " → ".join(f"{p[0]} (C{p[1]:.0f}-L{p[2]:.0f})" for p in pts) + " |")
        md.append("")
    md += ["## Câbles Dupont entre plaques", "", "| Plaque | Broche H | Signal | Depuis la plaque A |", "|---|---|---|---|"]
    for k, sig in HARNAIS.items():
        for i, s in enumerate(sig, 1):
            src = [f"{r}.{n}" for (r, n), net in sortie.items() if net == s]
            md.append(f"| {k} | H{k}.{i} | {s} | {', '.join(src[:2]) if src else ('bornier J3 (plaque D)' if s in ('+5V', 'GND') else '—')} |")
    open(os.path.join(ICI, "cablage_plaques.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    for k, pl in plaques.items():
        print(f"Plaque {k} : {len(pl.parts)} éléments, {sum(len(p) - 1 for p in fils(pl).values())} fils")


if __name__ == "__main__":
    main()
