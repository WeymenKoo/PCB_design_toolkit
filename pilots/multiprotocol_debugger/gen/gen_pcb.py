"""Build the MPD PCB (placement stage) with pcbnew 7. Geometry is computed from rules; nothing is hand-typed into the .kicad_pcb."""
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); KICAD = _os.path.join(HERE, "..", "hardware", "kicad"); BUILD = _os.path.join(HERE, "..", "build"); _os.makedirs(BUILD, exist_ok=True)
import pcbnew, json, math, sys, re, os
import design as D
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
VARIANT = sys.argv[1] if len(sys.argv) > 1 else "a"
OUT = sys.argv[2] if len(sys.argv) > 2 else _os.path.join(KICAD, f"MPD_place_{VARIANT}.kicad_pcb")
import geom
W, H = geom.W, geom.H
LIB = "/usr/share/kicad/footprints/"; PRJ = KICAD + "/"
NETS = json.load(open(_os.path.join(HERE, "netlist_expected.json"))); PINNET = {(r, p): n for n, pl in NETS.items() for r, p in pl}
GNDS = {"GND", "GND_TGT", "GND_CAN"}
RAILS = GNDS | {"VBUS", "+3V3", "+1V1", "HUB_3V3", "VTGT", "+3V3_TGT", "+5V_CAN", "VSEC_CAN", "VSEC_TGT", "VLIM_TGT"}
def dom(net):
    if net.startswith(("T_", "VTGT", "GND_TGT", "+3V3_TGT", "VSEC_TGT", "VLIM_TGT", "LIM_", "SEC2_", "LED_VTGT")): return "TGT"
    if net.startswith(("GND_CAN", "+5V_CAN", "VSEC_CAN", "SEC1_", "CAN_SHIELD", "LED_CAN_A")) or re.match(r"CAN[12]_(H|L|TM|TSW)$", net): return "CAN"
    return "USB"
_R = {"USB": [(0.6, 0.6, 29.6, 53.4), (29, 14.4, 91.6, 27.6)], "TGT": [(34.4, 32.4, 91.6, 53.4)], "CAN": [(34.4, 0.6, 119.4, 9.6), (96.4, 0.6, 119.4, 53.4)]}
REGION = {k: [(geom.X(a), b, geom.X(c), d) for a, b, c, d in v] for k, v in _R.items()}
GAPS = geom.GAPS
board = pcbnew.BOARD(); board.SetCopperLayerCount(4)
netobj = {}
for n in sorted(NETS):
    ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); netobj[n] = ni
FPS = {}
def load(ref):
    p = D.PARTS[ref]; lib, name = p["fp"].split(":")
    fp = pcbnew.FootprintLoad((PRJ if lib == "MPD" else LIB) + lib + ".pretty", name)
    assert fp, p["fp"]
    fp.SetReference(ref); fp.SetValue(p["value"][:24]); board.Add(fp)
    for pad in fp.Pads():
        n = PINNET.get((ref, pad.GetNumber()))
        if n: pad.SetNet(netobj[n])
    fp.Value().SetVisible(False)
    FPS[ref] = fp; return fp
for r in D.PARTS: load(r)
def bbox(fp, layer_pair=(pcbnew.F_CrtYd, pcbnew.B_CrtYd)):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in layer_pair and "TEXT" not in g.GetClass():
            b = g.GetBoundingBox(); xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
    if not xs:
        for p in fp.Pads():
            b = p.GetBoundingBox(); xs += [b.GetLeft() - MM(0.25), b.GetRight() + MM(0.25)]; ys += [b.GetTop() - MM(0.25), b.GetBottom() + MM(0.25)]
    if not xs: b = fp.GetBoundingBox(False, False); xs, ys = [b.GetLeft(), b.GetRight()], [b.GetTop(), b.GetBottom()]
    return (TOMM(min(xs)), TOMM(min(ys)), TOMM(max(xs)), TOMM(max(ys)))
def put(ref, x, y, rot=0):
    fp = FPS[ref]; fp.SetOrientationDegrees(rot); fp.SetPosition(V(x, y)); return fp
