"""Board reader and house-style metrics for .kicad_pcb files (KiCad 7-10).

`metrics(board)` measures the things the owner's layout preferences talk about: part sizes, single-sided
assembly, test points on the bottom labelled with the net name, via and track size sets, routing angles.
`profile` (in check_pcb) pools these over the owner's own boards so checks compare against how the owner
actually lays out, not against a guess.
"""
import math, re, statistics
from collections import Counter
from . import sexpr as S

_SIZE = re.compile(r"_(\d{4,5})_\d{4}Metric")          # C_0402_1005Metric -> 0402
_IMP_RANK = {"01005": 0, "0201": 1, "0402": 2, "0603": 3, "0805": 4, "1206": 5, "1210": 6, "1812": 7, "2010": 8, "2512": 9}
POWER_NET = re.compile(r"^(/.*/)?(\+|-)?(V|VCC|VDD|VBUS|VBAT|VIN|VMOT|PVDD|\d+V\d*|\d+V)", re.I)
GND_NET = re.compile(r"^(/.*/)?(A|D|P|CHASSIS)?GND", re.I)


def _net(node):
    """Net name of a pad/segment/via: (net 3 "X") in KiCad <=9, (net "X") in KiCad 10, (net_name "X") in zones."""
    if S.val(node, "net_name"): return S.val(node, "net_name")
    n = S.kid(node, "net")
    if n is None: return ""
    return n[-1] if len(n) > 1 else ""                         # an id here is mapped through the net table by the caller


class Board:
    def __init__(self, path):
        self.path = path
        root = S.parse(open(path, encoding="utf-8").read())
        self.version = S.val(root, "version")
        self.copper = [l[1] for l in (S.kid(root, "layers") or [])[1:] if isinstance(l, list) and l[1].endswith(".Cu")]
        nets = {n[1]: n[2] for n in S.kids(root, "net") if len(n) > 2}; nets.setdefault("0", "")
        self.tracks, self.vias, self.arcs = [], [], 0
        for s in S.kids(root, "segment"):
            a, b = S.kid(s, "start"), S.kid(s, "end")
            net = _net(s); net = nets.get(net, net)
            self.tracks.append(dict(x1=float(a[1]), y1=float(a[2]), x2=float(b[1]), y2=float(b[2]),
                                    w=float(S.val(s, "width")), layer=S.val(s, "layer"), net=net))
        self.arcs = len(S.kids(root, "arc"))
        for v in S.kids(root, "via"):
            x, y, _ = S.at(v); net = _net(v)
            self.vias.append(dict(x=x, y=y, size=float(S.val(v, "size")), drill=float(S.val(v, "drill")), net=nets.get(net, net)))
        self.footprints = []
        for f in S.kids(root, "footprint"):
            x, y, a = S.at(f)
            props = {p[1]: p[2] for p in S.kids(f, "property") if len(p) > 2}
            ref = props.get("Reference") or next((t[2] for t in S.kids(f, "fp_text") if t[1] == "reference"), "?")
            pads = []
            for p in S.kids(f, "pad"):
                net = _net(p); pads.append(nets.get(net, net))
            texts = []                                     # silk texts carried by the footprint
            for t in S.kids(f, "property") + S.kids(f, "fp_text"):
                lay = S.val(t, "layer", "")
                if "SilkS" in lay and not S.flag(t, "hide"):
                    tx, ty, _ = S.at(t) or (0, 0, 0)
                    texts.append((t[2] if t[0] == "property" else t[2], lay, x + tx, y + ty))
            self.footprints.append(dict(lib=f[1], name=f[1].split(":")[-1], ref=ref, layer=S.val(f, "layer"),
                                        x=x, y=y, angle=a, pads=pads, dnp=S.flag(f, "dnp"), texts=texts))
        self.texts = []
        for t in S.kids(root, "gr_text"):
            x, y, _ = S.at(t); self.texts.append((t[1], S.val(t, "layer", ""), x, y))
        for f in self.footprints: self.texts += f["texts"]
        self.zones = [dict(net=nets.get(_net(z), _net(z)), layers=[l for l in ((S.kid(z, "layers") or [None])[1:] or [S.val(z, "layer")]) if l])
                      for z in S.kids(root, "zone") if not S.kid(S.kid(z, "attr") or [], "teardrop")]
        xs, ys = [], []
        for g in S.kids(root, "gr_line") + S.kids(root, "gr_rect") + S.kids(root, "gr_arc"):
            if S.val(g, "layer") == "Edge.Cuts":
                for k in ("start", "end", "mid"):
                    c = S.kid(g, k)
                    if c: xs.append(float(c[1])); ys.append(float(c[2]))
        self.size = (round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)) if xs else None


