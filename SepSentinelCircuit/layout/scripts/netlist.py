"""Extract a pin-level netlist from the flat KiCad 10 schematic (no KiCad needed)."""
import json
import sys
from collections import defaultdict

from sexp import parse, find, find_all, Sym

SCH = sys.argv[1]
OUT = sys.argv[2]


def key(x, y):
    return (round(float(x) * 100), round(float(y) * 100))


tree = parse(open(SCH).read())

# ---------- library symbols: pins per unit ----------
libpins = {}  # lib_id -> list of (unit, number, name, x, y, etype)
for ls in find_all(find(tree, 'lib_symbols'), 'symbol'):
    lib_id = ls[1]
    pins = []
    for sub in find_all(ls, 'symbol'):
        nm = sub[1]
        parts = nm.rsplit('_', 2)
        unit = int(parts[1])
        for p in find_all(sub, 'pin'):
            at = find(p, 'at')
            number = find(p, 'number')[1]
            name = find(p, 'name')[1]
            pins.append((unit, str(number), str(name), float(at[1]), float(at[2]), str(p[1])))
    libpins[lib_id] = pins

ROT = {0: (1, 0, 0, -1), 90: (0, -1, -1, 0), 180: (-1, 0, 0, 1), 270: (0, 1, 1, 0)}


def xform(px, py, rot, mirror):
    x1, y1, x2, y2 = ROT[rot]
    # mirror is applied in symbol space before rotation
    if mirror == 'x':
        py = -py
    elif mirror == 'y':
        px = -px
    return (x1 * px + y1 * py, x2 * px + y2 * py)


# ---------- union-find over points ----------
parent = {}


def fnd(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    ra, rb = fnd(a), fnd(b)
    if ra != rb:
        parent[ra] = rb


wires = []
for w in find_all(tree, 'wire'):
    pts = find_all(find(w, 'pts'), 'xy')
    a = key(pts[0][1], pts[0][2])
    b = key(pts[1][1], pts[1][2])
    wires.append((a, b))
    union(a, b)


def on_wire(p):
    """Return wires whose span contains p (inclusive)."""
    res = []
    for a, b in wires:
        if a[0] == b[0] == p[0] and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]):
            res.append((a, b))
        elif a[1] == b[1] == p[1] and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]):
            res.append((a, b))
        elif a[0] != b[0] and a[1] != b[1]:
            # diagonal wire
            cross = (p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])
            if cross == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]):
                res.append((a, b))
    return res


def attach(p):
    """Connect point p to any wire it touches (pins, labels, junctions)."""
    fnd(p)
    for a, b in on_wire(p):
        union(p, a)


junctions = [key(find(j, 'at')[1], find(j, 'at')[2]) for j in find_all(tree, 'junction')]
for j in junctions:
    attach(j)

noconn = set(key(find(n, 'at')[1], find(n, 'at')[2]) for n in find_all(tree, 'no_connect'))

labels = []  # (name, point, kind)
for kind in ('label', 'global_label', 'hierarchical_label'):
    for l in find_all(tree, kind):
        at = find(l, 'at')
        p = key(at[1], at[2])
        attach(p)
        labels.append((str(l[1]), p, kind))

