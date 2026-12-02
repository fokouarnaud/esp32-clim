"""Construit la carte CF-DDF sur plaque pastillée (pas 2,54 mm) depuis la netlist du schéma.

Usage (Python de KiCad 9) :
  "C:\Program Files\KiCad\9.0\bin\python.exe" docs/schemas/kicad/construire_carte.py

La carte ne porte que la très basse tension (ESP32, modules, adaptations, borniers d'arrivée) :
tout le 230 V (Q1, F1, F3, RV1, HLK-10M05, KM1, module relais, module opto) reste dans le coffret
de l'armoire. Plaque standard 12 x 18 cm (70 x 47 trous), fixée par 4 entretoises M3, par exemple
sur un support de carte pour rail DIN, dans la place libre du coffret (photo 07).

1. Lit cf-ddf.net (exporté du schéma par kicad-cli) : composants, empreintes, réseaux.
2. Place l'ESP32 à la main, puis les groupes fonctionnels automatiquement sur la grille 2,54 mm
   (broche 1 sur un trou, encombrement réel vérifié sur une grille d'occupation).
3. Trace le contour, les trous de fixation et les repères de grille ; écrit cf-ddf.kicad_pcb
   (format KiCad 9), lié au schéma pour le contrôle de parité du DRC.
"""
import os
import re

import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
BIB = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
P = 2.54
OX, OY = 20.0, 20.0             # origine de la plaque sur la feuille (mm)
COLS, LIGS = 70, 47               # trous de la plaque 12 x 18 cm
LARGEUR, HAUTEUR = COLS * P, LIGS * P
TROUS_FIXATION = [(1, 1), (COLS - 2, 1), (1, LIGS - 2), (COLS - 2, LIGS - 2)]

# Placement : broche 1 sur un trou (colonne, ligne en pas de 2,54 mm), rotation en degrés.
FIXES = {"J1": (18, 3, 0), "J2": (28, 3, 0)}
# Carte ESP32 enfichée au-dessus de J1/J2 (aucun composant dessous) et coins de fixation.
RESERVES = [(17, 0, 29, 23)] + [(c - 1, l - 1, c + 1, l + 1) for c, l in TROUS_FIXATION]
ROTATIONS = {r: 90 for r in ("R26", "R27", "R28", "R29", "R30")}
# Borniers : ouverture des vis vers le bord le plus proche (fils entrant par le bord de la plaque).
ROTATIONS.update({r: 90 for r in ("J3", "J4", "J5", "J11")})
ROTATIONS.update({r: 180 for r in ("J13", "J14", "J20")})
# Groupes fonctionnels placés automatiquement, dans l'ordre, dans leur région (col0, lig0, col1, lig1).
# Arrivées (alimentation, relais, opto, sondes) à gauche ; capteurs analogiques au centre ;
# modules (OLED, RTC, microSD, GSM, DHT11) à droite ; entrées TOR et façade en bas.
GROUPES = [
    ((1, 2, 15, 45), ["J3", "C1", "C2", "J4", "R2", "J5", "R5", "J11", "R17", "C7"]),
    ((31, 1, 54, 30), ["J6", "R7", "R8", "R9", "C3", "J7", "R10", "R11", "R12", "C4",
                       "J8", "R13", "R14", "C5", "J9", "R15", "R16", "C6", "J10"]),
    ((55, 2, 68, 45), ["J15", "R26", "R27", "J16", "J17", "R28", "J18", "C10",
                       "J19", "R29", "R30", "C11", "C12", "J12", "R18"]),
    ((16, 40, 54, 46), ["J13", "J14", "J20"]),
    ((16, 25, 54, 45), ["R19", "R20", "C8", "R21", "R22", "C9", "Q4", "R23", "R24", "R25"]),
]


def mm(x, y):
    return pcbnew.VECTOR2I_MM(OX + x, OY + y)


def lire_netlist(chemin):
    t = open(chemin, encoding="utf-8").read()
    comps = re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]+)"\).*?'
                       r'\(tstamps "([^"]+)"\)\)', t, re.S)
    nets = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)\)\)\s*(?=\(net |\)\s*\)\s*$)', t, re.S):
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
            nets[(ref, pin)] = m.group(1)
    return comps, nets


def segment(carte, couche, a, b, largeur=0.15):
    s = pcbnew.PCB_SHAPE(carte)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(a)
    s.SetEnd(b)
    s.SetLayer(couche)
    s.SetWidth(pcbnew.FromMM(largeur))
    carte.Add(s)


def texte(carte, couche, chaine, pos, taille=1.2):
    t = pcbnew.PCB_TEXT(carte)
    t.SetText(chaine)
    t.SetPosition(pos)
    t.SetLayer(couche)
    t.SetTextSize(pcbnew.VECTOR2I_MM(taille, taille))
    t.SetTextThickness(pcbnew.FromMM(taille * 0.15))
    carte.Add(t)


