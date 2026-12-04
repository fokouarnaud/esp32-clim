"""Prépare le projet velxio.dev du banc CF-DDF (US-G1/G2/G3), au format natif .vlx.

  python simulation/preparer_velxio.py capteurs   banc en direct : les capteurs câblés pilotent le DDF
  python simulation/preparer_velxio.py <n>        même banc, scénario n rejoué (0 = NORMAL, 1..10 = F1..F10)
  python simulation/preparer_velxio.py tout       les 12 projets

Un seul banc, un seul firmware : src/main_real.cpp (celui de l'armoire) compilé avec CF_DDF_VELXIO.
L'arborescence du projet velxio.dev est celle de firmware/ :
  sketch.ino (point d'entrée Arduino vide + légende du banc) · src/main_real.cpp ·
  src/hal_real/ · include/ (secrets.example.h, config_velxio.h généré) · lib/ddf_core/src/ddf/<couche>/
Le serveur de compilation de velxio.dev met tous les fichiers dans un même dossier : seule la forme
des #include change ("ddf/couche/x.h" -> "x.h"), le reste des sources est identique au dépôt.

Composants : uniquement des pièces réelles du catalogue velxio.dev, seulement celles qu'utilise le
firmware (AGENTS.md). Sans équivalent exact dans velxio.dev :
  - pinces SCT-013 -> DFRobot Gravity Analog Current Sensor 50 A (SEN0098) ;
  - ZMPT101B -> Seeed Grove AC Voltage Sensor ;  (adaptation : ddf/hal/adc_banc_velxio.h)
  - transmetteur BP 0-10 bar -> DFRobot SEN0257 (0,5-4,5 V), derrière le pont 10 k / 12 k de la plaque ;
  - transmetteur HP 0-34,5 bar -> potentiomètre (aucun capteur de pression > 10 bar dans velxio.dev).
Placement et câblage : composants rangés de chaque côté de la carte selon leurs broches ESP32 ; fils
orthogonaux par couloirs (entre les rangées) puis une voie verticale par signal ; ni composant ni
étiquette ne se recouvrent, aucun fil ne traverse un autre composant (vérifié à la génération).
Sortie : simulation/velxio/cf-ddf-<mode>.vlx
"""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FW = RACINE / "firmware"
SORTIE = RACINE / "simulation/velxio"
INCLUDE_LOCAL = re.compile(r'#include\s+"(?:ddf|hal_real)/(?:[a-z_]+/)?([a-z0-9_]+\.h)"')

CARTE = "esp32-devkit-c-v4"  # ESP32-DevKitC V4 (clone 38 broches) : la carte du projet
GROUPE = f"group-{CARTE}"
# Bibliothèques déclarées sur la carte (boards[].libraries : c'est ce champ que lit velxio.dev).
# ESP Async WebServer et AsyncTCP n'y sont pas : elles sont copiées dans le projet (voir EMBARQUEES).
BIBLIOTHEQUES = ["RTClib", "DHT sensor library", "Adafruit Unified Sensor",
                 "Adafruit SSD1306", "Adafruit GFX Library", "Adafruit BusIO", "OneWire"]

# Fichiers du dépôt copiés dans le projet (chemins relatifs à firmware/). Les autres points d'entrée
# (main_sim*.cpp) n'y sont pas : ils définiraient un second setup()/loop().
SOURCES = (["src/main_real.cpp", "src/hal_real/adaptateurs.h", "include/secrets.example.h", "include/sondes.example.h"]
           + sorted(p.relative_to(FW).as_posix() for p in (FW / "lib/ddf_core/src").rglob("*") if p.suffix in (".h", ".cpp")))

# Point sain du modèle R404A (scenario.cpp, SAIN) : réglages initiaux des composants.
SONDES = [("t_ref", "refoulement", 87.1), ("t_liq", "entrée capillaire", 37.7),
          ("t_evi", "entrée évaporateur", -28.8), ("t_asp", "aspiration", -22.1), ("t_amb", "enceinte", -18.2)]

