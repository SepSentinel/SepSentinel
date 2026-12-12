# How the Rev B board file was generated

These scripts rebuild `SepSentinelCircuit.kicad_pcb` from the schematic. You do not need them to open or edit the board in KiCad.

They ran on Linux with KiCad 7.0.11 (its `pcbnew` Python module and standard footprint libraries), Python 3 with `shapely`, and Freerouting 1.9.0. The two shell scripts use the absolute path `/home/claude/pcbwork`; change it to wherever you put this folder.

| Step | File | What it does |
| --- | --- | --- |
| 1 | `netlist.py` | Reads the KiCad schematic and writes `netlist.json` (parts, pins, nets) |
| 2 | `placement.py`, `check_place.py` | Board size and the position of every part; overlap check |
| 3 | `preroutes.py` | Every hand-placed track and via, in board millimetres from the top-left corner |
| 4 | `build_board.py` | Builds the board: footprints, nets, outline, silkscreen, keep-out, bottom planes, hand routes. Exports the autorouter input |
| 5 | `route.sh` | Runs Freerouting on what is left (not needed again: the result is frozen in `routes/autoroute.ses`) |
| 6 | `finish_board.py` | Imports the autorouter result and adds the top ground pours |
| 7 | `stitch.py` | Adds ground stitching vias |
| 8 | `islands.py`, `netgraph.py` | Checks: ground copper cut off from the plane; supply path length and resistance per load |

`make_final.sh` runs steps 4, 6, 7 and the checks in order.
