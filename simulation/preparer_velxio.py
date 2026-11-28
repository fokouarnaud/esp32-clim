"""Prépare les paquets d'import Velxio (US-G1/G2/G3).

Deux modes :
  python simulation/preparer_velxio.py <n>          scénario n rejoué (0 = NORMAL, 1..10 = F1..F10)
  python simulation/preparer_velxio.py capteurs     sondes et capteurs câblés (composants Velxio)

Velxio importe un .zip dont il garde les .ino/.h/.cpp à plat et compile lui-même le projet.
On y place le MÊME coeur ddf_core que les envs PlatformIO ; seule la forme des #include change
("ddf/x.h" -> "x.h", "hal_real/x.h" -> "x.h"). Les sources ne sont pas modifiées.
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
CHIPS = RACINE / "simulation/velxio/chips"
SORTIE = RACINE / "simulation/velxio"
INCLUDE_LOCAL = re.compile(r'#include\s+"(?:ddf|hal_real)/([a-z0-9_]+\.h)"')

SERIE = [["esp:TX", "$serialMonitor:RX", "", []], ["esp:RX", "$serialMonitor:TX", "", []]]


def partie(type_, id_, x, y, attrs=None):
    return {"type": type_, "id": id_, "top": y, "left": x, "attrs": attrs or {}}


def diagramme_scenario():
    return {
        "version": 1, "author": "cf-ddf", "editor": "velxio",
        "parts": [
            partie("board-velxio-esp32", "esp", 0, 0),
            partie("wokwi-resistor", "r1", 160, 60, {"value": "220"}),
            partie("wokwi-led", "alarme", 260, 0, {"color": "red", "label": "ALARME"}),
            partie("wokwi-resistor", "r2", 160, 160, {"value": "220"}),
            partie("wokwi-led", "relais", 260, 100, {"color": "yellow", "label": "RELAIS"}),
        ],
        "connections": SERIE + [
            ["esp:2", "r1:1", "green", []], ["r1:2", "alarme:A", "green", []], ["alarme:C", "esp:GND", "black", []],
            ["esp:26", "r2:1", "orange", []], ["r2:2", "relais:A", "orange", []], ["relais:C", "esp:GND", "black", []],
        ],
        "dependencies": {},
    }


# Point de fonctionnement sain (voir firmware/lib/ddf_core/src/ddf/scenario.cpp et CoolProp).
PT100 = [("pt_ref", 5, 87.0, "T_REF"), ("pt_liq", 13, 38.0, "T_LIQ"), ("pt_evi", 14, -29.0, "T_EVI"),
         ("pt_asp", 25, -22.0, "T_ASP"), ("pt_amb", 26, -18.0, "T_AMB")]


def diagramme_capteurs():
    parts = [partie("board-velxio-esp32", "esp", 0, 0)]
    cx = []
    for i, (id_, cs, t, _) in enumerate(PT100):
        parts.append(partie("chip-max31865", id_, 300, -200 + 90 * i, {"temperature": str(t), "sonde_ouverte": "0"}))
        cx += [[f"esp:{cs}", f"{id_}:CS", "purple", []], ["esp:18", f"{id_}:SCK", "blue", []],
               ["esp:23", f"{id_}:MOSI", "green", []], ["esp:19", f"{id_}:MISO", "yellow", []],
               ["esp:3V3", f"{id_}:VIN", "red", []], ["esp:GND", f"{id_}:GND", "black", []]]
    parts += [
        partie("wokwi-potentiometer", "pot_hp", -260, -120, {"value": "534"}),
        partie("wokwi-potentiometer", "pot_bp", -260, 20, {"value": "183"}),
        partie("wokwi-dht22", "dht_cond", -260, 160, {"temperature": "30", "humidity": "60"}),
        partie("chip-pcf8574q", "pcf", 560, 120),
        partie("wokwi-slide-switch", "sw_porte", 760, 60, {"value": "0"}),
        partie("wokwi-slide-switch", "sw_degiv", 760, 140, {"value": "0"}),
        partie("wokwi-resistor", "r_rel", 700, 220, {"value": "220"}),
        partie("wokwi-led", "led_relais", 800, 220, {"color": "yellow", "label": "RELAIS"}),
        partie("wokwi-resistor", "r_buz", 700, 280, {"value": "220"}),
        partie("wokwi-led", "led_buzzer", 800, 280, {"color": "orange", "label": "BUZZER"}),
        partie("wokwi-resistor", "r_voy", 700, 340, {"value": "220"}),
        partie("wokwi-led", "led_alarme", 800, 340, {"color": "red", "label": "ALARME"}),
        partie("wokwi-ssd1306", "oled", 560, -120),
    ]
    cx += [
        ["esp:3V3", "pot_hp:VCC", "red", []], ["esp:GND", "pot_hp:GND", "black", []], ["pot_hp:SIG", "esp:32", "green", []],
        ["esp:3V3", "pot_bp:VCC", "red", []], ["esp:GND", "pot_bp:GND", "black", []], ["pot_bp:SIG", "esp:33", "green", []],
        ["esp:3V3", "dht_cond:VCC", "red", []], ["esp:GND", "dht_cond:GND", "black", []], ["dht_cond:SDA", "esp:4", "green", []],
        ["esp:21", "pcf:SDA", "blue", []], ["esp:22", "pcf:SCL", "orange", []],
        ["esp:3V3", "pcf:VCC", "red", []], ["esp:GND", "pcf:GND", "black", []],
        ["esp:21", "oled:SDA", "blue", []], ["esp:22", "oled:SCL", "orange", []],
        ["esp:3V3", "oled:VCC", "red", []], ["esp:GND", "oled:GND", "black", []],
        # Interrupteurs à niveau franc (Velxio ne modélise pas le tirage d'une broche en l'air ;
        # sur la carte réelle, tirages 10 kohm, voir docs/conception/interfaces.md).
        # Porte : position 0 (1-2) = masse = porte fermée ; position 1 (2-3) = 3,3 V = ouverte.
        ["sw_porte:2", "pcf:P3", "purple", []], ["sw_porte:1", "esp:GND", "black", []], ["sw_porte:3", "esp:3V3", "red", []],
        # Dégivrage : position 0 (1-2) = 3,3 V = inactif ; position 1 (2-3) = masse = résistance alimentée.
        ["sw_degiv:2", "pcf:P4", "purple", []], ["sw_degiv:1", "esp:3V3", "red", []], ["sw_degiv:3", "esp:GND", "black", []],
    ]
    # Relais de coupure : GPIO2 actif haut (le transistor NPN du montage réel est représenté par le voyant).
    cx += [["esp:2", "r_rel:1", "orange", []], ["r_rel:2", "led_relais:A", "orange", []], ["led_relais:C", "esp:GND", "black", []]]
    # Buzzer et voyant actifs bas : anode au 3V3 via la résistance, cathode sur la broche du PCF8574.
    for r, led, p in [("r_buz", "led_buzzer", "P1"), ("r_voy", "led_alarme", "P2")]:
        cx += [["esp:3V3", f"{r}:1", "red", []], [f"{r}:2", f"{led}:A", "red", []], [f"{led}:C", f"pcf:{p}", "black", []]]
    return {"version": 1, "author": "cf-ddf", "editor": "velxio", "parts": parts,
            "connections": SERIE + cx, "dependencies": {}}


def aplatir(texte: str) -> str:
    return INCLUDE_LOCAL.sub(r'#include "\1"', texte)


def ecrire_coeur(z: zipfile.ZipFile) -> None:
    for f in sorted(DDF.glob("*.[hc]*")):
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
        for f in sorted(CHIPS.glob("*.chip.*")):
            z.writestr(f.name, f.read_text(encoding="utf-8"))
        z.writestr("libraries.txt", "DHT sensor library\nAdafruit Unified Sensor\nAdafruit SSD1306\nAdafruit GFX Library\n")
        z.writestr("diagram.json", json.dumps(diagramme_capteurs(), indent=2))
    return archive


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "3"
    a = preparer_capteurs() if mode == "capteurs" else preparer_scenario(int(mode))
    print(f"{a} ({a.stat().st_size} o)")
