#!/bin/bash
# build -> export -> autoroute -> import -> pour -> DRC.  Usage: ./route.sh <tag> [passes]
set -e
cd /home/claude/pcbwork
T=$1; MP=${2:-40}
python3 build_board.py out/SepSentinelCircuit.kicad_pcb 2>&1 | tail -1
python3 fix_dsn.py out/SepSentinelCircuit.dsn
cd out; rm -f $T.ses
cat > router.rules <<RULES
(rules PCB SepSentinelCircuit
  (snap_angle 
    fortyfive_degree
  )
  (autoroute_settings
    (fanout off)
    (autoroute on)
    (postroute on)
    (vias on)
    (via_costs ${VIACOST:-40})
    (plane_via_costs 5)
    (start_ripup_costs 100)
    (start_pass_no 1)
    (layer_rule F.Cu
      (active on)
      (preferred_direction horizontal)
      (preferred_direction_trace_costs 1.0)
      (against_preferred_direction_trace_costs 1.2)
    )
    (layer_rule B.Cu
      (active on)
      (preferred_direction vertical)
      (preferred_direction_trace_costs ${BCOST:-4.0})
      (against_preferred_direction_trace_costs ${BCOST2:-4.8})
    )
  )
)
RULES
timeout 400 xvfb-run -a java -jar ../tools/freerouting-1.9.0.jar -de SepSentinelCircuit.dsn -do $T.ses -dr router.rules -mp $MP -da > $T.log 2>&1
cd ..
python3 finish_board.py out/SepSentinelCircuit.kicad_pcb out/$T.ses out/$T.kicad_pcb 2>&1 | tail -4
python3 - "$T" <<'PY'
import re,collections,sys
txt=open(f'out/{sys.argv[1]}_drc.txt').read()
kinds=collections.Counter(re.findall(r'^\[(\w+)\]',txt,flags=re.M)); print(dict(kinds))
for b in re.split(r'\n(?=\[)',txt):
    m=re.match(r'\[(\w+)\]',b)
    if m and m.group(1) not in('lib_footprint_issues','lib_footprint_mismatch','silk_edge_clearance'):
        print(b.strip()[:330]); print('-')
PY
