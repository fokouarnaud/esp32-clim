#!/bin/sh
# Chaîne schéma -> contrôle ERC -> netlist -> plan de la plaque d'essai (depuis docs/schemas/kicad).
# Pas de circuit imprimé : le montage se fait sur une plaque perforée en bakélite 10 x 20 cm.
set -e
CLI="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
KPY="/c/Program Files/KiCad/9.0/bin/python.exe"
"$CLI" sch erc --severity-all --exit-code-violations -o erc.rpt cf-ddf.kicad_sch
"$CLI" sch export netlist -o cf-ddf.net cf-ddf.kicad_sch
"$CLI" sch export pdf -o production/schema_cf-ddf.pdf cf-ddf.kicad_sch
"$KPY" ../plaques/construire_plaques.py
grep "ERC messages" erc.rpt
