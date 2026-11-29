"""Prépare les paquets d'import Velxio (US-G1/G2/G3).

Deux modes :
  python simulation/preparer_velxio.py <n>          scénario n rejoué (0 = NORMAL, 1..10 = F1..F10)
  python simulation/preparer_velxio.py capteurs     sondes et capteurs câblés (velxio.dev, composants achetables)

Velxio importe un .zip dont il garde les .ino/.h/.cpp à plat et compile lui-même le projet.
On y place le MÊME coeur ddf_core que les envs PlatformIO ; seule la forme des #include change
("ddf/couche/x.h" -> "x.h", "hal_real/x.h" -> "x.h"). Les sources ne sont pas modifiées.
Sortie : simulation/velxio/cf-ddf-<mode>.zip
"""
import json
import re
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DDF = RACINE / "firmware/lib/ddf_core/src/ddf"
SRC = RACINE / "firmware/src"
SORTIE = RACINE / "simulation/velxio"
INCLUDE_LOCAL = re.compile(r'#include\s+"(?:ddf|hal_real)/(?:[a-z_]+/)?([a-z0-9_]+\.h)"')

# Carte réelle du projet : ESP32-DevKitC V4 (clone 38 broches). Velxio la propose sous ce type ;
# ses broches de masse s'appellent GND.1 / GND.2 / GND.3 (pas « GND »).
CARTE = "board-velxio-esp32-devkit-c-v4"  # forme Velxio : board-velxio-<carte>
GND = "esp:GND.1"

SERIE = [["esp:TX", "$serialMonitor:RX", "", []], ["esp:RX", "$serialMonitor:TX", "", []]]


def partie(type_, id_, x, y, attrs=None):
    return {"type": type_, "id": id_, "top": y, "left": x, "attrs": attrs or {}}


def diagramme_scenario():
    return {
        "version": 1, "author": "cf-ddf", "editor": "velxio",
        "parts": [
            partie(CARTE, "esp", 0, 0),
            partie("wokwi-resistor", "r1", 160, 60, {"value": "220"}),
            partie("wokwi-led", "alarme", 260, 0, {"color": "red", "label": "ALARME"}),
            partie("wokwi-resistor", "r2", 160, 160, {"value": "220"}),
            partie("wokwi-led", "relais", 260, 100, {"color": "yellow", "label": "RELAIS"}),
        ],
        "connections": SERIE + [
            ["esp:2", "r1:1", "green", []], ["r1:2", "alarme:A", "green", []], ["alarme:C", GND, "black", []],
            ["esp:26", "r2:1", "orange", []], ["r2:2", "relais:A", "orange", []], ["relais:C", GND, "black", []],
        ],
        "dependencies": {},
    }


# Composant DS18B20 de velxio.dev : type « pro-ds18b20 » (catalogue : pro_only = false, gratuit en
# ligne, absent de la version Docker), broches GND / VCC / DQ, propriété « temperature » en °C.
# Valeurs = point sain du modèle (affiché par le firmware au démarrage : « sain T_xxx = ... »).
TYPE_DS18B20 = "pro-ds18b20"
SONDES = [("t_ref", "T_REF", 87.1), ("t_liq", "T_LIQ", 37.7), ("t_evi", "T_EVI", -28.8),
          ("t_asp", "T_ASP", -22.1), ("t_amb", "T_AMB", -18.2)]


