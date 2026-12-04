"""Plan de montage CF-DDF sur une plaque d'essai perforée en bakélite (marron) de 10 x 20 cm.

Usage (Python de KiCad 9, depuis la racine du dépôt) :
  "C:\\Program Files\\KiCad\\9.0\\bin\\python.exe" docs/schemas/plaques/construire_plaques.py

Source : la netlist du schéma KiCad (docs/schemas/kicad/cf-ddf.net). Une seule plaque pastillée
de 10 x 20 cm (39 x 78 trous, pas 2,54 mm) porte tout le montage très basse tension. Son
implantation reprend celle du banc de capteurs simulé sur velxio.dev
(simulation/velxio/cf-ddf-capteurs.zip) : ESP32 au centre, sondes DS18B20 en haut, pressions et
DHT à gauche, écran en haut à droite, porte et dégivrage à droite, relais, buzzer et voyant en bas
à droite. Les fonctions absentes de la simulation (courants, tension, horloge, microSD, GSM,
alimentation) occupent les zones restantes et sont signalées « hors simulation ».
Les empreintes KiCad donnent la position exacte des broches ; chaque composant est placé broche 1
sur un trou de sa zone, sans chevauchement (grille d'occupation).

Sorties (docs/schemas/plaques/) :
  plaque_essai.tex     dessin TikZ (vue côté composants, fils côté soudure)
  cablage_plaque.md    zones, correspondance avec velxio.dev et fils de la plaque
"""
import math
import os
import re

import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
NETLIST = os.path.join(ICI, "..", "kicad", "cf-ddf.net")
BIB = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
P = 2.54
COLS, LIGS = 78, 39  # 200 x 100 mm au pas de 2,54 mm (bakélite pastillée, format paysage)

# Zones (colonnes c0..c1, lignes l0..l1 incluses), dans l'ordre de placement.
# velxio : pièces du banc simulé que la zone remplace (None = hors simulation).
ZONES = [
    ("ds18b20", "Sondes DS18B20 (bus 1-Wire)", 18, 0, 58, 7,
     ["J11", "R17", "C7"], "5 x pro-ds18b20, r_ow 4,7 k"),
    ("pressions", "Pressions HP / BP", 0, 0, 16, 25,
     ["J6", "J7", "R7", "R10", "R8", "R11", "R9", "R12", "C3", "C4"], "pot_hp, pot_bp"),
    ("dht", "DHT11 (air du condenseur)", 18, 12, 29, 25, ["J12", "R18"], "dht_cond (DHT22)"),
    ("mesures", "Courants et tension secteur", 0, 27, 27, 38,
     ["J8", "J9", "J10", "R13", "R14", "R15", "R16", "C5", "C6"], None),
    ("esp32", "ESP32-DevKitC V4 (enfiché)", 30, 9, 46, 29, ["C11", "C12"], "esp"),
    ("alim", "Arrivée 5 V", 29, 31, 45, 38, ["J3", "C1", "C2"], None),
    ("ecran", "Écran, horloge, microSD (I2C / SPI)", 60, 0, 77, 12,
     ["J15", "R26", "R27", "J16", "J17", "R28"], "oled (horloge et microSD hors simulation)"),
    ("entrees", "Porte, dégivrage, bypass S2", 49, 13, 77, 22,
     ["J13", "R19", "R20", "C8", "J5", "R5", "J14", "R21", "R22", "C9"], "sw_porte, sw_degiv"),
    ("sorties", "Relais, buzzer, voyant", 47, 23, 66, 38,
     ["J4", "R2", "J20", "Q4", "R23", "R24", "R25"], "led_relais, led_buzzer, led_alarme"),
    ("gsm", "GSM SIM800L (4,0 V)", 67, 23, 77, 38, ["J18", "J19", "C10", "R29", "R30"], None),
]
ROTATIONS = {}  # plaque large : résistances couchées à plat (5 trous), borniers horizontaux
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
    def __init__(self):
        self.cols, self.ligs = COLS, LIGS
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