# ---------------------------------------------------------------- géométrie relevée sur velxio.dev
# Pour chaque type : encombrement TOTAL (conteneur + étiquette dessinée dessous, unités du plan au
# zoom 100 %), broches (décalage dans le conteneur, lui-même décalé de (6, 6) sur (x, y)) et côté
# par lequel un fil quitte la broche (u haut, d bas, l gauche, r droite).
DECALAGE = 6
TYPES = {
    "pro-ds18b20": ((184, 133), {"GND": (10, 13.6), "DQ": (28, 13.6), "VDD": (46, 13.6)}, "u"),
    "resistor": ((119, 50), {"1": (0, 5.65), "2": (58.8, 5.65)}, "d"),
    "potentiometer": ((101, 120), {"GND": (29, 68.5), "SIG": (39, 68.5), "VCC": (49, 68.5)}, "d"),
    "dfr-dht11": ((272, 129), {"DATA": (105.4, 13.4), "VCC": (105.4, 21), "GND": (105.4, 28.6)}, "r"),
    "slide-switch": ((92, 79), {"1": (6.5, 34), "2": (16, 34), "3": (25.5, 34)}, "d"),
    "opto-pc817": ((136, 109), {"AN": (0, 16), "CAT": (0, 48), "COL": (80, 16), "EMIT": (80, 48)},
                   {"AN": "l", "CAT": "l", "COL": "r", "EMIT": "r"}),
    "ssd1306": ((162, 161), {"DATA": (36.5, 12.5), "CLK": (45.5, 12.5), "VIN": (93.5, 12.5), "GND": (103.5, 12)}, "u"),
    "ds3231": ((152, 129), {"GND": (9, 15), "VCC": (9, 33), "SDA": (9, 51), "SCL": (9, 69)}, "l"),
    "microsd-card": ((170, 123), {"DO": (76.73, 18.86), "GND": (76.73, 28.46), "SCK": (76.73, 38.18),
                                  "VCC": (76.73, 47.63), "DI": (76.73, 57.46), "CS": (76.73, 66.91)}, "r"),
    "pro-sim800l": ((212, 139), {"VCC": (14, 80), "RXD": (33.2, 80), "TXD": (42.8, 80), "GND": (52.4, 80)}, "d"),
    "grove-relay": ((441, 121), {"GND": (13.5, 24), "VCC": (13.5, 35), "SIG": (13.5, 57)}, "l"),
    "buzzer": ((87, 132), {"1": (27, 84), "2": (37, 84)}, "d"),
    "led": ((52, 99), {"A": (25, 42), "C": (15, 42)}, "d"),
    "dfr-water-pressure": ((216, 107), {"AOUT": (211.4, 27.4), "VCC": (211.4, 35), "GND": (211.4, 42.6)}, "r"),
    "dfr-current-50a": ((259, 155), {"AOUT": (8.6, 67.4), "VCC": (8.6, 75), "GND": (8.6, 82.6)}, "l"),
    "grove-ac-voltage-sensor": ((215, 112), {"GND": (13.5, 24), "VCC": (13.5, 35), "SIG": (13.5, 46)}, "l"),
}
# Carte ESP32-DevKitC V4 : rangée gauche x = 6, rangée droite x = 133 (pas de 12,7).
_G = ["3V3", "EN", "VP", "VN", "34", "35", "32", "33", "25", "26", "27", "14", "12", "GND.1", "13", "D2", "D3", "CMD", "5V"]
_D = ["GND.2", "23", "22", "TX", "RX", "21", "GND.3", "19", "18", "5", "17", "16", "4", "0", "2", "15", "D1", "D0", "CLK"]
BROCHES_CARTE = {**{n: (6, 38 + 12.7 * i) for i, n in enumerate(_G)}, **{n: (133, 38 + 12.7 * i) for i, n in enumerate(_D)}}
CARTE_TAILLE = (140, 283)
# Éléments d'interface dessinés par velxio.dev autour de la carte (à laisser dégagés).
OBSTACLES = [("bandeau SPICE", 0, -30, 260, 30), ("barre carte", 0, 283, 170, 50)]

# ---------------------------------------------------------------- réseaux, voies et couleurs
VOIES = {"G": ["GND", "3V3", "5V", "13", "32", "33", "34", "35", "VP", "VN", "14", "25", "26", "27"],
         "D": ["GND", "3V3", "5V", "21", "22", "23", "19", "18", "27", "17", "16", "4", "2"]}