# ---------- symbol instances ----------
comps = {}
power_pts = []  # (netname, point)
pin_pts = []  # (ref, number, name, point, etype)
for s in find_all(tree, 'symbol'):
    lib_id = find(s, 'lib_id')[1]
    at = find(s, 'at')
    sx, sy, rot = float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0
    m = find(s, 'mirror')
    mirror = str(m[1]) if m else None
    unit = int(find(s, 'unit')[1]) if find(s, 'unit') else 1
    props = {p[1]: p[2] for p in find_all(s, 'property')}
    ref = props.get('Reference', '?')
    uuid = find(s, 'uuid')[1]
    dnp = find(s, 'dnp')
    on_board = find(s, 'on_board')
    in_bom = find(s, 'in_bom')
    is_power = lib_id.startswith('power:') or ref.startswith('#')
    for (u, number, name, px, py, etype) in libpins[lib_id]:
        if u not in (0, unit):
            continue
        dx, dy = xform(px, py, rot, mirror)
        p = key(sx + dx, sy + dy)
        attach(p)
        if is_power:
            if 'PWR_FLAG' not in lib_id:
                power_pts.append((props.get('Value'), p))
        else:
            pin_pts.append((ref, number, name, p, etype))
    if not is_power:
        comps[ref] = {
            'ref': ref, 'value': props.get('Value', ''), 'footprint': props.get('Footprint', ''),
            'uuid': str(uuid), 'lib_id': str(lib_id),
            'dnp': bool(dnp and str(dnp[1]) == 'yes'),
            'on_board': not (on_board and str(on_board[1]) == 'no'),
            'pins': {},
        }

# pins that share a point are connected (pin-to-pin)
# (already unioned by identical keys)

# labels with the same text join; power symbols join by value
by_name = defaultdict(list)
for name, p, kind in labels:
    by_name[name].append(p)
for name, p in power_pts:
    by_name[name].append(p)
for name, pts in by_name.items():
    for q in pts[1:]:
        union(pts[0], q)

# strict check: wire endpoints landing mid-wire without junction (report only)
jset = set(junctions)
dangling = []
for a, b in wires:
    for e in (a, b):
        for (c, d) in on_wire(e):
            if e not in (c, d) and e not in jset:
                dangling.append(e)

# ---------- name the nets ----------
root_names = defaultdict(list)
for name, p in power_pts:
    root_names[fnd(p)].append((0, name))
for name, p, kind in labels:
    root_names[fnd(p)].append((1 if kind == 'global_label' else 2, name))

members = defaultdict(list)
for ref, number, name, p, etype in pin_pts:
    members[fnd(p)].append((ref, number))

netname = {}
conflicts = []
for root, mem in members.items():
    names = sorted(set(root_names.get(root, [])))
    uniq = sorted(set(n for _, n in names))
    if len(uniq) > 1:
        conflicts.append((uniq, mem))
    if names:
        netname[root] = names[0][1]
    elif len(mem) > 1:
        r, n = sorted(mem)[0]
        netname[root] = f"Net-({r}-Pad{n})"
    else:
        netname[root] = None  # single pin, unconnected

unconn = []
for ref, number, name, p, etype in pin_pts:
    root = fnd(p)
    nn = netname[root]
    if nn is not None and len(members[root]) == 1 and not root_names.get(root):
        nn = None
    # pins of electrical type no_connect (stacked DNC pins) never form a net
    if etype == 'no_connect':
        nn = None
    comps[ref]['pins'][number] = {'name': name, 'net': nn, 'type': etype, 'nc_flag': p in noconn}
    if nn is None:
        unconn.append((ref, number, name, p in noconn))

json.dump({'components': comps}, open(OUT, 'w'), indent=1, sort_keys=True)

npins = len(pin_pts)
print("components:", len(comps), "pins:", npins, "connected:", npins - len(unconn), "unconnected:", len(unconn))
print("unconnected without NC flag:", [(r, n, nm) for r, n, nm, f in unconn if not f])
print("NC flags not on an unconnected pin:", len(noconn) - sum(1 for r, n, nm, f in unconn if f))
print("label conflicts (two names on one net):", conflicts)
print("wire ends on wire interior without junction:", sorted(set(dangling)))
nets = defaultdict(list)
for ref, c in comps.items():
    for num, pin in c['pins'].items():
        if pin['net']:
            nets[pin['net']].append(f"{ref}.{num}")
print("nets:", len(nets))
for n in sorted(nets):
    print(f"  {n}: {' '.join(sorted(nets[n]))}")
single = [n for n, m in nets.items() if len(m) == 1]
print("single-pin named nets:", single)
