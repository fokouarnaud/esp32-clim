"""Compile et lance le banc des alertes sans internet (US-D1, US-D3).

Usage : python simulation/alertes/lancer_banc_alertes.py [scenario=3] [delai_appel_s=600]

Le vrai cœur ddf_core (contrôleur, gestion des notifications, pilote AT du SIM800L) tourne sur PC ;
seul le module SIM800L est simulé. La console montre les commandes AT, les SMS reçus par les
contacts (numéros factices), les appels, et les SMS « ETAT » / « OK » envoyés à l'armoire.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
ICI = Path(__file__).resolve().parent
CORE = RACINE / "firmware" / "lib" / "ddf_core" / "src"
GXX = Path.home() / ".platformio" / "packages" / "toolchain-gccmingw32" / "bin" / "g++.exe"


def main() -> None:
    gxx = str(GXX) if GXX.exists() else shutil.which("g++")
    if not gxx:
        sys.exit("g++ introuvable (installer l'env native de PlatformIO)")
    env = dict(os.environ, PATH=str(Path(gxx).parent) + os.pathsep + os.environ.get("PATH", ""))
    (ICI / "_build").mkdir(exist_ok=True)
    exe = ICI / "_build" / ("banc_alertes.exe" if os.name == "nt" else "banc_alertes")
    sources = sorted(str(p) for p in (CORE / "ddf").rglob("*.cpp"))
    subprocess.run([gxx, "-std=gnu++14", "-O2", "-Wall", "-Wextra", "-Werror", f"-I{CORE}",
                    str(ICI / "banc_alertes.cpp"), *sources, "-o", str(exe)], check=True, env=env)
    subprocess.run([str(exe), *sys.argv[1:]], check=True, env=env)


if __name__ == "__main__":
    main()