def put_center(ref, cx, cy, rot=0):
    """Place so that the courtyard centre lands on (cx, cy)."""
    fp = put(ref, cx, cy, rot); b = bbox(fp); put(ref, 2 * cx - (b[0] + b[2]) / 2, 2 * cy - (b[1] + b[3]) / 2, rot)
def put_edge(ref, rot, overhang, _unused=0, along=27.0):
    """Edge connector. rot 0 faces down (+y), 90 right, 180 up, 270 left. 'along' = centre coordinate along the edge."""
    fp = put(ref, 60, 27, rot); b = bbox(fp, (pcbnew.F_Fab, pcbnew.B_Fab)); p = fp.GetPosition(); px, py = TOMM(p.x), TOMM(p.y)
    if rot == 0: dx, dy = along - (b[0] + b[2]) / 2, (H + overhang) - b[3]
    elif rot == 180: dx, dy = along - (b[0] + b[2]) / 2, (0 - overhang) - b[1]
    elif rot == 90: dx, dy = (W + overhang) - b[2], along - (b[1] + b[3]) / 2
    else: dx, dy = (0 - overhang) - b[0], along - (b[1] + b[3]) / 2
    put(ref, px + dx, py + dy, rot)
W = 120.0                                    # anchors below are written for the 120 mm board ...
placed = set()
def A(ref, fn, *a):
    fn(ref, *a); placed.add(ref)
# ---------------- anchors (fixed by mechanics and by the isolation barriers)
A("J1", put_edge, 270, 0.5, 0)
A("J5", put_edge, 90, 6.45, 0); A("J8", put_edge, 180, 0.0, 0); A("J6", put_edge, 180, 0.3, 0); A("J9", put_edge, 0, 0.0, 0); A("J7", put_edge, 0, 0.3, 0)
for r, x, y in (("J5", 0, 27),): pass
def shift_along(ref, axis, val):
    fp = FPS[ref]; b = bbox(fp, (pcbnew.F_Fab, pcbnew.B_Fab)); p = fp.GetPosition()
    if axis == "x": fp.SetPosition(V(TOMM(p.x) + val - (b[0] + b[2]) / 2, TOMM(p.y)))
    else: fp.SetPosition(V(TOMM(p.x), TOMM(p.y) + val - (b[1] + b[3]) / 2))
shift_along("J1", "y", 27); shift_along("J5", "y", 27); shift_along("J8", "x", 103.1); shift_along("J6", "x", 114.9); shift_along("J9", "x", 103.1); shift_along("J7", "x", 114.9)
iso_x = {"a": (42, 56, 70), "b": (70, 56, 42), "c": (42, 56, 70), "d": (42, 56, 70), "e": (42, 56, 70), "f": (42, 56, 70)}[VARIANT]
for ref, x in zip(("U5", "U6", "U7"), iso_x): A(ref, put, x, 30, 270)
A("T2", put, 84, 30, 270); A("U8", put, 42, 12, 90); A("U9", put, 56, 12, 90); A("T1", put, 70, 12, 90)
A("U10", put_center, 70, 20.5, 0); A("U11", put_center, 84, 21.5, 180)
A("U21", put_center, 42, 21, 0); A("U22", put_center, 56, 21, 0)
hub_y = 27 if VARIANT != "c" else 27
A("U1", put_center, 13.5 if VARIANT != "c" else 14.5, hub_y, 90 if VARIANT != "c" else 270)
if VARIANT == "e":      # re-floorplan (decision 34): RP2040 at the gateway to the isolator strip, flash below it, LDO out of the gateway corner
    A("U2", put_center, 23.5, 24.5, 0); A("U3", put_center, 21.5, 34.5, 0); A("U4", put_center, 20.5, 12.5, 0); A("U12", put_center, 12.0, 38.0, 0)
else:
    A("U2", put_center, 21, 41, 0 if VARIANT != "c" else 90); A("U3", put_center, 9.0, 37.2, 90); A("U4", put_center, 20.5, 12.5, 0 if VARIANT != "c" else 90)
    A("U12", put_center, 25, 27, 0 if VARIANT != "b" else 180)
