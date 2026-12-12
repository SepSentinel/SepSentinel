"""Find copper groups of one net that are not joined to the main group (pads, vias, tracks, zone fill fragments).

Usage: islands.py board.kicad_pcb NET [NET ...]
"""
import sys

import pcbnew
from shapely.geometry import LineString, Point, Polygon, box

OX, OY = 100.0, 60.0
board = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def mmx(v): return pcbnew.ToMM(v) - OX
def mmy(v): return pcbnew.ToMM(v) - OY


def chain_pts(ch):
    return [(mmx(ch.CPoint(i).x), mmy(ch.CPoint(i).y)) for i in range(ch.PointCount())]


def check(net):
    items = []     # (label, layer set, shapely geometry)
    for z in board.Zones():
        if z.GetNetname() != net or z.GetIsRuleArea():
            continue
        for lid, L in ((pcbnew.F_Cu, 'F'), (pcbnew.B_Cu, 'B')):
            if not z.IsOnLayer(lid):
                continue
            ps = z.GetFilledPolysList(lid)
            for i in range(ps.OutlineCount()):
                shell = chain_pts(ps.Outline(i))
                holes = [chain_pts(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]
                if len(shell) >= 3:
                    pg = Polygon(shell, [h for h in holes if len(h) >= 3]).buffer(0)
                    c = pg.representative_point()
                    items.append((f'fill {L} area {pg.area:.1f} mm2 near ({c.x:.1f},{c.y:.1f})', {L}, pg))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() != net:
                continue
            bb = pad.GetBoundingBox()
            g = box(mmx(bb.GetLeft()), mmy(bb.GetTop()), mmx(bb.GetRight()), mmy(bb.GetBottom()))
            Ls = {L for lid, L in ((pcbnew.F_Cu, 'F'), (pcbnew.B_Cu, 'B')) if pad.IsOnLayer(lid)}
            items.append((f'pad {fp.GetReference()}.{pad.GetNumber()} ({mmx(pad.GetPosition().x):.2f},{mmy(pad.GetPosition().y):.2f})', Ls, g))
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            items.append((f'via ({mmx(p.x):.2f},{mmy(p.y):.2f})', {'F', 'B'}, Point(mmx(p.x), mmy(p.y)).buffer(pcbnew.ToMM(t.GetWidth()) / 2)))
        else:
            a, b = t.GetStart(), t.GetEnd()
            L = 'F' if t.GetLayer() == pcbnew.F_Cu else 'B'
            ls = LineString([(mmx(a.x), mmy(a.y)), (mmx(b.x), mmy(b.y))]) if (a.x, a.y) != (b.x, b.y) else Point(mmx(a.x), mmy(a.y))
            items.append((f'track {L} ({mmx(a.x):.2f},{mmy(a.y):.2f})-({mmx(b.x):.2f},{mmy(b.y):.2f})', {L}, ls.buffer(pcbnew.ToMM(t.GetWidth()) / 2)))
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    from shapely.strtree import STRtree
    geoms = [g for _, _, g in items]
    tree = STRtree(geoms)
    for i, (_, Li, gi) in enumerate(items):
        for j in tree.query(gi):
            j = int(j)
            if j <= i or not (Li & items[j][1]):
                continue
            if gi.intersects(geoms[j]):
                parent[find(i)] = find(j)
    groups = {}
    for i in range(len(items)):
        groups.setdefault(find(i), []).append(i)
    gs = sorted(groups.values(), key=lambda g: -sum(geoms[i].area for i in g))
    print(f'{net}: {len(items)} copper items in {len(gs)} group(s)')
    for g in gs[1:]:
        print('  separate group:')
        for i in g:
            print('     ', items[i][0])
    return len(gs)


bad = sum(check(n) - 1 for n in sys.argv[2:])
print('isolated groups total:', bad)