def placer(pl, ref, valeur, m, rot, nets, zone, col=None, lig=None):
    """Place le composant dans sa zone (cadre et broches entièrement dedans), premier trou libre."""
    _, _, z0, y0, z1, y1 = zone[:6]
    cadre, broches = geometrie(m, rot)
    essais = [(col, lig)] if col is not None else [(c, l) for l in range(y0, y1 + 1) for c in range(z0, z1 + 1)]
    for c, l in essais:
        cad = (c + cadre[0], l + cadre[1], c + cadre[2], l + cadre[3])
        dans_zone = (cad[0] >= z0 - 1 and cad[2] <= z1 + 1 and cad[1] >= y0 - 1 and cad[3] <= y1 + 1
                     and all(z0 <= c + x <= z1 + 0.1 and y0 <= l + y <= y1 + 0.1 for _, x, y, _ in broches))
        if dans_zone and pl.libre(*cad):
            pl.marquer(*cad)
            pl.parts.append((ref, valeur, cad, [(n, c + x, l + y, nets.get((ref, n), ""), h) for n, x, y, h in broches]))
            return
    for l in range(pl.ligs):
        print("%2d " % l + "".join("#" if pl.occupe[c][l] else "." for c in range(pl.cols)))
    raise SystemExit(f"Zone {zone[0]} : pas de place pour {ref}")


def construire():
    comps, nets = lire_netlist()
    pl = Plaque()
    zones = {z[0]: z for z in ZONES}
    # ESP32 au centre, comme sur velxio.dev : deux supports 1x19 espacés de 10 trous (25,4 mm).
    for ref, col in (("J1", 33), ("J2", 43)):
        placer(pl, ref, comps[ref][0], empreinte(comps[ref][1]), 0, nets, zones["esp32"], col, 10)
    for z in ZONES:
        for ref in sorted(z[6], key=lambda r: not r.startswith("J")):  # borniers d'abord
            placer(pl, ref, comps[ref][0], empreinte(comps[ref][1]), ROTATIONS.get(ref, 0), nets, z)
    places = {p[0] for p in pl.parts}
    oublis = sorted(set(comps) - places)
    if oublis:
        raise SystemExit(f"Composants sans zone : {oublis}")
    return pl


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


K = 0.25  # cm par pas de 2,54 mm sur le dessin


