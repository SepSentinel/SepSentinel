"""Import an autorouter session, add top-layer pours, fill zones, save, run DRC.

Usage: python3 finish_board.py placed.kicad_pcb session.ses routed.kicad_pcb
"""
import sys

import pcbnew

import placement as PL

SRC, SES, OUT = sys.argv[1:4]
OX, OY = 100.0, 60.0


def mm(v):
    return pcbnew.FromMM(float(v))


board = pcbnew.LoadBoard(SRC)
nets = board.GetNetsByName()
keep = []


def import_ses(path):
    """Create tracks and vias from a Specctra session file (KiCad 7 scripting cannot import one)."""
    from sexp import parse, find, find_all
    t = parse(open(path).read())
    routes = find(t, 'routes')
    res = find(routes, 'resolution')
    unit = {'um': 1e-3, 'mm': 1.0, 'mil': 0.0254}[str(res[1])] / float(res[2])   # file units -> mm
    layer_id = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
    nseg = nvia = 0
    for net in find_all(find(routes, 'network_out'), 'net'):
        name = str(net[1])
        ni = nets['+3V3' if name == '+3V3_DVDD' else name]
        for wire in find_all(net, 'wire'):
            path_ = find(wire, 'path')
            layer = layer_id[str(path_[1])]
            width = float(path_[2]) * unit
            c = [float(v) * unit for v in path_[3:]]
            pts = [(c[i], -c[i + 1]) for i in range(0, len(c), 2)]
            for a, b in zip(pts, pts[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 0.01:      # the router's sub-micron joiners
                    continue
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1])))
                tr.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
                tr.SetWidth(mm(width))
                tr.SetLayer(layer)
                tr.SetNet(ni)
                board.Add(tr); keep.append(tr); nseg += 1
        for via in find_all(net, 'via'):
            ps = str(via[1])                      # e.g. Via[0-1]_600:300_um
            dia, drill = ps.split('_')[1].split(':')
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(mm(float(via[2]) * unit), mm(-float(via[3]) * unit)))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetWidth(mm(float(dia) / 1000.0))
            v.SetDrill(mm(float(drill) / 1000.0))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetNet(ni)
            board.Add(v); keep.append(v); nvia += 1
    return nseg, nvia


print('session import (segments, vias):', import_ses(SES))


def zone(netname, layer, pts, prio):
    z = pcbnew.ZONE(board)
    z.SetNet(nets[netname])
    z.SetLayer(layer)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.35))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for (x, y) in pts:
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    keep.append(z)


w, h, ax = PL.W, PL.H, PL.AGND_X
zone('GND', pcbnew.F_Cu, [(0, 0), (ax - 0.25, 0), (ax - 0.25, h), (0, h)], 0)
zone('AGND', pcbnew.F_Cu, [(ax + 0.25, 0), (w, 0), (w, h), (ax + 0.25, h)], 0)

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
board.BuildConnectivity()

tracks = [t for t in board.GetTracks()]
vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T]
length = sum(t.GetLength() for t in tracks if t.Type() != pcbnew.PCB_VIA_T)
print('track segments:', len(tracks) - len(vias), 'vias:', len(vias), 'copper length mm:', round(pcbnew.ToMM(length), 1))
conn = board.GetConnectivity()
print('unconnected (ratsnest) count:', conn.GetUnconnectedCount(False))

pcbnew.SaveBoard(OUT, board)
rpt = OUT.replace('.kicad_pcb', '_drc.txt')
pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
print('saved', OUT, 'and', rpt)
