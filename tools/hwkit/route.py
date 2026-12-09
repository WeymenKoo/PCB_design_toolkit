"""A small grid router for single tracks and for a coupled pair, on one layer, bends of 45 degrees only.

It works on the Copper bookkeeping of copper.py (top-view millimetres). Every piece it proposes is checked again
by Copper's exact geometry before it is added, so the grid only has to find the way.
Not a general autorouter: one net at a time, no layer changes, no rip-up.
"""
import math, heapq
import numpy as np
from . import copper as LL

RES = 0.1
DIRS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))


class Grid:
    def __init__(s, cu, net, w, layer, clr=0.22, free=(), block=()):
        """Blocked cells for a track of width w on `layer`. `free`: rectangles (own pads) where the track may start or end."""
        s.cu = cu; s.nx, s.ny = int(round(cu.W / RES)) + 1, int(round(cu.H / RES)) + 1
        B = np.zeros((s.nx, s.ny), bool); m = clr + w / 2
        xs = np.arange(s.nx) * RES; ys = np.arange(s.ny) * RES; XX, YY = np.meshgrid(xs, ys, indexing="ij")
        e = LL.EDGE + w / 2
        B |= (XX < e) | (XX > cu.W - e) | (YY < cu.ant + e) | (YY > cu.H - e)
        def box(r, mm):
            i0, i1 = max(0, int(math.ceil((r[0] - mm) / RES - 1e-9))), min(s.nx - 1, int(math.floor((r[2] + mm) / RES + 1e-9)))
            j0, j1 = max(0, int(math.ceil((r[1] - mm) / RES - 1e-9))), min(s.ny - 1, int(math.floor((r[3] + mm) / RES + 1e-9)))
            return i0, i1, j0, j1
        def rect(r, mm):
            i0, i1, j0, j1 = box(r, mm)
            if i0 <= i1 and j0 <= j1: B[i0:i1 + 1, j0:j1 + 1] = True
        def capsule(g, rad):
            i0, i1, j0, j1 = box((min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])), rad)
            if i0 > i1 or j0 > j1: return
            X, Y = XX[i0:i1 + 1, j0:j1 + 1], YY[i0:i1 + 1, j0:j1 + 1]; dx, dy = g[2] - g[0], g[3] - g[1]; L = dx * dx + dy * dy
            t = np.zeros_like(X) if L == 0 else np.clip(((X - g[0]) * dx + (Y - g[1]) * dy) / L, 0, 1)
            B[i0:i1 + 1, j0:j1 + 1] |= np.hypot(X - g[0] - t * dx, Y - g[1] - t * dy) < rad
        own = (lambda n: n in net) if isinstance(net, (set, tuple, frozenset)) else (lambda n: n == net)      # a pair passes both of its nets
        for p in cu.pads:
            if not own(p["net"]) and p["side"] in (layer, "*"): rect(p["r"], m)
        for t in cu.tracks:
            if not own(t["net"]) and t["layer"] == layer: capsule(t["seg"], t["w"] / 2 + m)
        for v in cu.vias:
            if not own(v["net"]): capsule((v["x"], v["y"], v["x"], v["y"]), LL.VIA_D / 2 + m)
        for x, y, r, side in cu.rounds:
            if side in (layer, "*"): capsule((x, y, x, y), r + m)
        for r in block: rect(r, 0.0)                      # lanes kept for a later net
        for r in free:
            i0, i1, j0, j1 = box(r, -0.02)
            if i0 <= i1 and j0 <= j1: B[i0:i1 + 1, j0:j1 + 1] = False
        s.B = B

    @staticmethod
    def cell(p): return int(round(p[0] / RES)), int(round(p[1] / RES))

    def astar(s, start, goals, d0=None, dgoal=None, minrun=3, turn=3.0, limit=600000):
        """start: cell; goals: set of cells. d0 / dgoal: forced first / last direction index. Returns the cell path or None."""
        B = s.B; gl = list(goals); gx = sum(g[0] for g in gl) / len(gl); gy = sum(g[1] for g in gl) / len(gl)
        def h(i, j):
            dx, dy = abs(i - gx), abs(j - gy); return max(dx, dy) + 0.4142 * min(dx, dy)
        st = (start[0], start[1], -1 if d0 is None else d0, minrun if d0 is None else 0)      # a forced first direction is held for minrun steps
        best = {st: 0.0}; prev = {}; pq = [(h(*start), 0.0, st)]; n = 0
        while pq:
            f, g, cur = heapq.heappop(pq)
            if g > best.get(cur, 1e18): continue
            i, j, d, run = cur
            if (i, j) in goals and (dgoal is None or d == dgoal):
                out = [cur]
                while out[-1] in prev: out.append(prev[out[-1]])
                return [(c[0], c[1]) for c in reversed(out)]
            n += 1
            if n > limit: return None
            for nd in (range(8) if d == -1 else ((d, (d + 1) % 8, (d - 1) % 8) if run >= minrun else (d,))):
                di, dj = DIRS[nd]; a, b = i + di, j + dj
                if not (0 <= a < s.nx and 0 <= b < s.ny) or B[a, b]: continue
                if di and dj and (B[i + di, j] or B[i, j + dj]): continue          # no corner cutting on a diagonal step
                ng = g + (1.4142 if di and dj else 1.0) + (turn if (d != -1 and nd != d) else 0.0)
                nxt = (a, b, nd, 1 if nd != d else min(run + 1, minrun))
                if ng < best.get(nxt, 1e18): best[nxt] = ng; prev[nxt] = cur; heapq.heappush(pq, (ng + h(a, b), ng, nxt))
        return None


def polyline(cells):
    """Cell path to corner points in mm."""
    pts = [cells[0]]
    for a, b, c in zip(cells, cells[1:], cells[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]): pts.append(b)
    pts.append(cells[-1])
    return [(round(i * RES, 4), round(j * RES, 4)) for i, j in pts]


def connect(cu, net, a_pad, b_pads, w, layer, why="", clr=0.22):
    """Route from pad a to the nearest of b_pads (dicts with x, y, r). Ends on the grid node nearest each pad centre. Returns length or None."""
    free = [a_pad["r"]] + [p["r"] for p in b_pads]
    for extra in (0.0, 0.05, 0.1):
        g = Grid(cu, net, w, layer, clr + extra, free)
        goals = {g.cell((p["x"], p["y"])) for p in b_pads}
        cells = g.astar(g.cell((a_pad["x"], a_pad["y"])), goals)
        if cells is None: continue
        pts = polyline(cells)
        if len(pts) < 2: return 0.0
        L = cu.path(pts, w, net, layer, why)
        if L is not None: return L
    return None


def offset(pts, d):
    """Parallel polyline at distance d to the left of travel (y down, so 'left' is as drawn on screen with the board seen from the top)."""
    out = []
    for k, p in enumerate(pts):
        ds = []
        if k > 0: ds.append((p[0] - pts[k - 1][0], p[1] - pts[k - 1][1]))
        if k < len(pts) - 1: ds.append((pts[k + 1][0] - p[0], pts[k + 1][1] - p[1]))
        ns = []
        for dx, dy in ds:
            L = math.hypot(dx, dy); ns.append((dy / L, -dx / L))
        if len(ns) == 1: out.append((p[0] + ns[0][0] * d, p[1] + ns[0][1] * d)); continue
        bx, by = ns[0][0] + ns[1][0], ns[0][1] + ns[1][1]; L = math.hypot(bx, by); c = (ns[0][0] * bx + ns[0][1] * by) / L      # miter
        out.append((p[0] + bx / L * d / c, p[1] + by / L * d / c))
    return out
