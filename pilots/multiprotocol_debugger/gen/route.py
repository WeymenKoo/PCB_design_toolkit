"""Grid router for scripted nets. 0.1 mm search grid, Manhattan moves, long runs pulled onto a 0.4 mm lattice so
parallel traces share one pitch. Clearance is enforced by construction through inflated ownership maps."""
import pcbnew, heapq, math
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
G = 0.1; LAT = 4; CLR = 0.15; HW = (0.075, 0.125, 0.2, 0.325)      # intruder half widths -> map index (last = diff-pair envelope)
VIA_D, VIA_H = 0.45, 0.2     # JLCPCB: 0.2 mm hole with >= 0.45 mm pad is the smallest via without extra cost (capabilities page, 2026-12)
class Router:
    def __init__(s, board, W, H, gaps, edge=0.6):
        s.b, s.nx, s.ny = board, int(round(W / G)) + 1, int(round(H / G)) + 1
        s.own = [[[[-1] * (s.nx * s.ny) for _ in range(2)] for _ in HW]][0]
        s.cu = [[-1] * (s.nx * s.ny) for _ in range(2)]
        s.nid = {}; s.names = {}; s.padcells = {}; s.tree = {}; s.vias = {}; s.fpc = {}; s.MARGIN = 70; s.planecu = {}
        for x1, y1, x2, y2 in gaps: s._rect(-2, x1, y1, x2, y2, (0, 1), 0.0, hard=True)
        for (x1, y1, x2, y2) in ((0, 0, W, edge), (0, H - edge, W, H), (0, 0, edge, H), (W - edge, 0, W, H)): s._rect(-2, x1, y1, x2, y2, (0, 1), 0.0, hard=True)
        for fp in board.GetFootprints():
            for p in fp.Pads():
                bb = p.GetBoundingBox(); r = (TOMM(bb.GetLeft()), TOMM(bb.GetTop()), TOMM(bb.GetRight()), TOMM(bb.GetBottom()))
                layers = [l for l, kl in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if p.IsOnLayer(kl)]
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    d = TOMM(p.GetDrillSize().x) / 2 + 0.15; c = p.GetPosition(); r = (TOMM(c.x) - d, TOMM(c.y) - d, TOMM(c.x) + d, TOMM(c.y) + d); layers = [0, 1]
                n = s.net(p.GetNetname()) if p.GetNetname() else -3
                s._rect(n, *r, layers, None)
                if n >= 0:
                    cells = [(l, i, j) for l in layers for i in range(int(math.ceil((r[0] + 0.05) / G)), int((r[2] - 0.05) / G) + 1) for j in range(int(math.ceil((r[1] + 0.05) / G)), int((r[3] - 0.05) / G) + 1)]
                    c = p.GetPosition(); ctr = (TOMM(c.x), TOMM(c.y))
                    if not cells: cells = [(l, int(round(ctr[0] / G)), int(round(ctr[1] / G))) for l in layers]
                    cells = [(l, i, j) for l, i, j in cells if 0 <= i < s.nx and 0 <= j < s.ny]
                    if not cells: continue
                    for l, i, j in cells: s.cu[l][j * s.nx + i] = n
                    s.padcells.setdefault(n, []).append((fp.GetReference() + "." + p.GetNumber(), cells, ctr))
                    fc = fp.GetPosition(); s.fpc[fp.GetReference()] = (TOMM(fc.x), TOMM(fc.y))
    def load_existing(s):
        """Mark tracks and vias already on the board (e.g. from an external router) so later passes route around them."""
        LY = {pcbnew.F_Cu: 0, pcbnew.B_Cu: 1}; nt = nv = 0
        for t in s.b.GetTracks():
            name = t.GetNetname()
            if not name: continue
            n = s.net(name)
            if t.GetClass() == "PCB_VIA":
                q = t.GetPosition(); i, j = int(round(TOMM(q.x) / G)), int(round(TOMM(q.y) / G)); nv += 1
                for l in (0, 1):
                    s._disc(n, i, j, l, TOMM(t.GetWidth()) / 2)
                    if 0 <= i < s.nx and 0 <= j < s.ny: s.cu[l][j * s.nx + i] = n; s.tree.setdefault(n, set()).add((l, i, j))
            elif t.GetLayer() in LY:
                a, b2 = t.GetStart(), t.GetEnd(); nt += 1
                s.tree.setdefault(n, set()).update(s._markline(n, LY[t.GetLayer()], (TOMM(a.x), TOMM(a.y)), (TOMM(b2.x), TOMM(b2.y)), TOMM(t.GetWidth())))
        return nt, nv
    def net(s, name):
        if name not in s.nid: s.nid[name] = len(s.nid); s.names[s.nid[name]] = name
        return s.nid[name]
    def _mark(s, n, i, j, l, k):
        if 0 <= i < s.nx and 0 <= j < s.ny:
            o = s.own[k][l]; q = j * s.nx + i; c = o[q]
            if c == -1: o[q] = n
            elif c != n: o[q] = -2
    def _rect(s, n, x1, y1, x2, y2, layers, extra, hard=False):
        for k, hw in enumerate(HW):
            m = 0.0 if hard else CLR + hw
            for l in layers:
                for i in range(int(math.ceil((x1 - m) / G - 1e-6)), int((x2 + m) / G + 1e-6) + 1):
                    for j in range(int(math.ceil((y1 - m) / G - 1e-6)), int((y2 + m) / G + 1e-6) + 1): s._mark(n, i, j, l, k)
    def _disc(s, n, i, j, l, rad_mm):
        for k, hw in enumerate(HW):
            r = int(math.ceil((rad_mm + CLR + hw) / G - 1e-6))
            for di in range(-r, r + 1):
                for dj in range(-r, r + 1):
                    if di * di + dj * dj <= r * r + 1: s._mark(n, i + di, j + dj, l, k)
    def ok(s, n, k, l, i, j):
        q = j * s.nx + i; o = s.own[k][l][q]
        return o == -1 or o == n or s.cu[l][q] == n
    def via_ok(s, n, k, i, j):
        r = int(math.ceil((VIA_D / 2 - HW[k]) / G - 1e-6))
        for l in (0, 1):
            for di in range(-r, r + 1):
                for dj in range(-r, r + 1):
                    ii, jj = i + di, j + dj
                    if not (0 <= ii < s.nx and 0 <= jj < s.ny) or not s.ok(n, k, l, ii, jj): return False
        return True
    def astar(s, n, k, src, dst, layers=(0,), bonus=None, margin=70, via_cost=60, allowed=None, okf=None, off=0):
        dst = set(dst)
        xs = [c[1] for c in src] + [c[1] for c in dst]; ys = [c[2] for c in src] + [c[2] for c in dst]
        lo_i, hi_i, lo_j, hi_j = max(0, min(xs) - margin), min(s.nx - 1, max(xs) + margin), max(0, min(ys) - margin), min(s.ny - 1, max(ys) + margin)
        dl = list(dst)[:: max(1, len(dst) // 12)]
        h = lambda i, j: min(abs(i - a) + abs(j - b) for _, a, b in dl)
        pq = [(h(c[1], c[2]), 0, c, -1) for c in src]; heapq.heapify(pq); best = {(c, -1): 0 for c in src}; prev = {}
        DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
        while pq:
            f, g, c, d = heapq.heappop(pq)
            if best.get((c, d), 1e18) < g: continue
            if c in dst:
                path = [c]; key = (c, d)
                while key in prev: key = prev[key]; path.append(key[0])
                return path[::-1]
            l, i, j = c
            for nd, (di, dj) in enumerate(DIRS):
                ii, jj = i + di, j + dj
                if not (lo_i <= ii <= hi_i and lo_j <= jj <= hi_j) or not (okf(l, ii, jj) if okf else s.ok(n, k, l, ii, jj)): continue
                if allowed is not None and (l, ii, jj) not in allowed: continue
                on = (jj % LAT == off) if dj == 0 else (ii % LAT == off)
                step = 1.0 if on else 2.6
                if bonus and (l, ii, jj) in bonus: step *= 0.35
                ng = g + step + (0 if d in (-1, nd) else 7)
                key = ((l, ii, jj), nd)
                if ng < best.get(key, 1e18):
                    best[key] = ng; prev[key] = (c, d); heapq.heappush(pq, (ng + h(ii, jj), ng, (l, ii, jj), nd))
            if len(layers) > 1 and i % LAT == 0 and j % LAT == 0:
                ol = 1 - l
                if ol in layers and s.via_ok(n, k, i, j):
                    ng = g + via_cost; key = ((ol, i, j), -1)
                    if ng < best.get(key, 1e18):
                        best[key] = ng; prev[key] = (c, d); heapq.heappush(pq, (ng + h(i, j), ng, (ol, i, j), -1))
        return None
    def route(s, name, width, layers=(0,), bonus_from=None, order=None):
        n = s.net(name); k = min(range(3), key=lambda q: abs(HW[q] - width / 2)); pads = list(s.padcells.get(n, []))
        if len(pads) < 2: return True, []
        tree = set(s.tree.get(n, [])); todo = pads[:]
        if not tree: first = todo.pop(0); tree = set(first[1])
        else: todo = [p for p in todo if not (set(p[1]) & tree)]
        bonus = None
        if bonus_from is not None:
            m = set(s.tree.get(s.net(bonus_from), [])); near = set(); ring = set()
            for (l, i, j) in m:
                for di in range(-LAT, LAT + 1):
                    for dj in range(-LAT, LAT + 1):
                        (ring if max(abs(di), abs(dj)) == LAT else near).add((l, i + di, j + dj))
            bonus = ring - near
        fails = []; segs = []
        while todo:
            tg = {c: p for p in todo for c in p[1]}
            path = None
            if bonus:
                allowed = set(bonus)
                for p in todo + [q for q in pads if set(q[1]) & tree]:
                    ci, cj = int(round(p[2][0] / G)), int(round(p[2][1] / G))
                    for l in layers:
                        for di in range(-14, 15):
                            for dj in range(-14, 15): allowed.add((l, ci + di, cj + dj))
                path = s.astar(n, k, list(tree), list(tg), layers, bonus, allowed=allowed, margin=s.MARGIN)
            if path is None: path = s.astar(n, k, list(tree), list(tg), layers, bonus, margin=s.MARGIN)
            if path is None: fails = [p[0] for p in todo]; break
            hit = tg[path[-1]]; todo.remove(hit); tree |= set(path) | set(hit[1]); segs.append(path)
            for (l, i, j) in path: s.cu[l][j * s.nx + i] = n
            for a, b in zip(path, path[1:]):
                if a[0] != b[0]:
                    for l in (0, 1): s._disc(n, a[1], a[2], l, VIA_D / 2)
            for (l, i, j) in path[::2] + [path[-1]]: s._disc(n, i, j, l, width / 2)
        s.tree[n] = tree; s.emit(n, name, width, segs)
        return not fails, fails
    def emit(s, n, name, width, paths):
        ni = s.b.FindNet(name); V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y)); LY = (pcbnew.F_Cu, pcbnew.B_Cu)
        k = min(range(len(HW)), key=lambda q: abs(HW[q] - width / 2))
        def track(l, a, b):
            if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6: return
            t = pcbnew.PCB_TRACK(s.b); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(MM(width)); t.SetLayer(LY[l]); t.SetNet(ni); s.b.Add(t)
        for path in paths:
            pts = [path[0]]
            for a, b, c in zip(path, path[1:], path[2:]):
                if a[0] != b[0] or b[0] != c[0] or (b[1] - a[1], b[2] - a[2]) != (c[1] - b[1], c[2] - b[2]): pts.append(b)
            pts.append(path[-1])
            runs = [[pts[0]]]
            for a, b in zip(pts, pts[1:]):
                if a[0] != b[0]:
                    v = pcbnew.PCB_VIA(s.b); v.SetPosition(V(a[1] * G, a[2] * G)); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_H)); v.SetNet(ni); v.SetLayerPair(*LY); s.b.Add(v)
                    runs.append([b])
                else: runs[-1].append(b)
            for run in runs:
                l = run[0][0]; P = [(c[1] * G, c[2] * G) for c in run]
                if len(P) < 2: continue
                out = [P[0]]
                for q in range(1, len(P) - 1):
                    a, b, c = P[q - 1], P[q], P[q + 1]
                    la, lc = abs(b[0] - a[0]) + abs(b[1] - a[1]), abs(c[0] - b[0]) + abs(c[1] - b[1]); done = False
                    for ch in (0.6, 0.4, 0.2):
                        if la >= 2 * ch + 1e-6 and lc >= 2 * ch + 1e-6:
                            ua = ((b[0] - a[0]) / la, (b[1] - a[1]) / la); uc = ((c[0] - b[0]) / lc, (c[1] - b[1]) / lc)
                            p1 = (b[0] - ua[0] * ch, b[1] - ua[1] * ch); p2 = (b[0] + uc[0] * ch, b[1] + uc[1] * ch)
                            good = all(s.ok(n, k, l, int(round((p1[0] + (p2[0] - p1[0]) * f) / G)), int(round((p1[1] + (p2[1] - p1[1]) * f) / G))) for f in (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875))
                            if good: out += [p1, p2]; done = True; break
                    if not done: out.append(b)
                out.append(P[-1])
                for a, b in zip(out, out[1:]): track(l, a, b)

    # ---------------- differential pair: one centre line, two offset tracks at lattice pitch
    def _markline(s, n, l, a, b, width):
        d = max(abs(b[0] - a[0]), abs(b[1] - a[1])); m = max(1, int(round(d / G))); cells = []
        for q in range(m + 1):
            i, j = int(round((a[0] + (b[0] - a[0]) * q / m) / G)), int(round((a[1] + (b[1] - a[1]) * q / m) / G))
            if 0 <= i < s.nx and 0 <= j < s.ny: s.cu[l][j * s.nx + i] = n; cells.append((l, i, j))
        for (ll, i, j) in cells[::2] + cells[-1:]: s._disc(n, i, j, ll, width / 2)
        return cells
    def pair(s, pname, nname, width=0.25, l=0):
        a, b = s.net(pname), s.net(nname); PP, NP = s.padcells[a], s.padcells[b]
        combos = sorted(((math.hypot(p[2][0] - q[2][0], p[2][1] - q[2][1]), p, q) for p in PP for q in NP if p[1][0][0] == l or len({c[0] for c in p[1]}) > 1), key=lambda t: t[0])
        endA = combos[0]; mA = ((endA[1][2][0] + endA[2][2][0]) / 2, (endA[1][2][1] + endA[2][2][1]) / 2)
        far = [c for c in combos if c[1] is not endA[1] and c[2] is not endA[2] and c[0] < 4.0]
        if not far: return False
        endB = max(far, key=lambda c: math.hypot((c[1][2][0] + c[2][2][0]) / 2 - mA[0], (c[1][2][1] + c[2][2][1]) / 2 - mA[1]) - 3 * c[0])
        okf = lambda ll, i, j: (s.own[3][ll][j * s.nx + i] in (-1, a, b)) or (s.cu[ll][j * s.nx + i] in (a, b))
        def start(end):
            p, q = end[1], end[2]; m = ((p[2][0] + q[2][0]) / 2, (p[2][1] + q[2][1]) / 2)
            fc = s.fpc[p[0].split(".")[0]]; fq = s.fpc[q[0].split(".")[0]]; c = ((fc[0] + fq[0]) / 2, (fc[1] + fq[1]) / 2)
            vx, vy = m[0] - c[0], m[1] - c[1]
            px, py = q[2][0] - p[2][0], q[2][1] - p[2][1]           # outward = perpendicular to the pad pair, away from the part
            if abs(px) > abs(py): d = (0, 1 if vy >= 0 else -1)
            else: d = (1 if vx >= 0 else -1, 0)
            for st in range(3, 45):
                i, j = int(round((m[0] + d[0] * st * G) / G)), int(round((m[1] + d[1] * st * G) / G))
                if 0 <= i < s.nx and 0 <= j < s.ny and okf(l, i, j) and all(okf(l, i + d[0] * e, j + d[1] * e) for e in (1, 2)): return (l, i, j)
            return None
        S, T = start(endA), start(endB)
        if S is None or T is None: return False
        path = s.astar(a, 3, [S], [T], (l,), okf=okf, off=2, margin=90)
        if path is None: return False
        pts = [path[0]]
        for x, y, z in zip(path, path[1:], path[2:]):
            if (y[1] - x[1], y[2] - x[2]) != (z[1] - y[1], z[2] - y[2]): pts.append(y)
        pts.append(path[-1]); P = [(c[1] * G, c[2] * G) for c in pts]
        if len(P) < 2: return False
        def unit(u, v):
            d = math.hypot(v[0] - u[0], v[1] - u[1]); return ((v[0] - u[0]) / d, (v[1] - u[1]) / d)
        nl = lambda d: (-d[1], d[0])
        def side_of(pt, at, d): return 1 if (pt[0] - at[0]) * nl(d)[0] + (pt[1] - at[1]) * nl(d)[1] >= 0 else -1
        d0, d1 = unit(P[0], P[1]), unit(P[-2], P[-1])
        sP = side_of(endA[1][2], P[0], d0)
        if side_of(endB[1][2], P[-1], d1) != sP: return False
        V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y)); LY = (pcbnew.F_Cu, pcbnew.B_Cu); H2 = 0.2; CH = 0.5; T22 = H2 * math.tan(math.radians(22.5))
        for sd, name, n in ((sP, pname, a), (-sP, nname, b)):
            ni = s.b.FindNet(name); out = []
            for q in range(len(P)):
                if q == 0: nn = nl(d0); out.append((P[0][0] + sd * H2 * nn[0], P[0][1] + sd * H2 * nn[1]))
                elif q == len(P) - 1: nn = nl(d1); out.append((P[-1][0] + sd * H2 * nn[0], P[-1][1] + sd * H2 * nn[1]))
                else:
                    u1, u2 = unit(P[q - 1], P[q]), unit(P[q], P[q + 1]); n1, n2 = nl(u1), nl(u2)
                    v = (P[q][0] + sd * H2 * (n1[0] + n2[0]), P[q][1] + sd * H2 * (n1[1] + n2[1]))
                    turn = u1[0] * u2[1] - u1[1] * u2[0]                      # >0: turning towards +normal side
                    inner = (turn > 0) == (sd > 0)
                    la = math.hypot(P[q][0] - P[q - 1][0], P[q][1] - P[q - 1][1]); lc = math.hypot(P[q + 1][0] - P[q][0], P[q + 1][1] - P[q][1])
                    if min(la, lc) >= 2 * CH + 0.5:
                        c = CH - T22 if inner else CH + T22
                        out += [(v[0] - u1[0] * c, v[1] - u1[1] * c), (v[0] + u2[0] * c, v[1] + u2[1] * c)]
                    else: out.append(v)
            tree = s.tree.setdefault(n, set())
            for x, y in zip(out, out[1:]):
                t = pcbnew.PCB_TRACK(s.b); t.SetStart(V(*x)); t.SetEnd(V(*y)); t.SetWidth(MM(width)); t.SetLayer(LY[l]); t.SetNet(ni); s.b.Add(t)
                tree |= set(s._markline(n, l, x, y, width))
        return True
    # ---------------- plane fan-out: one short stub and a via on a lattice node per SMD pad
    def fanout(s, name, width=0.25, reach=22, only=None):
        n = s.net(name); k = 1; ni = s.b.FindNet(name); vias = s.vias.setdefault(n, []); fails = []; pc = s.planecu.setdefault(n, set())
        V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y)); LY = (pcbnew.F_Cu, pcbnew.B_Cu)
        allpad = [(c[1], c[2]) for p in s.padcells.get(n, []) for c in p[1]]
        padset = set(allpad)
        for label, cells, ctr in s.padcells.get(n, []):
            if len({c[0] for c in cells}) > 1 or (only is not None and label not in only): continue
            l = cells[0][0]; ci, cj = int(round(ctr[0] / G)), int(round(ctr[1] / G)); cand = []
            for di in range(-reach, reach + 1):
                for dj in range(-reach, reach + 1):
                    i, j = ci + di, cj + dj
                    if i % LAT or j % LAT or not (4 <= i < s.nx - 4 and 4 <= j < s.ny - 4): continue
                    if any((i + a, j + b2) in padset for a in (-4, -2, 0, 2, 4) for b2 in (-4, -2, 0, 2, 4)): continue
                    if (i, j) in vias or s.via_ok(n, k, i, j): cand.append((l, i, j))
            if not cand: fails.append((label, cells)); continue
            path = s.astar(n, k, cells, cand, (l,), margin=reach + 6)
            if path is None: fails.append((label, cells)); continue
            e = path[-1]
            if (e[1], e[2]) not in vias:
                v = pcbnew.PCB_VIA(s.b); v.SetPosition(V(e[1] * G, e[2] * G)); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_H)); v.SetNet(ni); v.SetLayerPair(*LY); s.b.Add(v)
                vias.append((e[1], e[2]))
                for ll in (0, 1):
                    s._disc(n, e[1], e[2], ll, VIA_D / 2); s.cu[ll][e[2] * s.nx + e[1]] = n; pc.add((ll, e[1], e[2]))
            for (ll, i, j) in path: s.cu[ll][j * s.nx + i] = n; pc.add((ll, i, j))
            for (ll, i, j) in path[::2] + [path[-1]]: s._disc(n, i, j, ll, width / 2)
            s.emit(n, name, width, [path])
        # fallback: join a pad that found no via site to copper of the same net that already reaches the plane
        left = []
        for label, cells in fails:
            path = s.astar(n, k, cells, list(pc), (0, 1), margin=120) if pc else None
            if path is None: left.append(label); continue
            for a, b2 in zip(path, path[1:]):
                if a[0] != b2[0]:
                    for ll in (0, 1): s._disc(n, a[1], a[2], ll, VIA_D / 2)
            for (ll, i, j) in path: s.cu[ll][j * s.nx + i] = n; pc.add((ll, i, j))
            for (ll, i, j) in path[::2] + [path[-1]]: s._disc(n, i, j, ll, width / 2)
            s.emit(n, name, width, [path])
        fails = left
        return fails
