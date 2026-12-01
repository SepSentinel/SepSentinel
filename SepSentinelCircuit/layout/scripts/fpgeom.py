"""Footprint geometry from .kicad_mod text (no pcbnew needed)."""
from sexp import parse, find, find_all
BASE = '/usr/share/kicad/footprints'


def load(lib, name):
    t = parse(open(f'{BASE}/{lib}.pretty/{name}.kicad_mod').read())
    pads = []
    for p in find_all(t, 'pad'):
        at = find(p, 'at'); sz = find(p, 'size')
        pads.append({'num': str(p[1]), 'type': str(p[2]), 'shape': str(p[3]),
                     'x': float(at[1]), 'y': float(at[2]), 'w': float(sz[1]), 'h': float(sz[2]),
                     'layers': [str(x) for x in find(p, 'layers')[1:]]})
    xs = []; ys = []
    for kind in ('fp_line', 'fp_rect', 'fp_poly', 'fp_circle', 'fp_arc'):
        for g in find_all(t, kind):
            if str(find(g, 'layer')[1]) != 'F.CrtYd':
                continue
            if kind == 'fp_circle':
                c = find(g, 'center'); e = find(g, 'end')
                rad = ((float(e[1]) - float(c[1])) ** 2 + (float(e[2]) - float(c[2])) ** 2) ** 0.5
                xs += [float(c[1]) - rad, float(c[1]) + rad]; ys += [float(c[2]) - rad, float(c[2]) + rad]
                continue
            for key in ('start', 'end', 'center', 'mid'):
                q = find(g, key)
                if q:
                    xs.append(float(q[1])); ys.append(float(q[2]))
            pts = find(g, 'pts')
            if pts:
                for q in find_all(pts, 'xy'):
                    xs.append(float(q[1])); ys.append(float(q[2]))
    cy = (min(xs), min(ys), max(xs), max(ys)) if xs else None
    zones = []
    for z in find_all(t, 'zone'):
        poly = find(find(z, 'polygon'), 'pts')
        pts = [(float(q[1]), float(q[2])) for q in find_all(poly, 'xy')]
        zones.append({'layers': [str(x) for x in (find(z, 'layers') or find(z, 'layer'))[1:]], 'pts': pts,
                      'keepout': [(str(k[0]), str(k[1])) for k in (find(z, 'keepout') or [])[1:]]})
    return {'pads': pads, 'courtyard': cy, 'zones': zones}


if __name__ == '__main__':
    import sys
    for spec in sys.argv[1:]:
        lib, name = spec.split(':')
        g = load(lib, name)
        print('==', spec, 'courtyard', g['courtyard'])
        for z in g['zones']:
            xs = [p[0] for p in z['pts']]; ys = [p[1] for p in z['pts']]
            print('   zone', z['layers'], 'LTRB', min(xs), min(ys), max(xs), max(ys), z['keepout'])
        if len(g['pads']) <= 26:
            for p in g['pads']:
                print('   pad', p['num'], p['x'], p['y'], p['w'], p['h'], p['type'], p['shape'])
        else:
            for p in g['pads']:
                print('   pad', p['num'], p['x'], p['y'], p['w'], p['h'], end=' |')
            print()
