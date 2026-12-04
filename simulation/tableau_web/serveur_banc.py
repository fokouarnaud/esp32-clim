"""Banc du tableau de bord smartphone (US-E2), sans ESP32 : le PC joue le rôle de l'armoire.

Usage : python simulation/tableau_web/serveur_banc.py [scenario=3] [t0_s=3400] [pas_s=0.5] [port=8080]

1. Compile banc_web.cpp avec le cœur ddf_core du firmware (même g++ que la campagne).
2. Sert sur http://<PC>:<port>/ exactement ce que sert l'ESP32 :
   /               page du tableau de bord (pageTableauDeBord() du cœur, octet pour octet)
   /api/etat       dernier JSON etatJson() du vrai ControleurDdf
   /api/depannage  fiche du défaut actif (ficheDepannage() du cœur)
   /ws             WebSocket : le JSON poussé toutes les secondes, comme DiffuseurWebSocket(1000)
3. Rejoue le scénario (0 = NORMAL, n = Fn) à partir de t0, un cycle de 10 s simulées tous les pas_s.

Sur un smartphone Android branché en USB :  adb reverse tcp:8080 tcp:8080
puis ouvrir http://localhost:8080 dans Chrome. Sur le WiFi du PC : http://<IP du PC>:8080.
Seule la bibliothèque standard de Python est utilisée (WebSocket RFC 6455 minimal, texte seul).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
ICI = Path(__file__).resolve().parent
BUILD = ICI / "_build"
CORE = RACINE / "firmware" / "lib" / "ddf_core" / "src"
GXX = Path.home() / ".platformio" / "packages" / "toolchain-gccmingw32" / "bin" / "g++.exe"
GUID_WS = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

etat = {"json": "{}", "fiches": {}}
verrou = threading.Lock()


def compiler() -> tuple[Path, dict]:
    gxx = str(GXX) if GXX.exists() else shutil.which("g++")
    if not gxx:
        sys.exit("g++ introuvable (installer l'env native de PlatformIO)")
    env = dict(os.environ, PATH=str(Path(gxx).parent) + os.pathsep + os.environ.get("PATH", ""))
    BUILD.mkdir(exist_ok=True)
    exe = BUILD / ("banc_web.exe" if os.name == "nt" else "banc_web")
    sources = sorted(str(p) for p in (CORE / "ddf").rglob("*.cpp"))
    subprocess.run([gxx, "-std=gnu++14", "-O2", "-Wall", "-Wextra", "-Werror", f"-I{CORE}",
                    str(ICI / "banc_web.cpp"), *sources, "-o", str(exe)], check=True, env=env)
    return exe, env


def rejouer(exe: Path, env: dict, scenario: int, t0: int, pas: float) -> None:
    p = subprocess.Popen([str(exe), "flux", str(scenario), str(t0)], stdout=subprocess.PIPE,
                         env=env, text=True, encoding="utf-8")
    for ligne in p.stdout:
        with verrou:
            etat["json"] = ligne.strip()
        time.sleep(pas)
    print("Fin du scénario : le dernier état reste affiché.")


def trame_texte(texte: str) -> bytes:
    data = texte.encode("utf-8")
    n = len(data)
    if n < 126:
        tete = bytes([0x81, n])
    elif n < 65536:
        tete = bytes([0x81, 126]) + n.to_bytes(2, "big")
    else:
        tete = bytes([0x81, 127]) + n.to_bytes(8, "big")
    return tete + data


class Gestionnaire(BaseHTTPRequestHandler):
    page: bytes = b""
    exe: Path = Path()
    env: dict = {}

    def log_message(self, *_):  # console lisible pendant la démonstration
        pass

    def envoyer(self, code: int, type_: str, corps: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):  # noqa: N802 (nom imposé par http.server)
        chemin = self.path.split("?")[0]
        if chemin == "/":
            self.envoyer(200, "text/html; charset=utf-8", self.page)
        elif chemin == "/api/etat":
            with verrou:
                j = etat["json"]
            self.envoyer(200, "application/json", j.encode("utf-8"))
        elif chemin == "/api/depannage":
            self.envoyer(200, "text/plain; charset=utf-8", self.fiche().encode("utf-8"))
        elif chemin == "/ws" and self.headers.get("Upgrade", "").lower() == "websocket":
            self.websocket()
        else:
            self.envoyer(404, "text/plain", b"")

    def fiche(self) -> str:
        with verrou:
            code = (json.loads(etat["json"]).get("diag") or {}).get("defaut")
        if not code:
            return ""
        if code not in etat["fiches"]:
            r = subprocess.run([str(self.exe), "depannage", code[1:]], capture_output=True,
                               env=self.env, text=True, encoding="utf-8", check=True)
            etat["fiches"][code] = r.stdout
        return etat["fiches"][code]

    def websocket(self) -> None:
        cle = self.headers["Sec-WebSocket-Key"]
        accept = base64.b64encode(hashlib.sha1((cle + GUID_WS).encode()).digest()).decode()
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        try:
            while True:
                with verrou:
                    j = etat["json"]
                self.wfile.write(trame_texte(j))
                self.wfile.flush()
                time.sleep(1.0)  # DiffuseurWebSocket(1000) du firmware
        except (ConnectionError, OSError):
            return


def main() -> None:
    a = sys.argv[1:]
    scenario = int(a[0]) if len(a) > 0 else 3
    t0 = int(a[1]) if len(a) > 1 else 3400
    pas = float(a[2]) if len(a) > 2 else 0.5
    port = int(a[3]) if len(a) > 3 else 8080
    exe, env = compiler()
    Gestionnaire.page = subprocess.run([str(exe), "page"], capture_output=True, env=env,
                                       check=True).stdout
    Gestionnaire.exe, Gestionnaire.env = exe, env
    threading.Thread(target=rejouer, args=(exe, env, scenario, t0, pas), daemon=True).start()
    nom = "NORMAL" if scenario == 0 else f"F{scenario}"
    print(f"Scénario {nom} à partir de t = {t0} s (défaut introduit à 3600 s), "
          f"1 cycle de 10 s toutes les {pas} s")
    print(f"Tableau de bord : http://localhost:{port}/   (Android : adb reverse tcp:{port} tcp:{port})")
    ThreadingHTTPServer(("0.0.0.0", port), Gestionnaire).serve_forever()


if __name__ == "__main__":
    main()
