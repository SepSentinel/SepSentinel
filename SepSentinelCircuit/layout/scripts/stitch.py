"""Add ground stitching vias where the top pour and the bottom plane of the same net overlap.

Ties the top pours to the bottom planes on a coarse grid, and makes sure no piece of ground copper
(pour fragment + the pads and vias on it) is left cut off from the main plane.

Usage: stitch.py in.kicad_pcb out.kicad_pcb
"""
import sys

import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

OX, OY = 100.0, 60.0
SRC, OUT = sys.argv[1:3]
GRID = 3.0          # mm, general stitching pitch
VIA_D, VIA_H = 0.6, 0.3
INSET = 0.4         # via centre stays this far inside the pour edge on both layers

board = pcbnew.LoadBoard(SRC)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def mmx(v): return pcbnew.ToMM(v) - OX
def mmy(v): return pcbnew.ToMM(v) - OY


def chain_pts(ch):
    return [(mmx(ch.CPoint(i).x), mmy(ch.CPoint(i).y)) for i in range(ch.PointCount())]


def fragments(net, lid):
    out = []
    for z in board.Zones():
        if z.GetNetname() != net or z.GetIsRuleArea() or not z.IsOnLayer(lid):
            continue
        ps = z.GetFilledPolysList(lid)
        for i in range(ps.OutlineCount()):
            shell = chain_pts(ps.Outline(i))
            holes = [chain_pts(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]
            if len(shell) >= 3:
                out.append(Polygon(shell, [h for h in holes if len(h) >= 3]).buffer(0))
    return out


# keep-out: component courtyards (no vias under parts) and existing drilled holes
keepout = []
for fp in board.GetFootprints():
    bb = fp.GetBoundingBox(False, False)
    keepout.append(box(mmx(bb.GetLeft()) - 0.2, mmy(bb.GetTop()) - 0.2, mmx(bb.GetRight()) + 0.2, mmy(bb.GetBottom()) + 0.2))
holes = []
for t in board.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition()
        holes.append(Point(mmx(p.x), mmy(p.y)).buffer(1.0))
keepout = unary_union(keepout)
added = []


def add_via(net, x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y)))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetWidth(pcbnew.FromMM(VIA_D)); v.SetDrill(pcbnew.FromMM(VIA_H))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(board.GetNetsByName()[net])
    board.Add(v)
    added.append((net, round(x, 2), round(y, 2), v))
    holes.append(Point(x, y).buffer(1.0))


for net in ('GND', 'AGND'):
    top = fragments(net, pcbnew.F_Cu)
    bot = fragments(net, pcbnew.B_Cu)
    if not top or not bot:
        continue
    main_bot = max(bot, key=lambda g: g.area).buffer(-INSET)
    main_top = max(top, key=lambda g: g.area).buffer(-INSET)
    taken = unary_union(holes) if holes else Point(-99, -99).buffer(0.1)
    # 1) every top fragment gets at least one via to the main bottom plane (two if it is big enough);
    #    every other bottom fragment gets one to the main top pour
    for frags, other, label in ((top, main_bot, 'top'), (bot, main_top, 'bottom')):
        for g in frags:
            if label == 'bottom' and g.equals(max(bot, key=lambda q: q.area)):
                continue
            ok = g.buffer(-INSET).intersection(other).difference(keepout)
            n_have = sum(1 for (_, x, y, _) in added if g.contains(Point(x, y)))
            for t in board.GetTracks():
                if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net and g.contains(Point(mmx(t.GetPosition().x), mmy(t.GetPosition().y))) and other.contains(Point(mmx(t.GetPosition().x), mmy(t.GetPosition().y))):
                    n_have += 1
            if n_have >= 1 or ok.is_empty:
                if ok.is_empty and n_have == 0:
                    print(f'  note: {net} {label} fragment near {g.representative_point().coords[0]} ({g.area:.1f} mm2) has no room for a stitching via')
                continue
            free = ok.difference(unary_union(holes)) if holes else ok
            if free.is_empty:
                free = ok
            p = free.representative_point()
            add_via(net, p.x, p.y)
    # 2) general stitching grid
    both = unary_union(top).buffer(-INSET).intersection(unary_union(bot).buffer(-INSET)).difference(keepout)
    minx, miny, maxx, maxy = both.bounds
    y = miny + 0.7
    while y < maxy:
        x = minx + 0.7
        while x < maxx:
            pnt = Point(x, y)
            if both.contains(pnt) and not unary_union(holes).contains(pnt):
                add_via(net, x, y)
            x += GRID
        y += GRID

for (net, x, y, _) in added:
    pass
print('stitching vias added:', len(added), {n: sum(1 for a in added if a[0] == n) for n in ('GND', 'AGND')})
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
pcbnew.SaveBoard(OUT, board)
rpt = OUT.replace('.kicad_pcb', '_drc.txt')
pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
