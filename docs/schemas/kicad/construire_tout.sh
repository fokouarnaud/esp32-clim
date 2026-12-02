#!/bin/sh
# Chaîne complète schéma -> carte routée -> contrôles (depuis docs/schemas/kicad).
set -e
CLI="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
KPY="/c/Program Files/KiCad/9.0/bin/python.exe"
JAVA=$(ls "/c/Program Files/Eclipse Adoptium/"jre-25*/bin/java.exe | head -1)
FR="$HOME/.mcp-servers/freerouting/freerouting.jar"
mkdir -p _build
"$CLI" sch erc --severity-all --exit-code-violations -o erc.rpt cf-ddf.kicad_sch
"$CLI" sch export netlist -o cf-ddf.net cf-ddf.kicad_sch
rm -f cf-ddf.kicad_pcb
"$KPY" construire_carte.py
"$KPY" -c "import pcbnew,os; b=pcbnew.LoadBoard(os.path.abspath('cf-ddf.kicad_pcb')); assert pcbnew.ExportSpecctraDSN(b, os.path.abspath('_build/carte.dsn'))"
"$JAVA" -jar "$FR" -de _build/carte.dsn -do _build/carte.ses -mp 20 > _build/freerouting.log 2>&1
grep -o "final score: [^,]*, [^)]*)" _build/freerouting.log | tail -1
"$KPY" -c "import pcbnew,os; b=pcbnew.LoadBoard(os.path.abspath('cf-ddf.kicad_pcb')); assert pcbnew.ImportSpecctraSES(b, os.path.abspath('_build/carte.ses')); [b.Remove(t) for t in list(b.GetTracks()) if t.GetClass()=='PCB_TRACK' and t.GetLength()==0]; b.Save(os.path.abspath('cf-ddf.kicad_pcb'))"
"$CLI" pcb drc --schematic-parity --severity-all -o drc.rpt cf-ddf.kicad_pcb | tail -1
grep -E "^\*\* Found" drc.rpt