def main():
    comps, nets = lire_netlist(os.path.join(ICI, "cf-ddf.net"))
    carte = pcbnew.NewBoard(os.path.join(ICI, "cf-ddf.kicad_pcb"))
    reseaux = {}
    for nom in sorted(set(nets.values())):
        n = pcbnew.NETINFO_ITEM(carte, nom)
        carte.Add(n)
        reseaux[nom] = n
    empreintes = {}
    for ref, valeur, fp, uuid in comps:
        lib, nom = fp.split(":")
        m = pcbnew.FootprintLoad(os.path.join(BIB, lib + ".pretty"), nom)
        m.SetReference(ref)
        m.SetValue(valeur)
        m.SetFPID(pcbnew.LIB_ID(lib, nom))
        m.SetPath(pcbnew.KIID_PATH("/" + uuid))
        carte.Add(m)
        for pad in m.Pads():
            net = nets.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(reseaux[net])
        empreintes[ref] = m
    occupe = [[False] * LIGS for _ in range(COLS)]
    for c0, l0, c1, l1 in RESERVES:
        for c in range(c0, c1 + 1):
            for l in range(l0, l1 + 1):
                occupe[c][l] = True

    def cellules(m, col, lig, rot, marge=1):
        m.SetOrientationDegrees(rot)
        m.SetPosition(mm(col * P, lig * P))
        bb = m.GetBoundingBox(False)
        x0 = (pcbnew.ToMM(bb.GetLeft()) - OX) / P
        x1 = (pcbnew.ToMM(bb.GetRight()) - OX) / P
        y0 = (pcbnew.ToMM(bb.GetTop()) - OY) / P
        y1 = (pcbnew.ToMM(bb.GetBottom()) - OY) / P
        import math
        return (math.floor(x0 + 0.05) - marge, math.floor(y0 + 0.05) - marge,
                math.ceil(x1 - 0.05) + marge, math.ceil(y1 - 0.05) + marge)

    def libre(c0, l0, c1, l1):
        """Cases libres (cadre ramené aux limites de la plaque)."""
        c0, l0, c1, l1 = max(c0, 0), max(l0, 0), min(c1, COLS - 1), min(l1, LIGS - 1)
        return not any(occupe[c][l] for c in range(c0, c1 + 1) for l in range(l0, l1 + 1))

    def dans(zone, c0, l0, c1, l1):
        return zone[0] <= c0 and zone[1] <= l0 and c1 <= zone[2] and l1 <= zone[3]

    def marquer(c0, l0, c1, l1):
        for c in range(max(c0, 0), min(c1, COLS - 1) + 1):
            for l in range(max(l0, 0), min(l1, LIGS - 1) + 1):
                occupe[c][l] = True

    for ref, (col, lig, rot) in FIXES.items():
        marquer(*cellules(empreintes[ref], col, lig, rot, marge=0))
    places = set(FIXES)
    for zone, refs in GROUPES:
        for ref in refs:
            m, rot = empreintes[ref], ROTATIONS.get(ref, 0)
            ok = False
            for lig in range(zone[1], zone[3] + 1):
                for col in range(zone[0], zone[2] + 1):
                    c = cellules(m, col, lig, rot, marge=0)
                    interieur = c
                    if dans(zone, *interieur) and libre(*c):
                        marquer(*interieur)
                        ok = True
                        break
                if ok:
                    break
            if not ok:
                for l in range(LIGS):
                    print("%2d " % l + "".join("#" if occupe[c][l] else "." for c in range(COLS)))
                raise SystemExit(f"Pas de place pour {ref} dans la zone {zone}")
            places.add(ref)
    oublies = set(empreintes) - places
    if oublies:
        raise SystemExit(f"Composants sans placement : {sorted(oublies)}")

    # Contour de la plaque, trous de fixation, frontière 230 V / TBT, repères de grille
    coins = [mm(0, 0), mm(LARGEUR, 0), mm(LARGEUR, HAUTEUR), mm(0, HAUTEUR)]
    for i in range(4):
        segment(carte, pcbnew.Edge_Cuts, coins[i], coins[(i + 1) % 4], 0.1)
    for i, (c, l) in enumerate(TROUS_FIXATION, 1):
        trou = pcbnew.FootprintLoad(os.path.join(BIB, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        carte.Add(trou)
        trou.SetPosition(mm(c * P, l * P))
        trou.SetReference(f"H{i}")
        trou.SetBoardOnly(True)
        trou.SetExcludedFromBOM(True)
    texte(carte, pcbnew.F_SilkS, "CF-DDF - carte TBT sur plaque pastillee 12x18 - rev 2 - 2026-12-02",
          mm(16 * P, HAUTEUR - 1.2), 1.2)
    for c in range(0, COLS, 5):
        texte(carte, pcbnew.F_Fab, str(c), mm(c * P, -1.5), 1.0)
    for r in range(0, LIGS, 5):
        texte(carte, pcbnew.F_Fab, str(r), mm(-2.5, r * P), 1.0)

    # Règles (TBT seule) : pistes 0,8 mm (fil étamé), isolement 0,3 mm
    ds = carte.GetDesignSettings()
    ds.m_TrackMinWidth = pcbnew.FromMM(0.4)
    ds.SetCopperLayerCount(2)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(pcbnew.FromMM(0.8))
    nc.SetClearance(pcbnew.FromMM(0.3))  # TBT uniquement ; écart mini des pastilles des jacks : 0,32 mm
    nc.SetViaDiameter(pcbnew.FromMM(1.6))
    nc.SetViaDrill(pcbnew.FromMM(0.8))
    carte.Save(os.path.join(ICI, "cf-ddf.kicad_pcb"))
    print(f"OK  cf-ddf.kicad_pcb : {len(comps)} empreintes, {len(reseaux)} réseaux")


if __name__ == "__main__":
    main()