X_VOIE = {"G": lambda i: -20 - 10 * i, "D": lambda i: 275 + 10 * i}
X_PROCHE = {"G": -175, "D": 420}   # bord des composants les plus proches de la carte
ECART = 40                          # entre deux composants d'une même rangée (passage des fils)
Y_TRAVERSEE = {"3V3": -60, "5V": 360, "27": 372}  # passage d'un côté de la carte à l'autre
COULEURS = {"GND": "#000000", "3V3": "#e00000", "5V": "#b05000", "13": "#00a000",
            "32": "#d4a000", "33": "#d4a000", "34": "#8000c0", "35": "#8000c0", "VP": "#8000c0",
            "VN": "#0090a0", "14": "#0090a0", "25": "#ff6000", "26": "#ff6000", "2": "#ff6000",
            "21": "#0050ff", "22": "#00a0ff", "23": "#008080", "19": "#008080", "18": "#008080", "27": "#008080",
            "17": "#806000", "16": "#806000", "4": "#00a000"}


def cote_broche(nom):
    return "G" if BROCHES_CARTE[nom][0] < 70 else "D"


class Banc:
    def __init__(self):
        self.composants, self.fils = [], []
        self.lignes = {}      # id -> (côté, rangée, proche)
        self._fils_carte = []  # (a, réseau) à router une fois les rangées placées
        self._fils_locaux = []
        self.rangees = {"G": [], "D": []}
        self.haut = []        # rangée des sondes, au-dessus de la carte

    # -- description du banc
    def rangee(self, cote, elements):
        """elements : du plus proche au plus éloigné de la carte ; (id, type, dy, props) ou groupe."""
        self.rangees[cote].append(elements)

    def carte(self, ref, reseau):
        self._fils_carte.append((ref, reseau))

    def local(self, a, b, chemin=None):
        self._fils_locaux.append((a, b, chemin))

    # -- géométrie
    def comp(self, cid):
        return next(c for c in self.composants if c["id"] == cid)

    def broche(self, ref):
        cid, nom = ref.split(":", 1)
        if cid == "esp":
            return BROCHES_CARTE[nom]
        c = self.comp(cid)
        dx, dy = TYPES[c["metadataId"]][1][nom]
        return c["x"] + DECALAGE + dx, c["y"] + DECALAGE + dy

    def boite(self, c):
        (l, h), _, _ = TYPES[c["metadataId"]]
        return c["x"], c["y"], l, h

    def sortie(self, ref):
        cid, nom = ref.split(":", 1)
        s = TYPES[self.comp(cid)["metadataId"]][2]
        return s[nom] if isinstance(s, dict) else s

    # -- placement : rangées empilées, couloirs dimensionnés par le nombre de réseaux qui y passent
    def placer(self):
        for cote in ("G", "D"):
            rangs = self.rangees[cote]
            # 1) placement horizontal (indépendant des hauteurs)
            for k, elements in enumerate(rangs):
                bord = X_PROCHE[cote]
                for j, (cid, type_, dy, props, *opt) in enumerate(elements):
                    l = TYPES[type_][0][0]
                    lien = opt[0] if opt else {}
                    if "x" in lien:          # placé relativement à un autre élément du groupe
                        x = self.comp(lien["x"][0])["x"] + lien["x"][1]
                    elif cote == "G":
                        x = bord - l
                    else:
                        x = bord
                    self.composants.append({"id": cid, "metadataId": type_, "x": round(x, 2), "y": dy,
                                            "properties": props})
                    self.lignes[cid] = (cote, k, j == 0)
                    if "x" not in lien or lien.get("bord"):
                        bord = (x - ECART) if cote == "G" else (x + l + ECART)
            # 2) réseaux par couloir (couloir k = au-dessus de la rangée k)
            couloirs = [dict() for _ in range(len(rangs) + 1)]
            for ref, reseau in self._fils_carte:
                cid = ref.split(":")[0]
                if cid not in self.lignes or self.lignes[cid][0] != cote:
                    continue
                k_c = self._couloir(ref)
                if k_c is not None:
                    couloirs[k_c].setdefault(reseau, len(couloirs[k_c]))
            self.couloirs = getattr(self, "couloirs", {})
            # 3) placement vertical
            y = 0
            hauteurs = []
            for k, elements in enumerate(rangs):
                y += 16 + 8 * len(couloirs[k]) if k else 0
                bas = 0
                for cid, type_, dy, *_ in elements:
                    c = self.comp(cid)
                    c["y"] = round(y + dy, 2)
                    bas = max(bas, dy + TYPES[type_][0][1])
                hauteurs.append((y, y + bas))
                y += bas
            for k in range(len(rangs) + 1):
                haut = hauteurs[k - 1][1] if k else hauteurs[0][0] - 16 - 8 * len(couloirs[0])
                self.couloirs[(cote, k)] = {r: haut + 10 + 8 * i for r, i in couloirs[k].items()}

    def _couloir(self, ref):
        cid = ref.split(":")[0]
        cote, k, proche = self.lignes[cid]
        s = self.sortie(ref)
        vers_carte = (cote == "G" and s == "r") or (cote == "D" and s == "l")
        if vers_carte and proche:
            return None
        return k if s == "u" else k + 1

    # -- routage
    def router(self):
        for ref, reseau in self._fils_carte:
            cid = ref.split(":")[0]
            px, py = self.broche(ref)
            if cid in self.lignes:
                cote = self.lignes[cid][0]
                k_c = self._couloir(ref)
            else:  # rangée haute (sondes) : couloir au-dessus d'elle
                cote, k_c = "G", "haut"
            s = self.sortie(ref)
            pts = []
            if k_c == "haut":
                cy = self.y_rails[reseau]
                pts.append((px, cy))
                y_courant = cy
            elif k_c is None:
                y_courant = py
            else:
                cy = self.couloirs[(cote, k_c)][reseau]
                if s in "lr":
                    voisins = sorted((r for r, _ in self._fils_carte if r.split(":")[0] == cid and self.sortie(r) == s),
                                     key=lambda r: -self.broche(r)[1])
                    n = voisins.index(ref)
                    sx = px + (1 if s == "r" else -1) * (10 + 6 * n)
                    pts.append((sx, py))
                    pts.append((sx, cy))
                else:
                    pts.append((px, cy))
                y_courant = cy
            cible = {"GND": "GND.1" if cote == "G" else "GND.2"}.get(reseau, reseau)  # GND.1 à gauche, GND.2 à droite
            cote_c = cote_broche(cible)
            xv = X_VOIE[cote](VOIES[cote].index(reseau))
            pts.append((xv, y_courant))
            if cote_c == cote:
                pts.append((xv, BROCHES_CARTE[cible][1]))
            else:
                yt = Y_TRAVERSEE[reseau]
                xv2 = X_VOIE[cote_c](VOIES[cote_c].index(reseau))
                pts += [(xv, yt), (xv2, yt), (xv2, BROCHES_CARTE[cible][1])]
            self._ajouter_fil(ref, f"esp:{cible}", pts, COULEURS.get(reseau, "#00a000"))
        for a, b, chemin in self._fils_locaux:
            pts = chemin(self) if chemin else []
            self._ajouter_fil(a, b, pts, "#606060")

    def _ajouter_fil(self, a, b, pts, couleur):
        (xa, ya), (xb, yb) = self.broche(a), self.broche(b)
        ca, cb = a.split(":")[0], b.split(":")[0]
        self.fils.append({"waypoints": [{"x": round(x, 2), "y": round(y, 2)} for x, y in pts], "id": f"fil-{len(self.fils)}",
                          "start": {"componentId": CARTE if ca == "esp" else ca, "pinName": a.split(":", 1)[1],
                                    "x": round(xa, 2), "y": round(ya, 2)},
                          "end": {"componentId": CARTE if cb == "esp" else cb, "pinName": b.split(":", 1)[1],
                                  "x": round(xb, 2), "y": round(yb, 2)}, "color": couleur})

    # -- vérifications
    def boites(self):
        b = [("esp", 0, 0, *CARTE_TAILLE)] + list(OBSTACLES)
        return b + [(c["id"], *self.boite(c)) for c in self.composants]

    def chevauchements(self):
        bx = self.boites()
        attaches = {("esp", "bandeau SPICE"), ("esp", "barre carte")}
        m = 4
        return [(a[0], b[0]) for i, a in enumerate(bx) for b in bx[i + 1:] if (a[0], b[0]) not in attaches
                if a[1] < b[1] + b[3] + m and b[1] < a[1] + a[3] + m and a[2] < b[2] + b[4] + m and b[2] < a[2] + a[4] + m]

    def fils_sur_composants(self):
        """Segments de fil qui traversent un composant autre que ceux qu'ils relient."""
        defauts = []
        for f in self.fils:
            pts = [(f["start"]["x"], f["start"]["y"])] + [(w["x"], w["y"]) for w in f["waypoints"]] + [(f["end"]["x"], f["end"]["y"])]
            propres = {f["start"]["componentId"], f["end"]["componentId"]}
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                for nom, bx, by, bl, bh in self.boites():
                    if nom in propres or (nom == "esp" and CARTE in propres):
                        continue
                    if max(x1, x2) > bx + 1 and min(x1, x2) < bx + bl - 1 and max(y1, y2) > by + 1 and min(y1, y2) < by + bh - 1:
                        defauts.append((f["start"]["componentId"], f["start"]["pinName"], nom))
        return sorted(set(defauts))

    def superpositions(self):
        """Segments colinéaires de réseaux différents qui se recouvrent (fils confondus)."""
        segs = []
        for f in self.fils:
            pts = [(f["start"]["x"], f["start"]["y"])] + [(w["x"], w["y"]) for w in f["waypoints"]] + [(f["end"]["x"], f["end"]["y"])]
            for a, b in zip(pts, pts[1:]):
                segs.append((f["color"], f["end"]["pinName"] if f["end"]["componentId"] == CARTE else f["id"], a, b))
        defauts = []
        for i, (c1, r1, a1, b1) in enumerate(segs):
            for c2, r2, a2, b2 in segs[i + 1:]:
                if r1 == r2:
                    continue
                if a1[1] == b1[1] == a2[1] == b2[1] and min(max(a1[0], b1[0]), max(a2[0], b2[0])) - max(min(a1[0], b1[0]), min(a2[0], b2[0])) > 1:
                    defauts.append((r1, r2, "horizontal", a1[1]))
                if a1[0] == b1[0] == a2[0] == b2[0] and min(max(a1[1], b1[1]), max(a2[1], b2[1])) - max(min(a1[1], b1[1]), min(a2[1], b2[1])) > 1:
                    defauts.append((r1, r2, "vertical", a1[0]))
        return defauts


