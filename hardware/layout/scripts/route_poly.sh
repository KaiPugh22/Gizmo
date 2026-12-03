#!/bin/zsh
# route.sh <placed board> <name> [extra route.py args]: proof-routing on a private copy
B=$1; n=$2; shift 2
K=/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/bc/c/k
R=$K/r; PY=~/.kicad-mcp/addon-venv/bin/python; KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
DRU=/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/review/route/f3a.dru.keep
PRO=/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/bc/c/k/route.kicad_pro
cd ~/.kicad-mcp/KiCadRoutingTools
$KP $K/prep.py $B $R/${n}0.kicad_pcb > $R/$n.prep.log 2>&1
cp $PRO $R/${n}0.kicad_pro
$PY py_router/add_rule_area.py $R/${n}0.kicad_pcb $R/${n}a.kicad_pcb --name analog --polygon 170,25.5 183,25.5 183,27.5 191.7,27.5 191.7,48.5 170,48.5 --layers F.Cu In2.Cu B.Cu --forbid copperpour > $R/$n.area.log 2>&1
cp $DRU $R/${n}a.kicad_dru; cp $PRO $R/${n}a.kicad_pro
$PY py_router/qfn_fanout.py $R/${n}a.kicad_pcb --output $R/${n}c.kicad_pcb --component U11 --escape-method underpad --allow-via-in-pad --width 0.1 --clearance 0.1 --via-size 0.3 --via-drill 0.15 --grid-step 0.05 --no-fix-drc-settings --nets "*" "!GND_EEG" "!GND_MAIN" > $R/$n.fan.log 2>&1
cp $DRU $R/${n}c.kicad_dru; cp $PRO $R/${n}c.kicad_pro
$PY py_router/route.py $R/${n}c.kicad_pcb $R/${n}out.kicad_pcb --nets "*" --track-width 0.1 --clearance 0.1 --via-size 0.3 --via-drill 0.15 --no-fix-drc-settings --layers F.Cu In2.Cu B.Cu --grid-step 0.05 "$@" > $R/$n.log 2>&1
echo "exit $?" > $R/$n.done
