#!/bin/bash
# Rebuild the board from the placement, hand routes and the frozen autoroute session, then check it.
set -e
cd /home/claude/pcbwork
python3 build_board.py out/SepSentinelCircuit.kicad_pcb | tail -1
python3 finish_board.py out/SepSentinelCircuit.kicad_pcb routes/autoroute.ses out/f1.kicad_pcb | tail -3
python3 stitch.py out/f1.kicad_pcb out/f2.kicad_pcb | grep -v "no room"
python3 islands.py out/f2.kicad_pcb GND AGND | tail -3
python3 - <<'PY'
import re,collections
txt=open('out/f2_drc.txt').read()
kinds=collections.Counter(re.findall(r'^\[(\w+)\]',txt,flags=re.M)); print(dict(kinds))
print(re.findall(r'Found \d+ [^\n*]+',txt))
for b in re.split(r'\n(?=\[)',txt):
    m=re.match(r'\[(\w+)\]',b)
    if m and m.group(1) not in('lib_footprint_issues','lib_footprint_mismatch','silk_edge_clearance'):
        print(b.strip()[:330]); print('-')
PY