def is_testpoint(fp):
    return fp["ref"].upper().startswith("TP") or "testpoint" in fp["name"].lower().replace("_", "")


def tp_labelled(b, fp, radius=5.0):
    """A B.SilkS text equal to the test point's net name (hierarchy path stripped) within `radius` mm."""
    net = next((n for n in fp["pads"] if n), "")
    short = net.split("/")[-1].upper()
    silk = "B.SilkS" if fp["layer"] == "B.Cu" else "F.SilkS"
    return bool(short) and any(t[1] == silk and t[0].upper().strip("/") in (short, net.upper())
                               and math.hypot(t[2] - fp["x"], t[3] - fp["y"]) < radius for t in b.texts)


def passive_size(fp):
    if not re.match(r"^(R|C|L|FB)\d", fp["ref"].upper()): return None
    m = _SIZE.search(fp["name"])
    return m.group(1) if m else None


def _angle_class(t):
    dx, dy = t["x2"] - t["x1"], t["y2"] - t["y1"]
    if math.hypot(dx, dy) < 0.05: return "short"
    a = math.degrees(math.atan2(dy, dx)) % 90
    return "45/90" if min(a, abs(a - 45), 90 - a) < 0.5 else "any"


def metrics(b):
    """Numbers that describe how a board is laid out. Pure function of the Board."""
    parts = [f for f in b.footprints if not f["ref"].startswith("#")]
    tps = [f for f in parts if is_testpoint(f)]
    tp_bottom = [f for f in tps if f["layer"] == "B.Cu"]
    labelled = [f for f in tps if tp_labelled(b, f)]
    sizes = Counter(s for s in map(passive_size, parts) if s)
    hand = sum(1 for f in parts if passive_size(f) and "HandSolder" in f["name"])
    smt_bottom = [f for f in parts if f["layer"] == "B.Cu" and not is_testpoint(f)]
    vias = Counter((v["size"], v["drill"]) for v in b.vias)
    widths = Counter(round(t["w"], 3) for t in b.tracks)
    sig = Counter(round(t["w"], 3) for t in b.tracks if not POWER_NET.match(t["net"]) and not GND_NET.match(t["net"]))
    ang = Counter(_angle_class(t) for t in b.tracks)
    routed = ang["45/90"] + ang["any"]
    return dict(
        board=b.path.split("/")[-1], kicad=b.version, layers=len(b.copper), size_mm=b.size,
        parts=len(parts), passives=sum(sizes.values()), passive_sizes=dict(sizes.most_common()),
        smallest_passive=min(sizes, key=lambda s: _IMP_RANK.get(s, 99)) if sizes else None,
        handsolder_share=round(hand / max(1, sum(sizes.values())), 2),
        bottom_parts=len(smt_bottom), bottom_examples=[f["ref"] for f in smt_bottom[:8]],
        testpoints=len(tps), testpoints_bottom=len(tp_bottom), testpoints_labelled=len(labelled),
        testpoint_footprints=dict(Counter(f["name"] for f in tps).most_common(3)),
        vias=len(b.vias), via_sizes={f"{s}/{d}": n for (s, d), n in vias.most_common(5)},
        tracks=len(b.tracks), arcs=b.arcs, track_widths={str(w): n for w, n in widths.most_common(8)},
        signal_width=sig.most_common(1)[0][0] if sig else None,
        width_count=len(widths), top3_width_share=round(sum(n for _, n in widths.most_common(3)) / max(1, len(b.tracks)), 2),
        angle_45_90_share=round(ang["45/90"] / max(1, routed), 3),
        zones=len(b.zones), zone_nets=sorted({z["net"] for z in b.zones if z["net"]})[:8],
    )