def dessin(pl):
    o = [r"% GÉNÉRÉ par docs/schemas/plaques/construire_plaques.py — ne pas éditer.",
         r"\begin{tikzpicture}[x=1cm,y=1cm]",
         r"\definecolor{bakelite}{RGB}{176,112,62}\definecolor{cuivre}{RGB}{214,160,82}",
         rf"\fill[bakelite!55, rounded corners=2pt] (-0.4,0.4) rectangle ({(COLS - 1) * K + 0.4},{-(LIGS - 1) * K - 0.4});",
         rf"\draw[bakelite!80!black, line width=0.8pt, rounded corners=2pt] (-0.4,0.4) rectangle ({(COLS - 1) * K + 0.4},{-(LIGS - 1) * K - 0.4});"]
    for c in range(COLS):
        for l in range(LIGS):
            o.append(rf"\fill[cuivre] ({c * K},{-l * K}) circle (0.055);")
    for nom, titre, c0, l0, c1, l1, _, velxio in ZONES:
        o.append(rf"\draw[black!70, dashed, line width=0.4pt, rounded corners=2pt] ({c0 * K - 0.12},{-l0 * K + 0.12}) "
                 rf"rectangle ({c1 * K + 0.12},{-l1 * K - 0.12});")
    etiquettes = []
    for nom, titre, c0, l0, c1, l1, _, velxio in ZONES:
        etiquette = tex_echappe(titre) + (r"\\\textit{velxio : " + tex_echappe(velxio) + "}" if velxio
                                          else r"\\\textit{hors simulation}")
        etiquettes.append(rf"\node[anchor=south west, font=\fontsize{{4.5}}{{5}}\selectfont, align=left, fill=white, "
                          rf"fill opacity=0.85, text opacity=1, inner sep=1pt] at ({c0 * K - 0.1},{-l1 * K - 0.1}) {{{etiquette}}};")
    for ref, val, (c0, l0, c1, l1), _ in pl.parts:
        o.append(rf"\draw[blue!50!black, fill=white, fill opacity=0.85, rounded corners=1pt] "
                 rf"({c0 * K - 0.1},{-l0 * K + 0.1}) rectangle ({c1 * K + 0.1},{-l1 * K - 0.1});")
        o.append(rf"\node[font=\fontsize{{4}}{{4}}\selectfont\bfseries, blue!50!black] at ({(c0 + c1) * K / 2},{-(l0 + l1) * K / 2}) {{{tex_echappe(ref)}}};")
    for net, pts in fils(pl).items():
        coul = COULEURS.get(net, "blue!70")
        for (_, x0, y0), (_, x1, y1) in zip(pts, pts[1:]):
            o.append(rf"\draw[{coul}, line width=0.45pt, opacity=0.6] ({x0 * K},{-y0 * K}) -- ({x1 * K},{-y0 * K}) -- ({x1 * K},{-y1 * K});")
    for ref, val, _, broches in pl.parts:
        for n, c, l, net, hors in broches:
            if n == "1":
                o.append(rf"\fill[black] ({c * K - 0.05},{-l * K - 0.05}) rectangle ({c * K + 0.05},{-l * K + 0.05});")
            else:
                o.append(rf"\fill[black] ({c * K},{-l * K}) circle (0.05);")
            if hors:
                o.append(rf"\draw[red] ({c * K},{-l * K}) circle (0.09);")
    # Module ESP32-DevKitC enfiché (vu par-dessus les supports J1 et J2), comme sur velxio.dev.
    o.append(rf"\draw[black!75, fill=black!70, fill opacity=0.35, rounded corners=2pt] ({32.4 * K},{-8.6 * K}) "
             rf"rectangle ({43.6 * K},{-30.2 * K});")
    o.append(rf"\node[rotate=90, font=\fontsize{{5}}{{6}}\selectfont\bfseries, white] at ({38 * K},{-19.4 * K}) "
             r"{ESP32-DevKitC V4 (enfiché)};")
    o += etiquettes
    o.append(rf"\node[anchor=north west, font=\scriptsize, text width={(COLS - 1) * K + 0.8:.1f}cm] at (-0.4,{-(LIGS - 1) * K - 0.55}) "
             r"{Plaque pastillée en bakélite 10 $\times$ 20\,cm, vue côté composants, 1 point = 1 trou (pas 2,54\,mm). "
             r"Carré = broche 1. Fils côté soudure : \textbf{noir} GND, \textcolor{red}{\textbf{rouge} +5\,V}, "
             r"\textcolor{orange}{\textbf{orange} +3,3\,V}, \textcolor{magenta}{\textbf{magenta} +4\,V GSM}, "
             r"\textcolor{blue!70}{\textbf{bleu} signaux}. Cercle rouge : broche hors grille (pattes à cambrer).};")
    o.append(r"\end{tikzpicture}")
    return o


def main():
    pl = construire()
    open(os.path.join(ICI, "plaque_essai.tex"), "w", encoding="utf-8").write("\n".join(dessin(pl)) + "\n")
    md = ["# Câblage CF-DDF sur la plaque d'essai en bakélite 10 x 20 cm", "",
          "GÉNÉRÉ par `construire_plaques.py` depuis la netlist KiCad — ne pas éditer.", "",
          f"Plaque pastillée {COLS} x {LIGS} trous (pas 2,54 mm). Trous comptés depuis le coin haut gauche,",
          "vue côté composants (C = colonne 0–77, L = ligne 0–38). L'ESP32-DevKitC s'enfiche dans J1 (C33)",
          "et J2 (C43), lignes 10 à 28.", "",
          "## Zones et correspondance avec le banc velxio.dev", "",
          "| Zone | Trous | Composants | Pièces velxio remplacées |", "|---|---|---|---|"]
    for nom, titre, c0, l0, c1, l1, refs, velxio in ZONES:
        md.append(f"| {titre} | C{c0}–C{c1}, L{l0}–L{l1} | {', '.join((['J1', 'J2'] if nom == 'esp32' else []) + refs)} | "
                  f"{velxio or 'hors simulation'} |")
    md += ["", "## Fils de la plaque", "", "| Réseau | Chaîne de câblage |", "|---|---|"]
    for net, pts in sorted(fils(pl).items()):
        md.append(f"| {net} | " + " → ".join(f"{p[0]} (C{p[1]:.0f}-L{p[2]:.0f})" for p in pts) + " |")
    open(os.path.join(ICI, "cablage_plaque.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"Plaque 10 x 20 cm : {len(pl.parts)} éléments, {sum(len(p) - 1 for p in fils(pl).values())} fils")


if __name__ == "__main__":
    main()
