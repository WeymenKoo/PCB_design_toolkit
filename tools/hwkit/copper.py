"""Copper bookkeeping for the local-layout stage (decoupling stubs and ground vias), Glowstick V4.

Everything is in board millimetres seen from the TOP (x from the left edge, y from the antenna edge), for both faces.
Pads are treated as their bounding rectangles, which is conservative for round and rounded pads.
A track or via is only added after it clears every pad, track, via and hole by CLR; KiCad's DRC is still the judge.
"""
import math

EPS = 1e-6
CLR = 0.2 - EPS      # copper to copper of another net (project classes: Default 0.15, Power and Ground 0.2)
OWN = 0.2 - EPS      # via edge to any pad edge, own net included: no via in or touching a pad (house rule)
VIA_D, VIA_H = 0.45, 0.2          # JLCPCB floor, the only via size on the board
HOLE2HOLE = 0.5      # project rule min_hole_to_hole
EDGE = 0.3           # project rule min_copper_edge_clearance
WIDTHS = (0.5, 0.3, 0.2)          # power stub, narrow-pad stub, signal


def d_pt_rect(px, py, r):
    return math.hypot(max(r[0] - px, 0.0, px - r[2]), max(r[1] - py, 0.0, py - r[3]))


def d_pt_seg(px, py, s):
    ax, ay, bx, by = s; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _hits(s, r):
    """Liang-Barsky: does the segment touch the rectangle?"""
    ax, ay, bx, by = s; t0, t1 = 0.0, 1.0; dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - r[0]), (dx, r[2] - ax), (-dy, ay - r[1]), (dy, r[3] - ay)):
        if p == 0:
            if q < 0: return False
        else:
            t = q / p
            if p < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
            if t0 > t1: return False
    return True


def d_seg_rect(s, r):
    if _hits(s, r): return 0.0
    c = ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))
    return min(min(d_pt_rect(s[0], s[1], r), d_pt_rect(s[2], s[3], r)), min(d_pt_seg(x, y, s) for x, y in c))


def _ccw(a, b, c): return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def d_seg_seg(a, b):
    p1, p2, p3, p4 = a[:2], a[2:], b[:2], b[2:]
    if _ccw(p1, p2, p3) * _ccw(p1, p2, p4) < 0 and _ccw(p3, p4, p1) * _ccw(p3, p4, p2) < 0: return 0.0
    return min(d_pt_seg(*p1, b), d_pt_seg(*p2, b), d_pt_seg(*p3, a), d_pt_seg(*p4, a))


def width_for(*pads, want=0.5):
    lim = min(min(p["w"], p["h"]) for p in pads)
    return next((w for w in WIDTHS if w <= want + 1e-9 and w <= lim + 1e-9), WIDTHS[-1])


