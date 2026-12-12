"""Trace a net on the routed board: path from a source pad to every other pad (length, narrowest width, vias).

Usage: python3 netgraph.py board.kicad_pcb NET SRCREF.PAD [NET SRCREF.PAD ...]
"""
import heapq
import sys

import pcbnew

OX, OY = 100.0, 60.0
board = pcbnew.LoadBoard(sys.argv[1])


def P(v):
    return (round(pcbnew.ToMM(v.x) - OX, 3), round(pcbnew.ToMM(v.y) - OY, 3))


def analyse(net, src):
    nodes = {}          # (x, y, layer) -> id
    adj = {}

    def nid(p, layer):
        k = (p[0], p[1], layer)
        if k not in nodes:
            nodes[k] = len(nodes); adj[nodes[k]] = []
        return nodes[k]

    def link(a, b, length, width, via=0):
        adj[a].append((b, length, width, via)); adj[b].append((a, length, width, via))

    segs = []
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = P(t.GetPosition())
            link(nid(p, 'F'), nid(p, 'B'), 0.0, 99, 1)
        else:
            a, b = P(t.GetStart()), P(t.GetEnd())
            L = 'F' if t.GetLayer() == pcbnew.F_Cu else 'B'
            segs.append((a, b, L, pcbnew.ToMM(t.GetWidth())))
    # split segments where another segment's endpoint (or a via) lands on their interior
    pts = {}
    for (a, b, L, w) in segs:
        pts.setdefault(L, set()).update([a, b])
    for k in list(nodes):
        pts.setdefault(k[2], set()).add((k[0], k[1]))
    for fp in board.GetFootprints():          # pad centres split the segments that run through them
        for pad in fp.Pads():
            if pad.GetNetname() == net:
                for L, lid in (('F', pcbnew.F_Cu), ('B', pcbnew.B_Cu)):
                    if pad.IsOnLayer(lid):
                        pts.setdefault(L, set()).add(P(pad.GetPosition()))
    for (a, b, L, w) in segs:
        on = [a, b]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln2 = dx * dx + dy * dy
        for q in pts[L]:
            if q in (a, b) or ln2 == 0:
                continue
            t = ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / ln2
            if 0 < t < 1:
                px, py = a[0] + t * dx, a[1] + t * dy
                if (px - q[0]) ** 2 + (py - q[1]) ** 2 < 0.03 ** 2:
                    on.append(q)
        on.sort(key=lambda q: (q[0] - a[0]) ** 2 + (q[1] - a[1]) ** 2)
        for p, q in zip(on, on[1:]):
            link(nid(p, L), nid(q, L), ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5, w)
    # pads: join every node that lies inside the pad
    pads = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() != net:
                continue
            name = f'{fp.GetReference()}.{pad.GetNumber()}'
            layers = [L for L, lid in (('F', pcbnew.F_Cu), ('B', pcbnew.B_Cu)) if pad.IsOnLayer(lid)]
            c = P(pad.GetPosition())
            pn = nid(c, 'pad:' + name)
            pads.setdefault(name, pn)
            for k, i in list(nodes.items()):
                if k[2] in layers and pad.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(k[0] + OX), pcbnew.FromMM(k[1] + OY))):
                    link(pn, i, 0.0, 99)
            if name in pads and pads[name] != pn:
                link(pads[name], pn, 0.0, 99)
    s = pads[src]
    best = {s: (0.0, 99, 0, 0.0)}
    pq = [(0.0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > best[u][0]:
            continue
        for (v, L, w, via) in adj[u]:
            nd = d + L
            if v not in best or nd < best[v][0]:
                # resistance: 1 oz copper, 0.5 mOhm per square
                best[v] = (nd, min(best[u][1], w), best[u][2] + via, best[u][3] + (0.5e-3 * L / w if w < 90 else 0) + via * 1e-3)
                heapq.heappush(pq, (nd, v))
    print(f'--- {net} from {src}: {len(segs)} segments')
    for name in sorted(pads, key=lambda n: -best.get(pads[n], (0,))[0]):
        if pads[name] in best:
            d, w, nv, r = best[pads[name]]
            print(f'  {name:9s} {d:6.1f} mm  min width {w:.2f}  vias {nv}  ~{r * 1000:5.0f} mOhm')
        else:
            print(f'  {name:9s} NOT REACHED by tracks')


args = sys.argv[2:]
for net, src in zip(args[0::2], args[1::2]):
    analyse(net, src)
