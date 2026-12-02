"""Rend un fichier KiCad écrit par le serveur MCP (format KiCad 10) lisible par KiCad 9.0.

Usage : python docs/schemas/kicad/compat_kicad9.py <fichier.kicad_sch|.kicad_pcb> ...
KiCad 9 refuse le numéro de version 20260101 et quatre attributs propres à KiCad 10
(body_style, in_pos_files, show_name, do_not_autoplace) ; leur valeur écrite par le serveur
est celle par défaut de KiCad 9, les retirer ne change donc pas le schéma.
"""
import re
import sys

VERSIONS = {".kicad_sch": "20250114", ".kicad_pcb": "20241229"}
ATTRIBUTS = r"\n\s*\((?:body_style 1|in_pos_files yes|show_name no|do_not_autoplace no)\)"

for chemin in sys.argv[1:]:
    ext = chemin[chemin.rfind("."):]
    s = open(chemin, encoding="utf-8").read()
    s = re.sub(r"\(version 2026\d{4}\)", f"(version {VERSIONS[ext]})", s, count=1)
    s = re.sub(ATTRIBUTS, "", s)
    open(chemin, "w", encoding="utf-8", newline="\n").write(s)
    print(f"OK  {chemin}")