class Copper:
    def __init__(s, W, H, ant):
        s.W, s.H, s.ant = W, H, ant; s.pads, s.tracks, s.vias, s.rounds, s.nogo, s.log = [], [], [], [], [], []      # nogo: rectangles no via may enter (LED bodies)

    # ---- what is already there ---------------------------------------------------------------------------------------
    def set_pads(s, pads):
        """pads: dicts with ref, num, net, side ('F', 'B' or '*' for through-hole), x, y, w, h"""
        s.pads = [dict(p, r=(p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2)) for p in pads]

    def add_round(s, x, y, r, side="*"): s.rounds.append((x, y, r, side))    # mounting holes, fiducials

    # ---- checks ------------------------------------------------------------------------------------------------------
    def _inside(s, x, y, m):
        return m <= x <= s.W - m and s.ant + m <= y <= s.H - m

    def track_ok(s, seg, w, net, layer, clr=CLR):
        hw = w / 2
        if not (s._inside(seg[0], seg[1], EDGE + hw) and s._inside(seg[2], seg[3], EDGE + hw)): return False
        for p in s.pads:
            if p["net"] != net and p["side"] in (layer, "*") and d_seg_rect(seg, p["r"]) - hw < clr: return False
        for t in s.tracks:
            if t["net"] != net and t["layer"] == layer and d_seg_seg(seg, t["seg"]) - hw - t["w"] / 2 < clr: return False
        for v in s.vias:
            if v["net"] != net and d_pt_seg(v["x"], v["y"], seg) - hw - VIA_D / 2 < clr: return False
        for x, y, r, side in s.rounds:
            if side in (layer, "*") and d_pt_seg(x, y, seg) - hw - r < clr: return False
        return True

    def blocker(s, seg, w, net, layer, clr=CLR):
        """What stops this track piece (for the log)."""
        hw = w / 2
        for p in s.pads:
            if p["net"] != net and p["side"] in (layer, "*") and d_seg_rect(seg, p["r"]) - hw < clr: return "pad %s.%s (%s)" % (p["ref"], p["num"], p["net"])
        for t in s.tracks:
            if t["net"] != net and t["layer"] == layer and d_seg_seg(seg, t["seg"]) - hw - t["w"] / 2 < clr: return "track of %s (%s)" % (t["net"], t["why"])
        for v in s.vias:
            if v["net"] != net and d_pt_seg(v["x"], v["y"], seg) - hw - VIA_D / 2 < clr: return "via of %s (%s) at %.2f, %.2f" % (v["net"], v["why"], v["x"], v["y"])
        for x, y, r, side in s.rounds:
            if side in (layer, "*") and d_pt_seg(x, y, seg) - hw - r < clr: return "hole or fiducial at %.1f, %.1f" % (x, y)
        return "board edge or antenna strip"

    def via_ok(s, x, y, net):
        r = VIA_D / 2
        if not s._inside(x, y, EDGE + r): return False
        if any(d_pt_rect(x, y, b) < r for b in s.nogo): return False
        for p in s.pads:                                                  # a through via meets the pads of both faces
            if d_pt_rect(x, y, p["r"]) - r < (CLR if p["net"] != net else OWN): return False
        for t in s.tracks:
            if t["net"] != net and d_pt_seg(x, y, t["seg"]) - r - t["w"] / 2 < CLR: return False
        for v in s.vias:
            if math.hypot(x - v["x"], y - v["y"]) < VIA_H + HOLE2HOLE + 0.05: return False
            if v["net"] != net and math.hypot(x - v["x"], y - v["y"]) - VIA_D < CLR: return False
        for a, b, rr, side in s.rounds:
            if math.hypot(x - a, y - b) - r - rr < CLR: return False
        return True

    # ---- adding ------------------------------------------------------------------------------------------------------
    def path(s, pts, w, net, layer, why="", clr=CLR):
        """Add a polyline if every piece is clear. Returns its length, or None. clr: smaller only for the two tracks of a coupled pair."""
        segs = [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:]) if math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-6]
        if not all(s.track_ok(g, w, net, layer, clr) for g in segs): return None
        for g in segs: s.tracks.append(dict(seg=g, w=w, net=net, layer=layer, why=why))
        return sum(math.hypot(g[2] - g[0], g[3] - g[1]) for g in segs)

    def via(s, x, y, net, why=""):
        if not s.via_ok(x, y, net): return False
        s.vias.append(dict(x=x, y=y, net=net, why=why)); return True

    @staticmethod
    def doglegs(a, b):
        """Straight if aligned, else the two one-bend 45 degree routes between two points."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        if abs(dx) < 0.02 or abs(dy) < 0.02 or abs(abs(dx) - abs(dy)) < 0.02: return [[a, b]]
        m = min(abs(dx), abs(dy)); sx, sy = math.copysign(m, dx), math.copysign(m, dy)
        return [[a, (a[0] + sx, a[1] + sy), b], [a, (b[0] - sx, b[1] - sy), b]]

    def stub(s, a, b, w, net, layer, why="", out=None, body=None):
        """Shortest clear track from a to b: one 45 degree bend, or (out = unit vector pointing out of the host at b) leave the
        host pad straight outwards first and bend after that. None if nothing is clear."""
        routes = s.doglegs(a, b)
        if out:
            for d in (0.4, 0.6, 0.8, 1.0, 1.3):
                e = (b[0] + out[0] * d, b[1] + out[1] * d); routes += [r + [b] for r in s.doglegs(a, e)]
            routes = [r for r in routes if (r[-2][0] - b[0]) * out[0] + (r[-2][1] - b[1]) * out[1] > -0.02]      # never arrive from under the host
        if body:                                                          # only the last piece may enter the host's pad field
            routes = [r for r in routes if not any(_hits((u[0], u[1], v[0], v[1]), body) for u, v in zip(r[:-2], r[1:-1]))]
        routes.sort(key=lambda p: sum(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(p, p[1:])))
        for ww in [w] + [x for x in WIDTHS if x < w - 1e-9]:                  # narrower only if the full width does not clear the neighbours
            for pts in routes:
                L = s.path(pts, ww, net, layer, why)
                if L is not None: return L
        return None

    def ground_via(s, pad, centre, layer, net="GND", why="", reach=(0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0), first=()):
        """A via beside a pad (never in it): away from the part first, then to either side; joined by a straight track."""
        ux, uy = pad["x"] - centre[0], pad["y"] - centre[1]; n = math.hypot(ux, uy) or 1.0; ux, uy = round(ux / n), round(uy / n)
        w = width_for(pad)
        for k in reach:
            q = 0.7071
            for dx, dy in tuple(first) + ((ux, uy), (-uy, ux), (uy, -ux)) + (((q, q), (q, -q), (-q, q), (-q, -q)) if k >= 0.5 else ()):
                half = (pad["w"] / 2 if dx else pad["h"] / 2) if 0 in (dx, dy) else math.hypot(pad["w"], pad["h"]) / 2 - 0.2
                d = half + 0.2 + VIA_D / 2 + k; x, y = pad["x"] + dx * d, pad["y"] + dy * d
                if s.via_ok(x, y, net) and s.track_ok((pad["x"], pad["y"], x, y), w, net, layer):
                    s.via(x, y, net, why); s.path([(pad["x"], pad["y"]), (x, y)], w, net, layer, why); return (x, y)
        near = sorted((math.hypot(v["x"] - pad["x"], v["y"] - pad["y"]), v["x"], v["y"]) for v in s.vias if v["net"] == net)
        for d, x, y in near:                                              # no free spot: share the nearest via of the same net
            if d <= 3.0 and s.stub((pad["x"], pad["y"]), (x, y), min(w, 0.3), net, layer, why) is not None: return (x, y, "shared")
        return None

    # ---- corners: no right-angle or acute bends (owner, 2026-12-09: "make sure there is no 90 degree traces") --------------
    def _joints(s):
        """Points where exactly two track ends of one net meet on one layer, with the bend angle in degrees (180 = straight)."""
        ends = {}
        for i, t in enumerate(s.tracks):
            g = t["seg"]
            for k, (x, y) in enumerate(((g[0], g[1]), (g[2], g[3]))): ends.setdefault((t["net"], t["layer"], round(x, 3), round(y, 3)), []).append((i, k))
        out = []
        for (net, layer, x, y), lst in ends.items():
            if len(lst) != 2 or lst[0][0] == lst[1][0]: continue
            if any(q["net"] == net and q is not None and abs(d_pt_seg(x, y, q["seg"])) < 1e-6 and i not in (lst[0][0], lst[1][0]) for i, q in enumerate(s.tracks) if q["layer"] == layer): continue   # a third track passes through: a tee
            v = []
            for i, k in lst:
                g = s.tracks[i]["seg"]; o = (g[2], g[3]) if k == 0 else (g[0], g[1]); L = math.hypot(o[0] - x, o[1] - y); v.append(((o[0] - x) / L, (o[1] - y) / L, L))
            ang = math.degrees(math.acos(max(-1.0, min(1.0, v[0][0] * v[1][0] + v[0][1] * v[1][1]))))
            out.append(dict(net=net, layer=layer, x=x, y=y, a=lst[0], b=lst[1], va=v[0], vb=v[1], angle=ang))
        return out

    def sharp(s):
        """Bends sharper than 135 degrees. Two routes that meet at a via or inside a pad of their own net are a junction, not a bend."""
        at_pad = lambda j: any(p["net"] == j["net"] and p["side"] in (j["layer"], "*") and d_pt_rect(j["x"], j["y"], p["r"]) < 1e-6 for p in s.pads)
        return [j for j in s._joints() if 1.0 < j["angle"] < 134.0 and not any(math.hypot(v["x"] - j["x"], v["y"] - j["y"]) < 1e-3 for v in s.vias) and not (at_pad(j) and abs(j["angle"] - 90.0) > 1.0)]

    def chamfer_corners(s, sizes=(0.3, 0.2, 0.15, 0.1)):
        """Replace every right-angle bend by two 45 degree bends. Returns (fixed, left)."""
        fixed = 0
        for _ in range(3):
            todo = [j for j in s.sharp() if abs(j["angle"] - 90.0) < 1.0]
            if not todo: break
            for j in todo:
                ta, tb = s.tracks[j["a"][0]], s.tracks[j["b"][0]]; w = min(ta["w"], tb["w"])
                for c in sizes:
                    if j["va"][2] < c + 0.05 or j["vb"][2] < c + 0.05: continue
                    pa = (j["x"] + j["va"][0] * c, j["y"] + j["va"][1] * c); pb = (j["x"] + j["vb"][0] * c, j["y"] + j["vb"][1] * c)
                    if not s.track_ok((pa[0], pa[1], pb[0], pb[1]), w, j["net"], j["layer"]): continue
                    for t_, k, pt in ((ta, j["a"][1], pa), (tb, j["b"][1], pb)):
                        g = t_["seg"]; t_["seg"] = (pt[0], pt[1], g[2], g[3]) if k == 0 else (g[0], g[1], pt[0], pt[1])
                    s.tracks.append(dict(seg=(pa[0], pa[1], pb[0], pb[1]), w=w, net=j["net"], layer=j["layer"], why="chamfer")); fixed += 1; break
        return fixed, s.sharp()

    # ---- to KiCad ----------------------------------------------------------------------------------------------------
    def emit(s, board, nets, ox, oy):
        import pcbnew
        V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(ox + x), pcbnew.FromMM(oy + y))
        for t in s.tracks:
            k = pcbnew.PCB_TRACK(board); k.SetStart(V(t["seg"][0], t["seg"][1])); k.SetEnd(V(t["seg"][2], t["seg"][3])); k.SetWidth(pcbnew.FromMM(t["w"]))
            k.SetLayer(pcbnew.F_Cu if t["layer"] == "F" else pcbnew.B_Cu); k.SetNet(nets[t["net"]]); board.Add(k)
        for v in s.vias:
            k = pcbnew.PCB_VIA(board); k.SetPosition(V(v["x"], v["y"])); k.SetWidth(pcbnew.FromMM(VIA_D)); k.SetDrill(pcbnew.FromMM(VIA_H))
            k.SetViaType(pcbnew.VIATYPE_THROUGH); k.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); k.SetNet(nets[v["net"]]); board.Add(k)