def construire_banc() -> Banc:
    """Banc complet, câblé comme la plaque d'essai (docs/schemas/plaques/cablage_plaque.md)."""
    b = Banc()
    # ---- côté gauche (entrées ADC1, 1-Wire, porte, dégivrage, buzzer, voyant)
    b.rangee("G", [("hp", "potentiometer", 0, {"min": 0, "max": 1023, "value": 440, "step": 1,
                                                "startDegree": -135, "endDegree": 135}),
                   ("r_porte", "resistor", 0, {"value": "10000"}),
                   ("ils_porte", "slide-switch", 0, {"value": "0"}),
                   # ILS lu en tension (GPIO39 = ADC1) : ILS + 10 k vers la masse ; 100 k côté carte.
                   ("r_ils", "resistor", 0, {"value": "10000"})])
    # BP : transmetteur -> pont 10 k / 12 k -> GPIO33 (r_bp_h au-dessus, r_bp_b décalé sous sa broche 2).
    b.rangee("G", [("r_bp_b", "resistor", 79.75, {"value": "12000"}),
                   ("r_bp_h", "resistor", 21.75, {"value": "10000"}, {"x": ("r_bp_b", -58.8), "bord": True}),
                   ("bp", "dfr-water-pressure", 0, {"kpa": 105})])
    b.rangee("G", [("i_cmp", "dfr-current-50a", 0, {"amps": 3.0}), ("u_sec", "grove-ac-voltage-sensor", 0, {"voltage": 220})])
    b.rangee("G", [("i_vev", "dfr-current-50a", 0, {"amps": 0.3}), ("buzzer", "buzzer", 0, {"hasSignal": False})])
    # Dégivrage : interrupteur (image de la résistance E1) -> 1 kohm -> LED du PC817 ; collecteur sur GPIO14.
    b.rangee("G", [("opto", "opto-pc817", 30, {}),
                   ("r_led", "resistor", 40.35, {"value": "1000"}, {"x": ("opto", -143), "bord": True}),
                   ("degivrage", "slide-switch", 0, {"value": "0"}, {"x": ("r_led", -112), "bord": True})])
    b.rangee("G", [("r_porte_b", "resistor", 0, {"value": "100000"}),
                   ("r_opto", "resistor", 0, {"value": "10000"}),
                   ("voyant", "led", 0, {"color": "red", "label": "VOYANT"}),
                   ("r_voy", "resistor", 56.35, {"value": "220"}, {"x": ("voyant", -135), "bord": True})])
    # ---- côté droit (I2C, SPI, UART2, DHT11, relais)
    b.rangee("D", [("oled", "ssd1306", 0, {}), ("dht11", "dfr-dht11", 0, {"temperature": 30, "humidity": 60})])
    b.rangee("D", [("rtc", "ds3231", 0, {"temperature": 25}), ("relais", "grove-relay", 0, {})])
    b.rangee("D", [("sd", "microsd-card", 0, {}), ("gsm", "pro-sim800l", 0, {"baud": "9600"})])

    # ---- rangée haute : 5 DS18B20 sur le bus 1-Wire GPIO13, tirage 4,7 kohm
    for i, (pid, _, t) in enumerate(SONDES):
        b.composants.append({"id": pid, "metadataId": "pro-ds18b20", "x": 195 * i, "y": -215,
                             "properties": {"temperature": str(t)}})
    b.composants.append({"id": "r_ow", "metadataId": "resistor", "x": 990, "y": -200, "properties": {"value": "4700"}})
    b.y_rails = {"GND": -225, "13": -233, "3V3": -241}
    for pid, *_ in SONDES:
        b.carte(f"{pid}:DQ", "13"), b.carte(f"{pid}:GND", "GND"), b.carte(f"{pid}:VDD", "3V3")
    b.carte("r_ow:1", "3V3"), b.carte("r_ow:2", "13")

    # ---- liaisons à la carte
    for ref, r in [("hp:SIG", "32"), ("hp:VCC", "3V3"), ("hp:GND", "GND"),
                   ("ils_porte:2", "VN"), ("r_ils:2", "GND"), ("r_porte:1", "3V3"), ("r_porte:2", "VN"),
                   ("r_porte_b:1", "VN"), ("r_porte_b:2", "GND"),
                   ("bp:VCC", "5V"), ("bp:GND", "GND"), ("r_bp_b:1", "33"), ("r_bp_b:2", "GND"),
                   ("i_cmp:AOUT", "34"), ("i_cmp:VCC", "5V"), ("i_cmp:GND", "GND"),
                   ("u_sec:SIG", "VP"), ("u_sec:VCC", "3V3"), ("u_sec:GND", "GND"),
                   ("i_vev:AOUT", "35"), ("i_vev:VCC", "5V"), ("i_vev:GND", "GND"),
                   ("buzzer:1", "25"), ("buzzer:2", "GND"),
                   ("opto:COL", "14"), ("opto:EMIT", "GND"), ("opto:CAT", "GND"),
                   ("degivrage:1", "GND"), ("degivrage:3", "3V3"),
                   ("r_opto:1", "3V3"), ("r_opto:2", "14"),
                   ("r_voy:1", "26"), ("voyant:C", "GND"),
                   ("oled:DATA", "21"), ("oled:CLK", "22"), ("oled:VIN", "3V3"), ("oled:GND", "GND"),
                   ("dht11:DATA", "4"), ("dht11:VCC", "3V3"), ("dht11:GND", "GND"),
                   ("rtc:SDA", "21"), ("rtc:SCL", "22"), ("rtc:VCC", "3V3"), ("rtc:GND", "GND"),
                   ("relais:SIG", "2"), ("relais:VCC", "5V"), ("relais:GND", "GND"),
                   ("sd:CS", "27"), ("sd:DI", "23"), ("sd:DO", "19"), ("sd:SCK", "18"), ("sd:VCC", "3V3"), ("sd:GND", "GND"),
                   ("gsm:RXD", "17"), ("gsm:TXD", "16"), ("gsm:VCC", "5V"), ("gsm:GND", "GND")]:
        b.carte(ref, r)
    # ---- liaisons locales
    b.local("ils_porte:1", "r_ils:1")
    b.local("bp:AOUT", "r_bp_h:1")
    b.local("r_bp_h:2", "r_bp_b:1")
    b.local("degivrage:2", "r_led:1", lambda bb: [(bb.broche("degivrage:2")[0], bb.broche("r_led:1")[1])])
    b.local("r_led:2", "opto:AN")
    b.local("r_voy:2", "voyant:A", lambda bb: [(bb.broche("voyant:A")[0], bb.broche("r_voy:2")[1])])
    b.placer()
    b.router()
    return b