for ref, x in (("SW2", 10.5), ("SW3", 21.5), ("SW4", 81), ("SW5", 90.5)):
    A(ref, put_edge, 180, 1.55, 0); shift_along(ref, "x", x)
A("SW1", put_edge, 0, 1.55, 0); shift_along("SW1", "x", 86)
A("SW6", put_center, 5.2, 45.6, 0); A("SW7", put_center, 5.2, 9.5, 0)
A("J2", put_center, 39.8, 48.6, 90); A("J3", put_center, 50.5, 48.6, 90); A("J4", put_center, 66.5, 49.6, 90)
A("U13", put_center, 102, 17, 90); A("U14", put_center, 87, 41, 0)
A("U19", put_center, 42, 38.8, 0); A("U20", put_center, 56, 38.8, 0)
for i, (x, y) in enumerate(((3, 3), (2.8, 51.3), (100.5, 30.0), (63, 3.2))): A(f"H{i+1}", put, x, y)
for i, (x, y) in enumerate(((2.2, 14.5), (2.6, 36.6), (106.5, 27))): A(f"FID{i+1}", put, x, y)
# LED row along the bottom edge of the USB block, resistors placed by the auto-placer
LEDROW = [r for r, p in D.PARTS.items() if p["lib"] == "Device:LED" and all(dom(n) == "USB" for n in p["pins"].values())]
for i, r in enumerate(LEDROW): A(r, put_center, 8.5 + i * 3.0, 51.6, 90)
W = geom.W                                   # ... then everything right of the USB block moves by DX
if geom.DX:
    for _r in placed:
        _p = FPS[_r].GetPosition()
        if TOMM(_p.x) >= 29.5: FPS[_r].SetPosition(V(TOMM(_p.x) + geom.DX, TOMM(_p.y)))
if _os.environ.get("MPD_U2ROT"):             # turn the RP2040 so its debug GPIO side faces the gateway to the isolators
    _p = FPS["U2"].GetPosition(); _b = bbox(FPS["U2"]); put_center("U2", (_b[0] + _b[2]) / 2, (_b[1] + _b[3]) / 2, float(_os.environ["MPD_U2ROT"]))
if _os.environ.get("MPD_U12"):               # move the 3V3 LDO out of the mouth of the gateway to the isolator strip
    _x, _y = map(float, _os.environ["MPD_U12"].split(",")); put_center("U12", _x, _y, 0)
    for _o in sorted(placed - {"U12"}):
        ra, rb = bbox(FPS["U12"]), bbox(FPS[_o])
        if ra[0] < rb[2] and rb[0] < ra[2] and ra[1] < rb[3] and rb[1] < ra[3]: print("ANCHOR OVERLAP U12", _o)
# ---------------- collision helpers
# variant d = a with routing room: wider part spacing and an escape halo around the dense ICs (status plan step 1)
INFL = 0.45 if VARIANT == "d" else 0.25
HALO = {"U2": 1.4, "U4": 1.2, "U1": 1.0, "U12": 0.8} if VARIANT == "d" else {"U2": float(_os.environ.get("MPD_HALO_U2", "1.3"))} if VARIANT == "f" else {}    # f = a + escape room around the RP2040 only
def rect(ref):
    b = bbox(FPS[ref]); m = HALO.get(ref, INFL); return (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
def overlap(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def inside(b, d):
    pts = [(b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3]), ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)]
    return all(any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in REGION[d]) for x, y in pts)
def pdom(ref):
    ds = {dom(n) for n in D.PARTS[ref]["pins"].values() if n != "NC"}
    return ds.pop() if len(ds) == 1 else None
def padpos(ref):
    return {p.GetNumber(): (TOMM(p.GetPosition().x), TOMM(p.GetPosition().y)) for p in FPS[ref].Pads() if p.GetNumber()}
def netpads(net, only=None):
    out = []
    for r, pin in NETS[net]:
        if r in placed and (only is None or r in only):
            pp = padpos(r)
            if pin in pp: out.append(pp[pin])
    return out
