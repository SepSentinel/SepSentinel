"""Courtyard overlap / board-edge check for the placement table (no pcbnew)."""
import json, math, importlib
import fpgeom
import placement as PL
importlib.reload(PL)
FP_MAP = {
    'AD5941:QFN50P700X700X80-49N': 'Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.1x5.1mm',
    'MDBT50Q-1MV2:XCVR_MDBT50Q-1MV2': 'RF_Module:Raytac_MDBT50Q',
    'MAX30102EFD_T:XDCR_MAX30101EFD_': 'OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm',
}
comps = json.load(open('netlist.json'))['components']
cache = {}
def geom(fpname):
    if fpname not in cache:
        lib, name = fpname.split(':'); cache[fpname] = fpgeom.load(lib, name)
    return cache[fpname]
def rot(x, y, deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    return (x * c + y * s, -x * s + y * c)
def rect(ref):
    c = comps[ref]; g = geom(FP_MAP.get(c['footprint'], c['footprint']))
    x, y, r = PL.P[ref]
    cy = g['courtyard']
    if cy is None or cy[1] == cy[3]:
        pads = g['pads']; cy = (min(p['x'] - p['w'] / 2 for p in pads), min(p['y'] - p['h'] / 2 for p in pads), max(p['x'] + p['w'] / 2 for p in pads), max(p['y'] + p['h'] / 2 for p in pads))
    pts = [rot(px, py, r) for px in (cy[0], cy[2]) for py in (cy[1], cy[3])]
    return (x + min(p[0] for p in pts), y + min(p[1] for p in pts), x + max(p[0] for p in pts), y + max(p[1] for p in pts))
def pads_abs(ref):
    c = comps[ref]; g = geom(FP_MAP.get(c['footprint'], c['footprint']))
    x, y, r = PL.P[ref]
    out = {}
    for p in g['pads']:
        dx, dy = rot(p['x'], p['y'], r)
        out.setdefault(p['num'], []).append((round(x + dx, 3), round(y + dy, 3)))
    return out
if __name__ == '__main__':
    R = {ref: rect(ref) for ref in comps}
    refs = sorted(R)
    bad = 0
    for i, a in enumerate(refs):
        ra = R[a]
        if a not in ('J5',) and (ra[0] < 0.3 or ra[1] < 0.1 or ra[2] > PL.W - 0.1 or ra[3] > PL.H - 0.3):
            print('EDGE', a, [round(v, 2) for v in ra]); bad += 1
        for b in refs[i + 1:]:
            rb = R[b]
            ox = min(ra[2], rb[2]) - max(ra[0], rb[0]); oy = min(ra[3], rb[3]) - max(ra[1], rb[1])
            if ox > 0.01 and oy > 0.01:
                print('OVERLAP', a, b, 'dx', round(ox, 2), 'dy', round(oy, 2)); bad += 1
    print('issues:', bad)