LEGENDE = """// Banc CF-DDF sur velxio.dev — légende (survoler un composant affiche son nom de catalogue)
//  En haut, de gauche à droite : 5 sondes DS18B20 étanches T_REF refoulement, T_LIQ entrée capillaire,
//    T_EVI entrée évaporateur, T_ASP aspiration, T_AMB enceinte (bus 1-Wire GPIO13) ; à droite, tirage 4,7 kohm.
//  À gauche de la carte, de haut en bas :
//    potentiomètre = HP (substitut du transmetteur 0-34,5 bar, GPIO32) · interrupteur + résistances = ILS de porte
//      lu en tension (GPIO39/VN) : 10 k vers 3,3 V, ILS + 10 k vers GND, 100 k côté carte ;
//      position 0 = porte fermée (~1,6 V), 1 = ouverte (~3 V) ; câble absent = 0 V = invalide (F10)
//    transmetteur DFRobot SEN0257 = BP (0-10 bar) + pont 10 k / 12 k (GPIO33)
//    capteur de courant 50 A = I compresseur (GPIO34) · capteur de tension AC = U secteur (GPIO36/VP)
//    capteur de courant 50 A = I ventilateur évaporateur (GPIO35) · buzzer (GPIO25)
//    2e interrupteur = résistance de dégivrage E1 -> 1 kohm -> PC817 (GPIO14, tirage 10 kohm)
//    voyant rouge + 220 ohm (GPIO26)
//  À droite de la carte : OLED SSD1306 et DS3231 (I2C 21/22), DHT11 air condenseur (GPIO4),
//    module relais de coupure KM1 (GPIO2), microSD (SPI 18/19/23, CS 27), SIM800L (UART2 16/17, SMS).
//  Couleurs : noir GND, rouge 3,3 V, brun 5 V, vert 1-Wire / DHT, jaune pressions, violet courants et
//    tension, bleu I2C, sarcelle SPI, orange sorties, cyan porte / dégivrage, marron GSM, gris liaisons locales.
"""