BOTTOM = {r for r, p in D.PARTS.items() if r.startswith("TP")}
TH = ("J4", "J5", "J8", "J9")
top_rects = {r: rect(r) for r in placed}
_an = sorted(placed)
for i, a in enumerate(_an):
    for b2 in _an[i + 1:]:
        ra, rb = bbox(FPS[a]), bbox(FPS[b2])
        if ra[0] < rb[2] and rb[0] < ra[2] and ra[1] < rb[3] and rb[1] < ra[3]: print("ANCHOR OVERLAP", a, b2)
SMALLPOS = {}
# ---- "far" rule (MPD_FAR=1): parts that only need to be somewhere on a net (pull-ups, pull-downs, LED resistors, test
# points) are placed at the net's other end, not at the dense IC, so the IC keeps its escape room for the parts that
# must sit at the pin (decoupling, crystal and its caps, series terminations).
FAR = _os.environ.get("MPD_FAR", "0") == "1"
DENSE = {r for r, p in D.PARTS.items() if r.startswith("U") and len(p["pins"]) >= 40}
def is_far(ref):
    p = D.PARTS[ref]; nets = set(p["pins"].values()) - {"NC"}
    if ref.startswith("TP"): return True
    if p["lib"] != "Device:R": return False
    return bool(nets & RAILS) or any(n.startswith("LED_") for n in nets)
def netpads_far(net):
    out = []
    for r, pin in NETS[net]:
        if r in placed and r not in DENSE:
            pp = padpos(r)
            if pin in pp: out.append(pp[pin])
    return out or netpads(net)
slots_used = set()
def target(ref):
    p = D.PARTS[ref]; nets = [n for n in set(p["pins"].values()) if n != "NC"]
    sig = [n for n in nets if n not in RAILS]
    far = FAR and is_far(ref)
    if sig:
        pts = [q for n in sig for q in (netpads_far(n) if far else netpads(n))]
        if not pts:
            pts = [q for n in nets if n not in GNDS and n not in sig for q in netpads(n)]
            if pts: return pts[0]
            return None
        seed = pts[0]; best = []
        for n in sig:
            c = netpads_far(n) if far else netpads(n)
            if c: best.append(min(c, key=lambda q: (q[0] - seed[0]) ** 2 + (q[1] - seed[1]) ** 2))
        return (sum(q[0] for q in best) / len(best), sum(q[1] for q in best) / len(best))
    rail = [n for n in nets if n not in GNDS]
    if not rail:
        c = {"USB": (15, 33), "TGT": (60, 43), "CAN": (100, 46)}[dom(nets[0])]; return c
    cands = []
    for r, pin in NETS[rail[0]]:
        if r in placed and r != ref and len(D.PARTS[r]["pins"]) > 3 and D.PARTS[r]["sheet"] == p["sheet"]:
            pp = padpos(r)
            if pin in pp: cands.append(((r, pin) in slots_used, r, pin, pp[pin]))
    if not cands:
        c = netpads(rail[0]); return c[0] if c else None
    cands.sort(key=lambda c: c[0]); slots_used.add((cands[0][1], cands[0][2])); return cands[0][3]
def wirelen(ref):
    tot = 0; pp = padpos(ref)
    for pin, n in D.PARTS[ref]["pins"].items():
        if n == "NC" or n in GNDS or pin not in pp: continue
        c = [q for q in netpads(n) if True]
        c = [q for r2, pin2 in NETS[n] if r2 in placed and r2 != ref for q in [padpos(r2).get(pin2)] if q]
        if c: tot += min(abs(q[0] - pp[pin][0]) + abs(q[1] - pp[pin][1]) for q in c)
    return tot
