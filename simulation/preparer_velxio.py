"""Prépare le paquet d'import Velxio (US-G1/G2) : sketch.ino + coeur ddf_core + diagram.json.

Velxio importe un .zip dont il garde les .ino/.h/.cpp à plat (nom de base) et compile
lui-même le projet Arduino. On y place le MÊME coeur ddf_core que les envs PlatformIO ;
seule la forme des #include change ("ddf/x.h" -> "x.h"). Les sources ne sont pas modifiées.

Usage : python simulation/preparer_velxio.py [scenario 0..10]
Sortie : simulation/velxio/cf-ddf-scenario<n>.zip
"""
import json
import re
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DDF = RACINE / "firmware/lib/ddf_core/src/ddf"
MAIN = RACINE / "firmware/src/main_sim.cpp"
SORTIE = RACINE / "simulation/velxio"
INCLUDE_DDF = re.compile(r'#include\s+"ddf/([a-z0-9_]+\.h)"')

DIAGRAMME = {
    "version": 1,
    "author": "cf-ddf",
    "editor": "velxio",
    "parts": [
        {"type": "board-velxio-esp32", "id": "esp", "top": 0, "left": 0, "attrs": {}},
        {"type": "wokwi-resistor", "id": "r1", "top": 60, "left": 160, "attrs": {"value": "220"}},
        {"type": "wokwi-led", "id": "alarme", "top": 0, "left": 260, "attrs": {"color": "red", "label": "ALARME"}},
        {"type": "wokwi-resistor", "id": "r2", "top": 160, "left": 160, "attrs": {"value": "220"}},
        {"type": "wokwi-led", "id": "relais", "top": 100, "left": 260, "attrs": {"color": "yellow", "label": "RELAIS"}},
    ],
    "connections": [
        ["esp:TX", "$serialMonitor:RX", "", []],
        ["esp:RX", "$serialMonitor:TX", "", []],
        ["esp:2", "r1:1", "green", []],
        ["r1:2", "alarme:A", "green", []],
        ["alarme:C", "esp:GND.1", "black", []],
        ["esp:26", "r2:1", "orange", []],
        ["r2:2", "relais:A", "orange", []],
        ["relais:C", "esp:GND.1", "black", []],
    ],
    "dependencies": {},
}


def aplatir(texte: str) -> str:
    return INCLUDE_DDF.sub(r'#include "\1"', texte)


def preparer(scenario: int) -> Path:
    SORTIE.mkdir(parents=True, exist_ok=True)
    archive = SORTIE / f"cf-ddf-scenario{scenario}.zip"
    sketch = f"// GÉNÉRÉ par simulation/preparer_velxio.py (scénario {scenario}).\n#define SCENARIO {scenario}\n"
    sketch += aplatir(MAIN.read_text(encoding="utf-8"))
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("sketch.ino", sketch)
        for f in sorted(DDF.glob("*.[hc]*")):
            z.writestr(f.name, aplatir(f.read_text(encoding="utf-8")))
        z.writestr("diagram.json", json.dumps(DIAGRAMME, indent=2))
    return archive


if __name__ == "__main__":
    a = preparer(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    print(f"{a} ({a.stat().st_size} o)")