# ---------------------------------------------------------------- fichiers du projet
def aplatir(texte: str) -> str:
    return INCLUDE_LOCAL.sub(r'#include "\1"', texte)


# ESP Async WebServer et AsyncTCP : copiées dans le projet velxio.dev depuis firmware/.pio/libdeps
# (MÊMES versions que l'armoire ; lancer d'abord `pio run -e velxio`), licence LGPL jointe. velxio.dev
# ne peut pas les compiler depuis son catalogue (constaté le 04/12/2026) :
#  - il refuse tout le projet (HTTP 400) à cause d'une ligne `#include <../src/Hash.h>` réservée à
#    l'ESP8266, présente dans toutes les versions d'ESP Async WebServer, bien que jamais compilée sur ESP32 ;
#  - il compile sans watchdog de tâches initialisé (CONFIG_ESP_TASK_WDT_INIT=n) et sans option -D :
#    AsyncTCP >= 3.4.3 y échoue (« CONFIG_ESP_TASK_WDT_TIMEOUT_S was not declared »).
# Seules retouches, vérifiées à chaque génération : ces deux lignes ESP8266 mises en commentaire et
# CONFIG_ASYNC_TCP_USE_WDT à 0 par défaut (réglage prévu par AsyncTCP ; l'env `velxio` de platformio.ini
# passe le même -DCONFIG_ASYNC_TCP_USE_WDT=0). Le watchdog du firmware lui-même reste actif.
EMBARQUEES = ["ESPAsyncWebServer", "AsyncTCP"]
# Mises à jour : les versions suivent platformio.ini (env real, dont hérite velxio) ; après
# `pio pkg update` puis `pio run -e velxio`, la génération copie les nouvelles versions. Une retouche
# « facultative » dont la ligne a disparu (corrigée en amont) est simplement sautée ; une retouche
# obligatoire introuvable arrête la génération avec un message : la revoir sur la nouvelle version.
# Si velxio.dev corrige ses deux défauts, vider EMBARQUEES et remettre les deux noms dans BIBLIOTHEQUES.
RETOUCHES = [  # (bibliothèque, fichier, avant, après, obligatoire)
    ("ESPAsyncWebServer", "AsyncEventSource.h", "#include <../src/Hash.h>",
     "// #include <../src/Hash.h>  (ESP8266 seulement ; refusé par velxio.dev)", False),
    ("ESPAsyncWebServer", "AsyncWebSocket.h", "#include <../src/Hash.h>",
     "// #include <../src/Hash.h>  (ESP8266 seulement ; refusé par velxio.dev)", False),
    ("AsyncTCP", "AsyncTCP.h", "#define CONFIG_ASYNC_TCP_USE_WDT 1",
     "#define CONFIG_ASYNC_TCP_USE_WDT 0  // velxio.dev : watchdog de tâches non initialisé", True),
]