def autoplace(ref, grid=0.5, rmax=26):
    t = target(ref)
    if t is None: return False
    d = pdom(ref); bottom = ref in BOTTOM; fp = FPS[ref]; fpname = D.PARTS[ref]["fp"]
    if bottom and not fp.IsFlipped(): fp.Flip(fp.GetPosition(), False)
    others = [v for k, v in top_rects.items() if (k in BOTTOM or k in TH) == bottom or k in TH] if True else []
    if bottom: others = [v for k, v in top_rects.items() if k in BOTTOM or k in TH or k.startswith(("H", "J2", "J3"))]
    else: others = [v for k, v in top_rects.items() if k not in BOTTOM]
    rots = (0, 90, 180, 270) if not bottom else (0,)
    best = None; g = 1.27 if bottom else grid
    tx, ty = round(t[0] / g) * g, round(t[1] / g) * g
    for ring in range(0, int(rmax / g)):
        if best and ring * g > best[0] + 1.5: break
        for ix in range(-ring, ring + 1):
            for iy in range(-ring, ring + 1):
                if max(abs(ix), abs(iy)) != ring: continue
                x, y = tx + ix * g, ty + iy * g
                if not (0.8 < x < W - 0.8 and 0.8 < y < H - 0.8): continue
                for rot in rots:
                    fp.SetOrientationDegrees(rot); fp.SetPosition(V(x, y)); b = rect(ref)
                    if d and not inside(b, d): continue
                    if any(b[0] < g2[2] and g2[0] < b[2] and b[1] < g2[3] and g2[1] < b[3] for g2 in others): continue
                    cost = math.hypot(x - t[0], y - t[1]) + 0.6 * wirelen(ref)
                    for (ox, oy, orot) in SMALLPOS.get(fpname, ()):
                        if abs(ox - x) < 7 and abs(oy - y) < 7 and (abs(ox - x) < 0.01 or abs(oy - y) < 0.01):
                            cost -= 0.5 if (orot - rot) % 180 == 0 else 0.2; break
                    if best is None or cost < best[0]: best = (cost, x, y, rot)
    if not best: return False
    fp.SetOrientationDegrees(best[3]); fp.SetPosition(V(best[1], best[2])); placed.add(ref); top_rects[ref] = rect(ref)
    SMALLPOS.setdefault(fpname, []).append((best[1], best[2], best[3])); return True
def prio(ref):
    p = D.PARTS[ref]; v = p["value"]
    if ref.startswith("Y"): return 0
    if p["lib"] == "Device:C" and v.startswith("100n"): return 1
    if p["lib"] == "Device:C": return 2
    if ref.startswith(("U", "Q", "D")): return 3
    if ref.startswith("TP"): return 9
    return 5
todo = sorted([r for r in D.PARTS if r not in placed], key=prio); fails = []
for _ in range(4):
    rest = []
    for r in todo:
        if not autoplace(r): rest.append(r)
    if len(rest) == len(todo): break
    todo = rest
if VARIANT == "d" and todo:                    # parts that found no slot with the wide spacing fall back to the normal one
    INFL = 0.25; HALO = {}
    for k in list(top_rects): top_rects[k] = rect(k)
    todo = [r for r in todo if not autoplace(r)]
fails = todo
# ---------------- outline, score, save
def seg(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
def arc(cx, cy, sx, sy, ang):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx, cy)); s.SetStart(V(sx, sy)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
R_ = 2.0
seg(R_, 0, W - R_, 0); seg(W, R_, W, H - R_); seg(W - R_, H, R_, H); seg(0, H - R_, 0, R_)
arc(R_, R_, 0, R_, 90); arc(W - R_, R_, W - R_, 0, 90); arc(W - R_, H - R_, W, H - R_, 90); arc(R_, H - R_, R_, H, 90)
hp = 0
for n, pl in NETS.items():
    if n in GNDS: continue
    pts = [q for r, pin in pl if r in placed for q in [padpos(r).get(pin)] if q]
    if len(pts) > 1: hp += (max(p[0] for p in pts) - min(p[0] for p in pts)) + (max(p[1] for p in pts) - min(p[1] for p in pts))
json.dump({"variant": VARIANT, "hpwl_mm": round(hp), "unplaced": fails, "placed": len(placed)}, open(_os.path.join(BUILD, f"place_{VARIANT}.json"), "w"))
print("variant", VARIANT, "placed", len(placed), "of", len(D.PARTS), "HPWL mm", round(hp), "unplaced", fails)
pcbnew.SaveBoard(OUT, board)
