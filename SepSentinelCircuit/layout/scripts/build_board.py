"""Build the SepSentinel Rev B board (KiCad 7 file format) from the extracted netlist.

Usage: python3 build_board.py out/SepSentinelCircuit.kicad_pcb
"""
import json
import math
import os
import sys

import pcbnew

import placement as PL

OUT = sys.argv[1]
OX, OY = 100.0, 60.0   # where the board's top-left corner sits on the sheet
LIBDIR = '/usr/share/kicad/footprints'

# schematic footprint -> library footprint actually used (identical pad numbering and geometry)
FP_MAP = {
    'AD5941:QFN50P700X700X80-49N': 'Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.1x5.1mm',
    'MDBT50Q-1MV2:XCVR_MDBT50Q-1MV2': 'RF_Module:Raytac_MDBT50Q',
    'MAX30102EFD_T:XDCR_MAX30101EFD_': 'OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm',
}
PAD_RENAME = {'J5': {'S1': 'SH'}}   # KiCad 7 calls the USB-C shell pads S1; the schematic symbol (KiCad 10) says SH

POWER_NETS = ['+3V3', '+1V8', '+5V', '+BATT', 'VBUS', 'AVDD', 'GND', 'AGND']


def mm(v):
    return pcbnew.FromMM(float(v))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def main():
    comps = json.load(open(os.path.join(os.path.dirname(__file__), 'netlist.json')))['components']
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    bds = board.GetDesignSettings()
    bds.m_MinClearance = mm(0.15)
    bds.m_TrackMinWidth = mm(0.2)
    bds.m_ViasMinSize = mm(0.5)
    bds.m_MinThroughDrill = mm(0.3)
    bds.m_CopperEdgeClearance = mm(0.5)
    bds.m_HoleClearance = mm(0.25)
    bds.m_HoleToHoleMin = mm(0.25)
    bds.m_ViasMinAnnularWidth = mm(0.1)

    # nets
    netnames = sorted({p['net'] for c in comps.values() for p in c['pins'].values() if p['net']})
    nets = {}
    for n in netnames:
        ni = pcbnew.NETINFO_ITEM(board, n)
        board.Add(ni)
        nets[n] = ni

    missing = [r for r in comps if r not in PL.P]
    if missing:
        raise SystemExit(f'no placement for: {missing}')

    keep = []
    for ref in sorted(comps):
        c = comps[ref]
        fpname = FP_MAP.get(c['footprint'], c['footprint'])
        lib, name = fpname.split(':')
        fp = pcbnew.FootprintLoad(f'{LIBDIR}/{lib}.pretty', name)
        if fp is None:
            raise SystemExit(f'footprint not found: {fpname}')
        keep.append(fp)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        fp.SetPath(pcbnew.KIID_PATH('/' + c['uuid']))
        board.Add(fp)
        x, y, rot = PL.P[ref]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        if c['dnp']:
            dnp = getattr(pcbnew, 'FP_DNP', 0)
            fp.SetAttributes(fp.GetAttributes() | dnp | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
        rename = PAD_RENAME.get(ref, {})
        seen = set()
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in rename:
                num = rename[num]
                pad.SetNumber(num)
            if num == '':
                continue
            pin = c['pins'].get(num)
            if pin is None:
                # exposed-pad paste sub-pads etc. share a number that exists; anything else is reported
                print(f'note: {ref} pad {num} has no schematic pin')
                continue
            seen.add(num)
            if pin['net']:
                pad.SetNet(nets[pin['net']])
        lost = set(c['pins']) - seen
        if lost:
            raise SystemExit(f'{ref}: schematic pins without a pad: {sorted(lost)}')
        # keep reference text readable, hide value text on silk
        fp.Value().SetVisible(False)

    # board outline with rounded corners
    r = 1.0
    w, h = PL.W, PL.H

    def edge_line(x1, y1, x2, y2):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(x1, y1)); s.SetEnd(pt(x2, y2))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s); keep.append(s)

    def edge_arc(cx, cy, start_deg):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        a0 = math.radians(start_deg)
        a1 = math.radians(start_deg + 45)
        a2 = math.radians(start_deg + 90)
        s.SetArcGeometry(pt(cx + r * math.cos(a0), cy + r * math.sin(a0)),
                         pt(cx + r * math.cos(a1), cy + r * math.sin(a1)),
                         pt(cx + r * math.cos(a2), cy + r * math.sin(a2)))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s); keep.append(s)

    edge_line(r, 0, w - r, 0)
    edge_line(w, r, w, h - r)
    edge_line(w - r, h, r, h)
    edge_line(0, h - r, 0, r)
    edge_arc(r, r, 180)          # top-left
    edge_arc(w - r, r, 270)      # top-right
    edge_arc(w - r, h - r, 0)    # bottom-right
    edge_arc(r, h - r, 90)       # bottom-left

    # ---- net classes (in-memory, used for the Specctra export; the project file carries the same values) ----
    ns = bds.m_NetSettings
    dflt = ns.m_DefaultNetClass
    dflt.SetClearance(mm(0.15)); dflt.SetTrackWidth(mm(0.2)); dflt.SetViaDiameter(mm(0.6)); dflt.SetViaDrill(mm(0.3))
    power = pcbnew.NETCLASS('Power')
    power.SetClearance(mm(0.15)); power.SetTrackWidth(mm(0.3)); power.SetViaDiameter(mm(0.6)); power.SetViaDrill(mm(0.3))
    ns.m_NetClasses['Power'] = power
    keep.append(power)
    for n in POWER_NETS:
        nets[n].SetNetClass(power)

    # ---- silkscreen: hide crowded reference designators, place the rest by hand, add legends ----
    REF_POS = {            # ref: (x, y, angle) in board mm
        'U3': (45.2, 13.0, 0), 'U4': (2.3, 8.4, 90), 'U5': (19.3, 8.3, 0), 'U6': (29.9, 11.0, 0),
        'U7': (22.5, 17.0, 0), 'U1': (30.2, 25.0, 0), 'U2': (20.0, 29.5, 0), 'U8': (6.6, 25.6, 0),
        'U9': (46.5, 26.75, 0), 'D1': (23.4, 28.2, 0), 'J2': (52.8, 30.6, 0), 'J4': (15.2, 2.6, 90),
        'J5': (15.0, 35.6, 0), 'JP1': (52.8, 4.3, 0),
    }
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        r = fp.Reference()
        if ref in REF_POS:
            x, y, ang = REF_POS[ref]
            r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
            r.SetTextThickness(mm(0.12))
            r.SetKeepUpright(True)
            r.SetTextAngleDegrees(ang - PL.P[ref][2])   # stored angle is relative to the footprint
            r.SetPosition(pt(x, y))
        else:
            r.SetVisible(False)

    def silk(text, x, y, size=0.8, justify=pcbnew.GR_TEXT_H_ALIGN_LEFT, angle=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.12))
        t.SetHorizJustify(justify)
        t.SetPosition(pt(x, y))
        if angle:
            t.SetTextAngleDegrees(angle)
        board.Add(t); keep.append(t)
        return t

    C_, L_, R_ = pcbnew.GR_TEXT_H_ALIGN_CENTER, pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT
    for (label, x) in (('CLK', 17.8), ('DIO', 20.34), ('3V3', 22.88), ('GND', 25.42)):
        silk(label, x, 5.3, 0.8, C_)
    silk('+', 24.0, 32.9, 1.0, C_)
    silk('-', 26.54, 32.9, 1.0, C_)
    silk('J3 LiPo', 21.8, 35.4, 0.8, R_)
    silk('SepSentinel Rev B 2026-11-29', 29.0, 34.3, 0.8, L_)
    silk('J2 1:LAC 2:IL6 3:pH 4:RE 5:CE 6:AGND', 29.0, 35.6, 0.8, L_)
    silk('NO USB WHEN ELECTRODES ARE ON SKIN', 29.0, 36.9, 0.8, L_)
    silk('1-2 = RE+CE', 50.6, 6.9, 0.8, R_)
    silk('1', 50.9, 29.5, 0.8, C_)
    silk('6', 50.6, 15.6, 0.8, C_)

    # ---- ground planes on the bottom layer (top-layer pours are added after routing) ----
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
        board.Add(z); keep.append(z)
        return z

    # ---- antenna keep-out: no copper, tracks or vias beside or under the module antenna, out to the board edge ----
    ko = pcbnew.ZONE(board)
    ko.SetIsRuleArea(True)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    ko.SetLayerSet(ls)
    ko.SetDoNotAllowCopperPour(True); ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True)
    ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
    ko.SetZoneName('antenna keep-out')
    o = ko.Outline(); o.NewOutline()
    for (x, y) in ((-0.2, -0.2), (14.8, -0.2), (14.8, 0.7), (2.6, 0.7), (2.6, 4.6), (-0.2, 4.6)):   # L-shape: the strip left of and above the footprint's own keep-out
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(ko); keep.append(ko)

    ax = PL.AGND_X
    zone('GND', pcbnew.B_Cu, [(0, 0), (ax - 0.25, 0), (ax - 0.25, h), (0, h)], 0)
    zone('AGND', pcbnew.B_Cu, [(ax + 0.25, 0), (w, 0), (w, h), (ax + 0.25, h)], 0)

    # ---- hand-placed analog tracks, locked ----
    import preroutes
    layer_id = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
    for (net, layer, width, pts) in preroutes.TRACKS:
        for a, b in zip(pts, pts[1:]):
            tr = pcbnew.PCB_TRACK(board)
            tr.SetStart(pt(*a)); tr.SetEnd(pt(*b))
            tr.SetWidth(mm(width)); tr.SetLayer(layer_id[layer]); tr.SetNet(nets[net])
            tr.SetLocked(True)
            board.Add(tr); keep.append(tr)
    for (net, x, y) in preroutes.VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(x, y)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(nets[net]); v.SetLocked(True)
        board.Add(v); keep.append(v)

    pcbnew.SaveBoard(OUT, board)
    print('saved', OUT, 'footprints', len(board.GetFootprints()), 'nets', len(nets))
    dsn = OUT.replace('.kicad_pcb', '.dsn')
    ok = pcbnew.ExportSpecctraDSN(board, dsn)
    print('dsn export', ok, dsn)


main()