def bibliotheques_embarquees() -> list:
    racine = next((FW / ".pio/libdeps" / env for env in ("velxio", "real") if (FW / ".pio/libdeps" / env / "AsyncTCP").exists()), None)
    if racine is None:
        sys.exit("Bibliothèques absentes : lancer d'abord `pio run -e velxio` dans firmware/.")
    fichiers = []
    for nom in EMBARQUEES:
        src = racine / nom / "src"
        for f in sorted(src.rglob("*")):
            if f.is_file():
                texte = f.read_text(encoding="utf-8")
                for lib, fichier, avant, apres, obligatoire in RETOUCHES:
                    if lib == nom and f.name == fichier:
                        if avant in texte:
                            texte = texte.replace(avant, apres)
                        elif obligatoire:
                            sys.exit(f"{nom} {version(racine / nom)} : « {avant} » introuvable dans {fichier}. "
                                     "Nouvelle version : revoir RETOUCHES dans simulation/preparer_velxio.py.")
                fichiers.append({"name": f"lib/{nom}/src/{f.relative_to(src).as_posix()}", "content": texte})
        # velxio.dev aplatit les dossiers : un nom de licence par bibliothèque.
        fichiers.append({"name": f"lib/{nom}/LICENSE_{nom}.txt",
                         "content": f"{nom} {version(racine / nom)} (copie non modifiée hors RETOUCHES de "
                                    "simulation/preparer_velxio.py)\n\n" + (racine / nom / "LICENSE").read_text(encoding="utf-8")})
    return fichiers


