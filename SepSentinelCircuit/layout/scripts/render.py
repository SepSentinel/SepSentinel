"""Render a board to PNG via kicad-cli SVG export.  Usage: render.py board.kicad_pcb out.png [layers] [scale]"""
import subprocess
import sys

import cairosvg

pcb, out = sys.argv[1], sys.argv[2]
layers = sys.argv[3] if len(sys.argv) > 3 else 'B.Cu,F.Cu,F.SilkS,F.Fab,F.CrtYd,Edge.Cuts'
scale = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0
svg = out.replace('.png', '.svg')
subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '-o', svg, '-l', layers, '--page-size-mode', '2',
                '--exclude-drawing-sheet', pcb], check=True, capture_output=True)
cairosvg.svg2png(url=svg, write_to=out, scale=scale, background_color='white')
print('wrote', out)