def diagramme_capteurs():
    """Uniquement des composants achetables (AGENTS.md), câblés comme sur la carte réelle."""
    parts = [partie(CARTE, "esp", 0, 0)]
    cx = []
    parts += [
        partie("wokwi-potentiometer", "pot_hp", -260, -120, {"value": "440"}),
        partie("wokwi-potentiometer", "pot_bp", -260, 20, {"value": "151"}),
        partie("wokwi-dht22", "dht_cond", -260, 160, {"temperature": "30", "humidity": "60"}),
        partie("wokwi-resistor", "r_ow", -120, -260, {"value": "4700"}),
        # ILS de porte (GPIO39) et opto de dégivrage (GPIO14) : interrupteurs à niveau franc.
        partie("wokwi-slide-switch", "sw_porte", 300, 60, {"value": "0"}),
        partie("wokwi-slide-switch", "sw_degiv", 300, 140, {"value": "0"}),
        partie("wokwi-resistor", "r_rel", 260, 220, {"value": "220"}),
        partie("wokwi-led", "led_relais", 360, 220, {"color": "yellow", "label": "RELAIS"}),
        partie("wokwi-resistor", "r_buz", 260, 280, {"value": "220"}),
        partie("wokwi-led", "led_buzzer", 360, 280, {"color": "orange", "label": "BUZZER"}),
        partie("wokwi-resistor", "r_voy", 260, 340, {"value": "220"}),
        partie("wokwi-led", "led_alarme", 360, 340, {"color": "red", "label": "ALARME"}),
        partie("wokwi-ssd1306", "oled", 300, -120),
    ]
    for i, (pid, _, t) in enumerate(SONDES):
        parts.append(partie(TYPE_DS18B20, pid, -260 + 110 * i, -330, {"temperature": str(t)}))
        cx += [[f"{pid}:DQ", "esp:13", "green", []], [f"{pid}:GND", GND, "black", []],
               [f"{pid}:VCC", "esp:3V3", "red", []]]
    cx += [["r_ow:1", "esp:3V3", "red", []], ["r_ow:2", "esp:13", "green", []]]
    cx += [
        ["esp:3V3", "pot_hp:VCC", "red", []], [GND, "pot_hp:GND", "black", []], ["pot_hp:SIG", "esp:32", "green", []],
        ["esp:3V3", "pot_bp:VCC", "red", []], [GND, "pot_bp:GND", "black", []], ["pot_bp:SIG", "esp:33", "green", []],
        ["esp:3V3", "dht_cond:VCC", "red", []], [GND, "dht_cond:GND", "black", []], ["dht_cond:SDA", "esp:4", "green", []],
        ["esp:21", "oled:SDA", "blue", []], ["esp:22", "oled:SCL", "orange", []],
        ["esp:3V3", "oled:VCC", "red", []], [GND, "oled:GND", "black", []],
        # Porte : position 0 (1-2) = masse = ILS fermé = porte fermée ; position 1 (2-3) = 3,3 V = ouverte.
        ["sw_porte:2", "esp:VN", "purple", []], ["sw_porte:1", GND, "black", []], ["sw_porte:3", "esp:3V3", "red", []],
        # Dégivrage : position 0 (1-2) = 3,3 V = opto bloqué ; position 1 (2-3) = masse = résistance alimentée.
        ["sw_degiv:2", "esp:14", "purple", []], ["sw_degiv:1", "esp:3V3", "red", []], ["sw_degiv:3", GND, "black", []],
    ]
    # Sorties actives haut : relais GPIO2 (NPN sur la carte réelle), buzzer GPIO25, voyant GPIO26.
    for r, led, b in [("r_rel", "led_relais", "2"), ("r_buz", "led_buzzer", "25"), ("r_voy", "led_alarme", "26")]:
        cx += [[f"esp:{b}", f"{r}:1", "orange", []], [f"{r}:2", f"{led}:A", "orange", []], [f"{led}:C", GND, "black", []]]
    return {"version": 1, "author": "cf-ddf", "editor": "velxio", "parts": parts,
            "connections": SERIE + cx, "dependencies": {}}


def aplatir(texte: str) -> str:
    return INCLUDE_LOCAL.sub(r'#include "\1"', texte)


def ecrire_coeur(z: zipfile.ZipFile) -> None:
    for f in sorted(DDF.rglob("*.[hc]*")):
        z.writestr(f.name, aplatir(f.read_text(encoding="utf-8")))


def preparer_scenario(n: int) -> Path:
    archive = SORTIE / f"cf-ddf-scenario{n}.zip"
    sketch = f"// GÉNÉRÉ par simulation/preparer_velxio.py (scénario {n}).\n#define SCENARIO {n}\n"
    sketch += aplatir((SRC / "main_sim.cpp").read_text(encoding="utf-8"))
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("sketch.ino", sketch)
        ecrire_coeur(z)
        z.writestr("diagram.json", json.dumps(diagramme_scenario(), indent=2))
    return archive


def preparer_capteurs() -> Path:
    archive = SORTIE / "cf-ddf-capteurs.zip"
    sketch = "// GÉNÉRÉ par simulation/preparer_velxio.py (capteurs câblés).\n"
    sketch += aplatir((SRC / "main_sim_capteurs.cpp").read_text(encoding="utf-8"))
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("sketch.ino", sketch)
        ecrire_coeur(z)
        z.writestr("adaptateurs.h", aplatir((SRC / "hal_real/adaptateurs.h").read_text(encoding="utf-8")))
        z.writestr("libraries.txt", "DHT sensor library\nAdafruit Unified Sensor\nAdafruit SSD1306\nAdafruit GFX Library\nAdafruit BusIO\nOneWire\n")
        z.writestr("diagram.json", json.dumps(diagramme_capteurs(), indent=2))
    return archive


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "3"
    a = preparer_capteurs() if mode == "capteurs" else preparer_scenario(int(mode))
    print(f"{a} ({a.stat().st_size} o)")