def version(dossier: Path) -> str:
    return json.loads((dossier / "library.json").read_text(encoding="utf-8")).get("version", "?")


def config_velxio(mode: str) -> str:
    rejeu = "" if mode == "capteurs" else f"#define SCENARIO {int(mode)}  // 0 = NORMAL, 1..10 = F1..F10\n"
    return ("// GÉNÉRÉ par simulation/preparer_velxio.py : réglages du banc velxio.dev (inclus par main_real.cpp).\n"
            "#pragma once\n#define CF_DDF_VELXIO 1\n" + rejeu)


def projet(mode: str) -> dict:
    fichiers = [{"name": "sketch.ino", "content":
                 "// Point d'entrée Arduino de velxio.dev : vide. Le programme est src/main_real.cpp,\n"
                 "// le même que sur l'armoire, réglé par include/config_velxio.h.\n//\n" + LEGENDE},
                {"name": "include/config_velxio.h", "content": config_velxio(mode)}]
    fichiers += [{"name": s, "content": aplatir((FW / s).read_text(encoding="utf-8"))} for s in SOURCES]
    fichiers += bibliotheques_embarquees()
    dossiers = sorted({"/".join(f["name"].split("/")[:k]) for f in fichiers for k in range(1, f["name"].count("/") + 1)})
    banc = construire_banc()
    for verif in (banc.chevauchements, banc.fils_sur_composants, banc.superpositions):
        assert not verif(), (verif.__name__, verif())
    nom = "CF-DDF banc capteurs" if mode == "capteurs" else f"CF-DDF scenario {mode}"
    return {"format": "velxio-project", "version": 1, "name": nom,
            "boards": [{"id": CARTE, "boardKind": CARTE, "x": 0, "y": 0,
                        "activeFileGroupId": GROUPE, "languageMode": "arduino", "serialBaudRate": 0,
                        "libraries": BIBLIOTHEQUES}],
            "fileGroups": {GROUPE: fichiers}, "folderGroups": {GROUPE: dossiers},
            "components": banc.composants, "wires": banc.fils, "activeBoardId": CARTE}


def preparer(mode: str) -> Path:
    SORTIE.mkdir(parents=True, exist_ok=True)
    chemin = SORTIE / f"cf-ddf-{'capteurs' if mode == 'capteurs' else 'scenario' + mode}.vlx"
    chemin.write_text(json.dumps(projet(mode), ensure_ascii=False, indent=1), encoding="utf-8")
    return chemin


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "capteurs"
    for m in (["capteurs"] + [str(n) for n in range(11)]) if mode == "tout" else [mode]:
        p = preparer(m)
        print(f"{p} ({p.stat().st_size} o)")
