"""Schematic drafter: blocks place parts and state intent; the drafter wires them the way a person would.

A block recipe (hwkit/blocks/*.py) places parts on a 100 mil grid and gives every pin a net. The drafter then
  - puts a power port on every rail pin (ground down, supplies up), never a label,
  - routes every signal net with orthogonal wires (no diagonals, no four-way junctions, junction dots on tees),
  - adds no-connect flags, hierarchical ports and sheet symbols,
and writes KiCad 7 format files that KiCad 7 to 10 open. Connectivity is never by one label per pin.
The drawn result is checked afterwards against the intended netlist (hwkit.parity) and docs/STANDARD.md (check-sch).

Coordinates in recipes are in grid units g = 2.54 mm (100 mil). Internally a cell is 1.27 mm.
"""
import heapq, math, os, uuid
from collections import defaultdict
from . import kisym as K

CELL = 1.27
NC = "NC"
PAPER = {"A4": (297.0, 210.0), "A3": (420.0, 297.0)}
DIRS = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}
NAME = {v: k for k, v in DIRS.items()}
OPP = {"E": "W", "W": "E", "N": "S", "S": "N"}
WORD = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}
EFF = "(effects (font (size 1.27 1.27))"
HIDDEN = ("Footprint", "Datasheet", "LCSC", "MPN", "Manufacturer", "Source")


def _xf(px, py, rot, mirror=None):
    """Library coordinates (y up) to a sheet offset (y down). Same convention hwkit.sch reads back."""
    x, y = px, -py
    a = math.radians(rot); c, s = round(math.cos(a)), round(math.sin(a))
    x, y = x * c + y * s, -x * s + y * c
    if mirror == "x": y = -y
    if mirror == "y": x = -x
    return x, y


def _c(v): return int(round(v / CELL))


class Pin:
    def __init__(s, part, d):
        s.part, s.number, s.name, s.type = part, d["number"], d["name"], d["type"]
        ox, oy = _xf(d["x"], d["y"], part.rot, part.mirror)
        s.c = (_c(part.x + ox), _c(part.y + oy))
        a = math.radians(d["ang"]); vx, vy = _xf(-math.cos(a), -math.sin(a), part.rot, part.mirror)
        s.out = (int(round(vx)), int(round(vy))); s.length = _c(d["length"])
        s.net = None; s.handled = False; s.labelled = False

    @property
    def g(s): return (s.c[0] / 2, s.c[1] / 2)
    def go(s, dx=0, dy=0): return (s.c[0] / 2 + dx, s.c[1] / 2 + dy)
    def __repr__(s): return f"{s.part.ref}.{s.number}({s.name})"


class Part:
    def __init__(s, sheet, ref, lib, value, fp, x, y, rot, mirror, props, dnp):
        s.sheet, s.ref, s.lib, s.value, s.fp, s.x, s.y, s.rot, s.mirror, s.props, s.dnp = sheet, ref, lib, value, fp, x, y, rot, mirror, props, dnp
        s.sym = K.libsym(lib); s.pins = [Pin(s, d) for d in K.pins(s.sym)]; s.near = None
        x0, y0, x1, y1 = K.body_box(s.sym)
        cs = [_xf(a, b, rot, mirror) for a in (x0, x1) for b in (y0, y1)]
        s.box = (x + min(c[0] for c in cs), y + min(c[1] for c in cs), x + max(c[0] for c in cs), y + max(c[1] for c in cs))

    def p(s, key):
        key = str(key)
        m = [p for p in s.pins if p.number == key] or [p for p in s.pins if p.name == key] or [p for p in s.pins if p.name.split("/")[0] == key]
        if not m: raise KeyError(f"{s.ref} ({s.lib}) has no pin {key}")
        return m[0]
    __getitem__ = p

    def assign(s, pins):
        want = {str(k): v for k, v in pins.items()}; used = set()
        for p in s.pins:
            if p.number in want: p.net = want[p.number]; used.add(p.number)
        for p in s.pins:
            if p.net is None and p.name in want: p.net = want[p.name]; used.add(p.name)
        miss = [repr(p) for p in s.pins if p.net is None]; extra = [k for k in want if k not in used]
        if miss or extra: raise ValueError(f"{s.ref} {s.lib}: unassigned pins {miss}, unknown keys {extra}")


class SheetSym:
    """A child sheet drawn on the parent, with its ports as pins."""
    def __init__(s, child, x, y, w, h, pins):
        s.child, s.x, s.y, s.w, s.h = child, x, y, w, h; s.pins = []; s.ref = child.name; s.box = (x, y, x + w, y + h)
        for name, shape, side, row in pins:
            p = Pin.__new__(Pin); p.part, p.number, p.name, p.type, p.shape = s, name, name, shape, shape
            px = x if side == "left" else x + w
            p.c = (_c(px), _c(y + row * 2.54)); p.out = (-1, 0) if side == "left" else (1, 0); p.length = 0
            p.net = name; p.handled = False; p.labelled = False; s.pins.append(p)


class Sheet:
    def __init__(s, design, number, name, paper="A4", title=None):
        s.d, s.number, s.name, s.paper, s.title = design, number, name, paper, title or name
        s.file = "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_") + ".kicad_sch"
        s.uuid = design.uid("sheet", name); s.parts, s.syms, s.powers = [], [], []
        s.edges = defaultdict(set)          # net -> unit edges {frozenset(cell, cell)}
        s.labels, s.ports, s.texts, s.ncs, s.junctions, s.notes = [], [], [], [], [], []
        s._n = defaultdict(int); s.hard = set(); s.soft = set(); s.unrouted = []; s.island = set(); s._inner = []
        s.frames, s.boxes, s._pending = [], [], []         # block frames, note boxes, labels whose stub is sized at finish()

    # ----------------------------------------------------------------- placing
    def _pt(s, at):
        if isinstance(at, Pin): return at.c
        return (int(round(at[0] * 2)), int(round(at[1] * 2)))

    def ref(s, prefix):
        s._n[prefix] += 1; return f"{prefix}{s.number * 100 + s._n[prefix]}"

    def part(s, prefix, lib, value, fp="", at=(0, 0), pins=None, rot=0, mirror=None, dnp=False, ref=None, near=None, **props):
        cx, cy = s._pt(at)
        p = Part(s, ref or s.ref(prefix), lib, value, fp, cx * CELL, cy * CELL, rot, mirror, props, dnp)
        p.assign(pins or {}); p.near = near; s.parts.append(p); return p

    def two(s, prefix, lib, value, n1, n2, at, dir="down", fp="", **kw):
        """Two-pin part with pin 1 at `at` and pin 2 in direction `dir`."""
        want = WORD[dir]; cx, cy = s._pt(at); d = K.pins(K.libsym(lib))
        p1 = next(p for p in d if p["number"] == "1"); p2 = next(p for p in d if p["number"] == "2")
        for rot in (0, 90, 180, 270):
            a = _xf(p1["x"], p1["y"], rot); b = _xf(p2["x"], p2["y"], rot)
            v = (b[0] - a[0], b[1] - a[1]); n = math.hypot(*v)
            if (round(v[0] / n), round(v[1] / n)) == want:
                part = Part(s, kw.pop("ref", None) or s.ref(prefix), lib, value, fp, cx * CELL - a[0], cy * CELL - a[1], rot, None, {}, kw.pop("dnp", False))
                part.near = kw.pop("near", None); part.props = kw
                part.assign({"1": n1, "2": n2}); s.parts.append(part); return part
        raise ValueError(lib)

    def R(s, value, n1, n2, at, dir="down", fp="Resistor_SMD:R_0402_1005Metric", **kw): return s.two("R", "Device:R", value, n1, n2, at, dir, fp, **kw)
    def C(s, value, n1, n2, at, dir="down", fp="Capacitor_SMD:C_0402_1005Metric", **kw): return s.two("C", "Device:C", value, n1, n2, at, dir, fp, **kw)

    def wire(s, net, *pts):
        """Explicit orthogonal polyline. Pins given as points count as connected."""
        cs = []
        for p in pts:
            if isinstance(p, Pin): p.handled = True
            cs.append(s._pt(p))
        for a, b in zip(cs, cs[1:]):
            if a[0] != b[0] and a[1] != b[1]: raise ValueError(f"diagonal wire on {net}: {a} {b}")
            dx = (b[0] > a[0]) - (b[0] < a[0]); dy = (b[1] > a[1]) - (b[1] < a[1]); c = a
            while c != b:
                n = (c[0] + dx, c[1] + dy); s.edges[net].add(frozenset((c, n))); c = n
        return cs[-1]

    def power(s, net, at):
        """Power port with its pin at `at` (ground drawn down, supplies up)."""
        if isinstance(at, Pin): at.handled = True
        c = s._pt(at); s._n["#PWR"] += 1
        s.powers.append(dict(net=net, c=c, ref=f"#PWR{s.number * 100 + s._n['#PWR']:04d}"))
        return c

    def rail(s, pin, *moves, net=None):
        """Wire from a rail pin along relative moves (g units), power port at the end."""
        net = net or pin.net; cur = pin.g if isinstance(pin, Pin) else pin; pts = [pin]
        for dx, dy in moves:
            cur = (cur[0] + dx, cur[1] + dy); pts.append(cur)
        if len(pts) > 1: s.wire(net, *pts)
        s.power(net, pts[-1] if len(pts) > 1 else pin); return cur

    def flag(s, net, at):
        """PWR_FLAG for ERC on a net fed from a connector."""
        s._n["#FLG"] += 1
        s.powers.append(dict(net=net, c=s._pt(at), ref=f"#FLG{s.number * 100 + s._n['#FLG']:04d}", lib="power:PWR_FLAG"))

    def port(s, net, at, shape="passive", stub=3, dir=None):
        """Hierarchical port on a stub leaving `at` (a pin, or a point with dir)."""
        out = at.out if isinstance(at, Pin) else WORD[dir]
        a = s._pt(at); b = (a[0] + out[0] * stub * 2, a[1] + out[1] * stub * 2)
        if stub: s.wire(net, at, (b[0] / 2, b[1] / 2))
        elif isinstance(at, Pin): at.handled = True
        s.ports.append(dict(net=net, c=b, out=out, shape=shape)); return b

    def label(s, net, at, stub=None, dir=None, island=False):
        """Net label on a stub from `at`. island=True: the stub stays apart from the routed wiring of the net (a
        connector pin joined by name, the way a person labels a connector); the drafter then labels the routed part too.
        stub=None: sized at finish() so the label text fits on its wire, one common length per side of a part
        (labels in columns, text reading towards the pin, as in the Henkel and Nguyen benchmark sheets)."""
        if stub is None:
            if isinstance(at, Pin): at.labelled = True; at.handled = True
            s._pending.append((net, at, dir, island)); return None
        out = at.out if isinstance(at, Pin) else WORD[dir]
        a = s._pt(at); b = (a[0] + out[0] * stub * 2, a[1] + out[1] * stub * 2)
        if stub:
            before = set(s.edges[net]); s.wire(net, at, (b[0] / 2, b[1] / 2))
            if island: s.island |= {(net, e) for e in s.edges[net] - before}          # stub=0 puts the label on an existing wire
        if isinstance(at, Pin): at.labelled = True
        s.labels.append(dict(net=net, c=b, out=out)); return b

    def text(s, string, at, size=1.27): s.texts.append((string, s._pt(at), size))

    def frame(s, x0, y0, x1, y1, caption):
        """Block frame (grid units) with its caption centred inside the bottom edge. Wires never cross a frame: a net
        that leaves the block gets a label (or a hierarchical port) inside it."""
        s.frames.append(dict(a=s._pt((x0, y0)), b=s._pt((x1, y1)), caption=caption))

    def note(s, kind, text, at, w=24):
        """Note box (DESIGN / LAYOUT / VERIFY) at `at` (top-left, grid units), w grid units wide; height from the text."""
        import textwrap
        n = max(8, int((w * 2.54 - 2.0) / 1.3)); lines = [kind + " NOTE:" if kind != "VERIFY" else "VERIFY BEFORE LAYOUT:"] + textwrap.wrap(text, n)
        h = math.ceil((len(lines) * 2.2 + 2.0) / 2.54)
        s.boxes.append(dict(a=s._pt(at), b=s._pt((at[0] + w, at[1] + h)), kind=kind, lines=lines)); return at[1] + h

    def _frame_of(s, c):
        best = None
        for i, f in enumerate(s.frames):
            (x0, y0), (x1, y1) = f["a"], f["b"]
            if x0 < c[0] < x1 and y0 < c[1] < y1:
                if best is None or (x1 - x0) * (y1 - y0) < s._farea(best): best = i
        return best

    def _farea(s, i): (x0, y0), (x1, y1) = s.frames[i]["a"], s.frames[i]["b"]; return (x1 - x0) * (y1 - y0)

    def child(s, sheet, at, size, pins):
        x, y = at[0] * 2.54, at[1] * 2.54
        sy = SheetSym(sheet, x, y, size[0] * 2.54, size[1] * 2.54, pins); s.syms.append(sy); return sy

    # ----------------------------------------------------------------- routing
    def _all_pins(s): return [p for q in s.parts + s.syms for p in q.pins]

    def _block_rect(s, x0, y0, x1, y1, margin=0, soft=False):
        tgt = s.soft if soft else s.hard
        for cx in range(math.ceil(x0 / CELL - 0.01) - margin, math.floor(x1 / CELL + 0.01) + margin + 1):
            for cy in range(math.ceil(y0 / CELL - 0.01) - margin, math.floor(y1 / CELL + 0.01) + margin + 1): tgt.add((cx, cy))

    def _auto_rails(s):
        rails = s.d.rails
        for p in s._all_pins():
            if p.net in rails and not p.handled and any(w["c"] == p.c and w["net"] == p.net for w in s.powers): p.handled = True   # stacked pins share one port
            if p.net in rails and not p.handled:
                gnd = "GND" in p.net; want = (0, 1) if gnd else (0, -1)
                if p.out == want: s.rail(p)
                elif p.out[1] == 0: s.rail(p, (p.out[0], 0), (0, want[1]))
                else: s.rail(p, (0, p.out[1]), (1.5, 0), (0, want[1] * 1))     # pin faces the wrong way: step aside first

    def _obstacles(s):
        s.hard, s.soft = set(), set()
        for q in s.parts:
            x0, y0, x1, y1 = q.box; s._block_rect(x0, y0, x1, y1, margin=1 if len(q.pins) != 2 else 0)
            if len(q.pins) == 2: s._block_rect(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3)
            for p in q.pins:
                for k in range(0, p.length + 1): s.hard.add((p.c[0] - p.out[0] * k, p.c[1] - p.out[1] * k))
            tx0, ty0, tx1, ty1 = s._text_box(q)
            s._block_rect(tx0, ty0, tx1, ty1, soft=True)
        for y in s.syms:
            s._block_rect(*y.box, margin=0)
            for p in y.pins: s.hard.add(p.c)
        for w in s.powers:
            cx, cy = w["c"]; up = "GND" not in w["net"] or w.get("lib")
            for dx in (-1, 0, 1):
                for k in range(1, 4): s.hard.add((cx + dx, cy - k if up else cy + k))
            s.hard.add((cx - 1, cy)); s.hard.add((cx + 1, cy))
        for l in s.ports:
            n = int(len(l["net"]) * 1.1 / CELL) + 4; (cx, cy), (ox, oy) = l["c"], l["out"]
            for k in range(1, n + 1):
                for j in (-1, 0, 1): s.hard.add((cx + ox * k + abs(oy) * j, cy + oy * k + abs(ox) * j))
        for l in s.labels:                       # text lies above its own stub, reading towards the pin
            n = int(len(l["net"]) * 1.05 / CELL) + 1; (cx, cy), (ox, oy) = l["c"], l["out"]
            for k in range(0, n + 1): s.hard.add((cx - ox * k - abs(oy), cy - oy * k - abs(ox)))
        for f in s.frames:
            (x0, y0), (x1, y1) = f["a"], f["b"]
            for x in range(x0, x1 + 1): s.hard |= {(x, y0), (x, y1)}
            for y in range(y0, y1 + 1): s.hard |= {(x0, y), (x1, y)}
            w = int(len(f["caption"]) * 2.0 / CELL / 2) + 2; mx = (x0 + x1) // 2
            for x in range(mx - w, mx + w + 1):
                for y in range(y1 - 4, y1): s.hard.add((x, y))
        for b in s.boxes:
            (x0, y0), (x1, y1) = b["a"], b["b"]
            for x in range(x0 - 1, x1 + 2):
                for y in range(y0 - 1, y1 + 2): s.hard.add((x, y))

    def _occ(s):
        occ = defaultdict(lambda: defaultdict(set))
        for net, es in s.edges.items():
            for e in es:
                a, b = tuple(e); d = NAME[(b[0] - a[0], b[1] - a[1])]
                occ[a][net].add(d); occ[b][net].add(OPP[d])
        return occ

    def _route(s, net, start, out, tree, occ, pincells, W, H):
        """Dijkstra from a pin to the net's existing wires. Returns the list of cells or None."""
        first = (start[0] + out[0], start[1] + out[1]); d0 = NAME[out]
        def free(c, d):
            if c in s.hard or not (4 <= c[0] <= W - 4 and 4 <= c[1] <= H - 4): return None
            if c in pincells and pincells[c] != net: return None
            o = occ.get(c)
            if o:
                others = [n for n in o if n != net]
                if others:
                    for n in others:
                        if o[n] != ({"N", "S"} if d in "EW" else {"E", "W"}): return None
                    return "cross"
            return "ok"
        def target(c, d):
            if c not in tree: return False
            o = occ.get(c, {})
            if any(n != net for n in o): return False
            deg = len(set(o.get(net, ())) | {OPP[d]}) + (1 if c in pincells else 0)
            return deg <= 3
        if target(first, d0): return [start, first]
        st = free(first, d0)
        if st is None: return None
        pq = [(1, first, d0, st == "cross")]; best = {(first, d0): 1}; prev = {}
        while pq:
            cost, c, d, crossing = heapq.heappop(pq)
            if best.get((c, d), 1e9) < cost: continue
            for nd, (dx, dy) in DIRS.items():
                if nd == OPP[d] or (crossing and nd != d): continue
                n = (c[0] + dx, c[1] + dy); bend = nd != d
                if bend and c in tree: continue
                step = 1 + (7 if bend else 0) + (4 if bend and (c[0] % 2 or c[1] % 2) else 0) + (3 if n in s.soft else 0)
                if target(n, nd):
                    if bend and (c[0] % 2 or c[1] % 2): step += 4
                    path = [n, c]; k = (c, d)
                    while k in prev: k = prev[k]; path.append(k[0])
                    path.append(start); return path[::-1]
                f = free(n, nd)
                if f is None or n in tree: continue
                if f == "cross": step += 14
                nc = cost + step
                if nc < best.get((n, nd), 1e9):
                    best[(n, nd)] = nc; prev[(n, nd)] = (c, d); heapq.heappush(pq, (nc, n, nd, f == "cross"))
        return None

    def _resolve_labels(s):
        """Auto-label every block (frame) a net touches when the net spans several blocks, then size every pending
        label stub: longest label on that side of the part + 1.27 mm, so the labels of one side form a column."""
        if s.frames:
            nets = defaultdict(lambda: defaultdict(list))
            for p in s._all_pins():
                if p.net not in (None, NC) and p.net not in s.d.rails: nets[p.net][s._frame_of(p.c)].append(p)
            anchored = defaultdict(set)
            for l in s.ports + s.labels: anchored[l["net"]].add(s._frame_of(l["c"]))
            for net, at, d, isl in s._pending:
                anchored[net].add(s._frame_of(at.c if isinstance(at, Pin) else s._pt(at)))
            for net, groups in nets.items():
                if len(groups) + len(anchored[net] - set(groups)) < 2: continue
                for g, ps in groups.items():
                    if g in anchored[net]: continue
                    cells = {p.c for p in ps}
                    if len(cells) == 1: s.label(net, ps[0])
                    else: s._inner.append((net, g))
        side = defaultdict(int)
        for net, at, d, isl in s._pending:
            if isinstance(at, Pin): side[(id(at.part), at.out)] = max(side[(id(at.part), at.out)], len(net))
        for net, at, d, isl in s._pending:
            n = side[(id(at.part), at.out)] if isinstance(at, Pin) else len(net)
            st = math.ceil((n * 1.05 + 1.27) / 2.54)
            if isinstance(at, Pin): at.labelled = False; at.handled = False
            s.label(net, at, stub=st, dir=d, island=isl)
        s._pending = []

    def finish(s):
        for p in s._all_pins():                      # a pin that sits on a wire of its own net is connected
            if p.net not in (None, NC) and any(p.c in e for e in s.edges.get(p.net, ())): p.handled = True
        s._auto_rails()
        s._resolve_labels()
        for p in s._all_pins():
            if p.net == NC: s.ncs.append(p.c)
        s._obstacles()
        W, H = (int(v / CELL) for v in PAPER[s.paper])
        pincells = {p.c: p.net for p in s._all_pins() if p.net != NC}
        for w in s.powers: pincells[w["c"]] = w["net"]
        nets = defaultdict(list)
        for p in s._all_pins():
            if p.net not in (NC, None) and p.net not in s.d.rails: nets[p.net].append(p)
        def span(ps): return (max(p.c[0] for p in ps) - min(p.c[0] for p in ps)) + (max(p.c[1] for p in ps) - min(p.c[1] for p in ps))
        for net, allps in sorted(nets.items(), key=lambda kv: span(kv[1])):
            groups = defaultdict(list)
            for p in allps: groups[s._frame_of(p.c) if s.frames else None].append(p)
            for g, ps in groups.items():
                todo = []; seen = set()
                for p in ps:                         # stacked pins are one node
                    if p.c in seen or p.handled: seen.add(p.c); continue
                    seen.add(p.c); todo.append(p)
                def mytree():
                    return {c for e in s.edges[net] if (net, e) not in s.island for c in e if not s.frames or s._frame_of(c) == g}
                tree = mytree()
                if not tree and len({p.c for p in ps}) == 1: continue      # pins touch: no wire needed
                if not tree and todo:
                    p = todo.pop(0); a = p.c; b = (a[0] + p.out[0] * 2, a[1] + p.out[1] * 2)
                    s.wire(net, p, (b[0] / 2, b[1] / 2)); tree = mytree()
                    if any(n == net for n, _ in s.island): s._inner.append((net, g))
                while todo:
                    occ = s._occ(); done = None
                    todo.sort(key=lambda p: min(abs(p.c[0] - t[0]) + abs(p.c[1] - t[1]) for t in tree))
                    for p in todo:
                        path = s._route(net, p.c, p.out, tree - {q.c for q in ps}, occ, pincells, W, H)
                        if path:
                            for a, b in zip(path, path[1:]): s.edges[net].add(frozenset((a, b)))
                            tree |= set(path); p.handled = True; done = p; break
                    if done is None:
                        s.unrouted += [(net, repr(p)) for p in todo]; break
                    todo.remove(done)
        s._label_inner()
        if getattr(s.d, "label_all", False): s._label_all()
        occ = s._occ(); pc = defaultdict(set)
        for p in s._all_pins(): pc[p.c].add(id(p.part))
        for w in s.powers: pc[w["c"]].add(id(w))
        for c, o in occ.items():
            for net, dirs in o.items():
                if len(dirs) + len(pc.get(c, ())) >= 3: s.junctions.append(c)
        if s.frames: s._center()
        return s

    def _center(s):
        """Move the whole drawing (whole cells, so the grid holds) to the middle of the page: centred left to right,
        and between the sheet heading and the title block top to bottom."""
        W, H = PAPER[s.paper]
        xs = [f["a"][0] for f in s.frames] + [f["b"][0] for f in s.frames]; ys = [f["a"][1] for f in s.frames] + [f["b"][1] for f in s.frames]
        top, bot = 30.0, H - 10 - 34 - 3
        dx = round((W / 2) / CELL - (min(xs) + max(xs)) / 2); dy = round(((top + bot) / 2) / CELL - (min(ys) + max(ys)) / 2)
        dy = max(dy, math.ceil(top / CELL) - min(ys))
        if dx or dy: s.translate(dx, dy)

    def translate(s, dx, dy):
        mv = lambda c: (c[0] + dx, c[1] + dy)
        for q in s.parts + s.syms:
            q.x += dx * CELL; q.y += dy * CELL; x0, y0, x1, y1 = q.box; q.box = (x0 + dx * CELL, y0 + dy * CELL, x1 + dx * CELL, y1 + dy * CELL)
            for p in q.pins: p.c = mv(p.c)
        for w in s.powers: w["c"] = mv(w["c"])
        s.edges = defaultdict(set, {n: {frozenset(mv(c) for c in e) for e in es} for n, es in s.edges.items()})
        s.island = {(n, frozenset(mv(c) for c in e)) for n, e in s.island}
        for l in s.labels + s.ports: l["c"] = mv(l["c"])
        s.texts = [(t, mv(c), z) for t, c, z in s.texts]; s.ncs = [mv(c) for c in s.ncs]; s.junctions = [mv(c) for c in s.junctions]
        for f in s.frames + s.boxes: f["a"] = mv(f["a"]); f["b"] = mv(f["b"])

    def _label_inner(s):
        """Label the routed (non-island) wiring of nets whose connector pins are joined by name: at a wire end or
        corner that no other net touches, so the label can never join two nets."""
        busy = defaultdict(set)
        for n, es in s.edges.items():
            for e in es:
                for c in e: busy[c].add(n)
        for p in s._all_pins(): busy[p.c].add(p.net)
        for l in s.labels + s.ports: busy[l["c"]].add(l["net"])
        for net, g in s._inner:
            nb = defaultdict(set)
            for e in s.edges[net]:
                if (net, e) in s.island: continue
                if s.frames and s._frame_of(next(iter(e))) != g: continue
                a, b = tuple(e); nb[a].add(b); nb[b].add(a)
            best = None
            for c, ns in sorted(nb.items(), key=lambda kv: (len(kv[1]), kv[0])):
                if busy[c] - {net}: continue
                n0 = next(iter(ns)); out = (c[0] - n0[0], c[1] - n0[1])
                if len(ns) == 1 and not any(p.c == c for p in s._all_pins()): best = (c, out); break
                if best is None and len(ns) == 2 and out in ((1, 0), (-1, 0), (0, 1), (0, -1)): best = (c, out)
            if best: s.labels.append(dict(net=net, c=best[0], out=best[1]))
            else: s.unrouted.append((net, "no free place for its label"))

    def _label_all(s):
        """Name every net: one label on a straight run of the net's own wire, for each net that has no label, port or power
        port anywhere in the design (so KiCad would call it Net-(...)). The wire stays: nothing is joined by name alone.
        A spot is taken only if the label clears every other item on the sheet (the look gate's own boxes)."""
        from . import look
        named = {l["net"] for sh in s.d.sheets for l in sh.labels + sh.ports} | set(s.d.rails) | {w["net"] for sh in s.d.sheets for w in sh.powers if not w.get("lib")}   # a PWR_FLAG names nothing
        pins_at = defaultdict(int)
        for p in s._all_pins(): pins_at[p.c] += 1
        deg = defaultdict(int)
        for n, es in s.edges.items():
            for e in es:
                for c in e: deg[c] += 1
        T, B, S = look.items(s)
        T = [t[:3] for t in T]
        def clear(box, m=1.0):
            box = (box[0] - 0.7 * m, box[1] - 0.5 * m, box[2] + 0.7 * m, box[3] + 0.3 * m)      # stroke-font widths are estimates: prefer a margin
            if any(look._ov(box, b) for _, _, b in T): return False
            if any(look._ov(box, b) for _, b in B): return False
            if any(look._seg_hits(box, seg) for _, seg in S): return False
            W, H = PAPER[s.paper]; x0, y0, x1, y1 = box
            return 10 < x0 and 10 < y0 and x1 < W - 10 and y1 < H - 10 and not (x1 > W - 120 and y1 > H - 44)
        bodies = [b for _, b in B]
        occ = s._occ(); pinc = {p.c for p in s._all_pins()}
        touching = defaultdict(set)                                       # nets whose pins meet with no wire at all
        for p in s._all_pins():
            if p.net not in (None, NC) and p.net not in named and not s.edges.get(p.net): touching[p.net].add(p.c)
        for net, cs in sorted(touching.items()):
            if len(cs) != 1: continue
            c0 = next(iter(cs)); w = look._w(net); done = False
            for n in range(int(w / CELL) + 2, int(w / CELL) + 8):         # stub long enough to carry the whole name, label at its end
                for d in ((1, 0), (-1, 0), (0, -1), (0, 1)):
                    cells = [(c0[0] + d[0] * k, c0[1] + d[1] * k) for k in range(1, n + 1)]
                    if any(c in occ or c in pinc for c in cells): continue
                    a_mm = (c0[0] * CELL, c0[1] * CELL); b_mm = (cells[-1][0] * CELL, cells[-1][1] * CELL)
                    if any(look._seg_hits(bx, (a_mm, b_mm), tol=0.3) for bx in bodies): continue
                    X, Y = b_mm
                    if d[1] == 0: xa, xb = sorted((X, X - d[0] * w)); box = (xa, Y - 1.75, xb, Y - 0.3)
                    else: ya, yb = sorted((Y, Y - d[1] * w)); box = (X - 1.75, ya, X - 0.3, yb)
                    if not clear(box, 1.0 if n < int(w / CELL) + 6 else 0.0): continue
                    for u, v in zip([c0] + cells, cells): s.edges[net].add(frozenset((u, v)))
                    s.labels.append(dict(net=net, c=cells[-1], out=d)); T.append(("label", net, box)); S.append((net, (a_mm, b_mm))); done = True; break
                if done: break
            if not done: s.unrouted.append((net, "no clear spot for its name label"))
        for net in sorted(s.edges):
            if net in named or net in (None, NC) or not s.edges[net] or net in touching: continue
            w = look._w(net); cands = []
            for a, b in s._segments(net):
                (x0, y0), (x1, y1) = a, b
                if y0 == y1:
                    for x in range(min(x0, x1), max(x0, x1) + 1):
                        c = (x, y0)
                        if pins_at[c] or deg[c] > 2: continue
                        for out in ((-1, 0), (1, 0)):
                            run = (max(x0, x1) - x) if out == (-1, 0) else (x - min(x0, x1))
                            X, Y = x * CELL, y0 * CELL; xa, xb = sorted((X, X - out[0] * w))
                            cands.append((-min(run * CELL, w) / w, abs(x - (x0 + x1) / 2), c, out, (xa, Y - 1.75, xb, Y - 0.3)))
                else:
                    for y in range(min(y0, y1), max(y0, y1) + 1):
                        c = (x0, y)
                        if pins_at[c] or deg[c] > 2: continue
                        for out in ((0, -1), (0, 1)):
                            run = (max(y0, y1) - y) if out == (0, -1) else (y - min(y0, y1))
                            X, Y = x0 * CELL, y * CELL; ya, yb = sorted((Y, Y - out[1] * w))
                            cands.append((-min(run * CELL, w) / w + 0.5, abs(y - (y0 + y1) / 2), c, out, (X - 1.75, ya, X - 0.3, yb)))
            cands.sort(key=lambda k: (k[0], k[1]))
            hit = next((k for k in cands if clear(k[4])), None) or next((k for k in cands if clear(k[4], 0.0)), None)
            if hit: s.labels.append(dict(net=net, c=hit[2], out=hit[3])); T.append(("label", net, hit[4]))
            else: s.unrouted.append((net, "no clear spot for its name label"))

    # ----------------------------------------------------------------- writing
    def _segments(s, net):
        segs = []; hs = defaultdict(list); vs = defaultdict(list)
        for e in s.edges[net]:
            a, b = sorted(tuple(e))
            (hs[a[1]] if a[1] == b[1] else vs[a[0]]).append(a[0] if a[1] == b[1] else a[1])
        for row, xs in hs.items():
            xs.sort(); st = xs[0]; pv = xs[0]
            for x in xs[1:] + [None]:
                if x is None or x != pv + 1: segs.append(((st, row), (pv + 1, row))); st = x
                pv = x
        for col, ys in vs.items():
            ys.sort(); st = ys[0]; pv = ys[0]
            for y in ys[1:] + [None]:
                if y is None or y != pv + 1: segs.append(((col, st), (col, pv + 1))); st = y
                pv = y
        # KiCad joins wires only at their ends: break every wire at pins, power ports, junctions and labels
        brk = {p.c for p in s._all_pins()} | {w["c"] for w in s.powers} | set(s.junctions) | {l["c"] for l in s.ports + s.labels}
        out = []
        for a, b in segs:
            pts = [a] + sorted(c for c in brk if c != a and c != b and ((a[1] == b[1] == c[1] and a[0] < c[0] < b[0]) or (a[0] == b[0] == c[0] and a[1] < c[1] < b[1]))) + [b]
            out += list(zip(pts, pts[1:]))
        return out

    def _text_box(s, q):
        x0, y0, x1, y1 = q.box
        if len(q.pins) == 2 and (y1 - y0) > (x1 - x0): return (x1 + 0.5, y0, x1 + 9, y1)
        if len(q.pins) == 2: return (x0 - 2, y0 - 3.5, x1 + 2, y0 - 0.5)
        return (x0, y0 - 3.5, x0 + 12, y0 - 0.5)

    def _props(s, q):
        pos, ang = s._textpos(q)
        allp = [("Reference", q.ref), ("Value", q.value), ("Footprint", q.fp), ("Datasheet", K.first_prop(q.sym, "Datasheet"))] + [(k, str(v)) for k, v in q.props.items() if not k.startswith("_")]
        out = ""
        for k, v in allp:
            px, py, just = pos.get(k, (q.x, q.y, None)); hide = k in HIDDEN or s._hidden_value(q, k)
            if just and q.rot == 180: just = {"left": "right", "right": "left"}[just]      # KiCad mirrors field justification on a part turned 180 degrees
            j = f" (justify {just})" if just else ""
            out += f'\n    (property "{k}" "{v}" (at {px:.2f} {py:.2f} {ang if k in pos else 0}) {EFF}{j}{" hide" if hide else ""}))'
        return out

    def _hidden_value(s, q, k): return k == "Value" and len(q.pins) <= 1 and q.lib.startswith(("Connector:TestPoint", "Mechanical:"))

    def _textpos(s, q):
        x0, y0, x1, y1 = q.box; rotated = q.rot in (90, 270); ang = 90 if rotated else 0
        W = lambda t: len(t) * 1.05
        # KiCad applies justification along the rotated axis, so rotated parts get centred text at a computed centre
        L = lambda x, y, t: (x + W(t) / 2, y, None) if rotated else (x, y, "left")
        Rj = lambda x, y, t: (x - W(t) / 2, y, None) if rotated else (x, y, "right")
        n = len(q.pins); side = q.props.get("_text")
        if isinstance(side, tuple):                              # explicit centre for the reference, value on the next line
            pos = {"Reference": (q.x + side[0], q.y + side[1], None), "Value": (q.x + side[0], q.y + side[1] + 2.1, None)}
        elif side == "left":
            my = (y0 + y1) / 2; pos = {"Reference": Rj(x0 - 1.0, my - 1.27, q.ref), "Value": Rj(x0 - 1.0, my + 1.27, q.value)}
        elif side == "above":
            pos = {"Reference": L(x0, y0 - 3.6, q.ref), "Value": L(x0, y0 - 1.5, q.value)}
        elif n == 2 and q.pins[0].c[0] == q.pins[1].c[0]:          # vertical two-pin part: text to the right
            my = (q.pins[0].c[1] + q.pins[1].c[1]) / 2 * CELL
            pos = {"Reference": L(x1 + 1.0, my - 1.27, q.ref), "Value": L(x1 + 1.0, my + 1.27, q.value)}
        elif n == 2:                                               # horizontal: above and below
            mx = (q.pins[0].c[0] + q.pins[1].c[0]) / 2 * CELL
            pos = {"Reference": (mx, y0 - 1.6, None), "Value": (mx, y1 + 1.6, None)}
        elif n <= 1:
            pos = {"Reference": L(x1 + 1.0, (y0 + y1) / 2, q.ref), "Value": L(x1 + 1.0, (y0 + y1) / 2 + 2.0, q.value)}
        else:                                                      # IC or connector: keep text off its top and bottom pins
            tops = sorted(p.c[0] * CELL for p in q.pins if p.out == (0, -1)); bots = sorted(p.c[0] * CELL for p in q.pins if p.out == (0, 1))
            hit = lambda xs, t: any(x0 - 0.5 <= v <= x0 + W(t) + 0.8 for v in xs)
            ref = Rj(min(tops) - 1.2, y0 - 1.5, q.ref) if hit(tops, q.ref) else L(x0, y0 - 1.5, q.ref)
            if not hit(bots, q.value): val = L(x0, y1 + 2.0, q.value)
            elif not tops: val = L(x0, y0 - 1.5, q.value); ref = L(x0, y0 - 3.6, q.ref)
            else: val = Rj(min(bots) - 1.2, y1 + 2.0, q.value)
            pos = {"Reference": ref, "Value": val}
        return pos, ang

    def write(s, outdir, root_uuid, path):
        U = s.d.uid; libs = {}; it = []; proj = s.d.name
        for q in s.parts:
            libs[q.lib] = q.sym
            mir = f" (mirror {q.mirror})" if q.mirror else ""
            pn = "".join(f'\n    (pin "{p.number}" (uuid {U(s.name, q.ref, "pin", p.number)}))' for p in q.pins)
            bom = "no" if q.ref.startswith(("H", "FID", "TP")) else "yes"
            it.append(f'  (symbol (lib_id "{q.lib}") (at {q.x:.2f} {q.y:.2f} {q.rot}){mir} (unit 1) (in_bom {bom}) (on_board yes) (dnp {"yes" if q.dnp else "no"}) (uuid {U(s.name, q.ref)}){s._props(q)}{pn}'
                      f'\n    (instances (project "{proj}" (path "{path}" (reference "{q.ref}") (unit 1)))))')
        for w in s.powers:
            lib = w.get("lib") or "power:" + w["net"]; sym = K.libsym(lib); libs[lib] = sym; x, y = w["c"][0] * CELL, w["c"][1] * CELL
            up = lib != "power:GND" and "GND" not in w["net"]
            val = "PWR_FLAG" if w.get("lib") else w["net"]
            it.append(f'  (symbol (lib_id "{lib}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(s.name, w["ref"])})'
                      f'\n    (property "Reference" "{w["ref"]}" (at {x:.2f} {y:.2f} 0) {EFF} hide))'
                      f'\n    (property "Value" "{val}" (at {x:.2f} {y - 3.56 if up else y + 3.81:.2f} 0) {EFF}{" hide" if not up else ""}))'
                      f'\n    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) {EFF} hide))\n    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {EFF} hide))'
                      f'\n    (pin "1" (uuid {U(s.name, w["ref"], "pin")}))\n    (instances (project "{proj}" (path "{path}" (reference "{w["ref"]}") (unit 1)))))')
        for net in sorted(s.edges):
            for i, (a, b) in enumerate(sorted(s._segments(net))):
                it.append(f'  (wire (pts (xy {a[0] * CELL:.2f} {a[1] * CELL:.2f}) (xy {b[0] * CELL:.2f} {b[1] * CELL:.2f})) (stroke (width 0) (type default)) (uuid {U(s.name, "w", net, i)}))')
        for i, c in enumerate(sorted(set(s.junctions))):
            it.append(f'  (junction (at {c[0] * CELL:.2f} {c[1] * CELL:.2f}) (diameter 0) (color 0 0 0 0) (uuid {U(s.name, "j", i)}))')
        for i, c in enumerate(sorted(set(s.ncs))):
            it.append(f'  (no_connect (at {c[0] * CELL:.2f} {c[1] * CELL:.2f}) (uuid {U(s.name, "nc", i)}))')
        LAB = {(1, 0): (0, "left"), (-1, 0): (180, "right"), (0, -1): (90, "left"), (0, 1): (270, "right")}
        for i, l in enumerate(s.ports):
            ang, just = LAB[l["out"]]
            it.append(f'  (hierarchical_label "{l["net"]}" (shape {l["shape"]}) (at {l["c"][0] * CELL:.2f} {l["c"][1] * CELL:.2f} {ang}) {EFF} (justify {just})) (uuid {U(s.name, "hl", i)}))')
        IN = {(-1, 0): (0, "left"), (1, 0): (180, "right"), (0, -1): (270, "right"), (0, 1): (90, "left")}   # text over the stub, towards the pin
        for i, l in enumerate(s.labels):
            ang, just = IN[l["out"]]
            it.append(f'  (label "{l["net"]}" (at {l["c"][0] * CELL:.2f} {l["c"][1] * CELL:.2f} {ang}) {EFF} (justify {just} bottom)) (uuid {U(s.name, "l", i)}))')
        for i, (t, c, size) in enumerate(s.texts):
            it.append(f'  (text "{t}" (at {c[0] * CELL:.2f} {c[1] * CELL:.2f} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid {U(s.name, "t", i)}))')
        W, H = PAPER[s.paper]
        if s.frames or s.boxes:
            head = f"[{s.number}] {s.title.split(' ', 1)[1] if s.title[:1].isdigit() else s.title}"
            it.append(f'  (text "{head}" (at {W / 2:.2f} 24.13 0) (effects (font (size 5.08 5.08) (thickness 1.016) bold)) (uuid {U(s.name, "head")}))')
        for i, f in enumerate(s.frames):
            (x0, y0), (x1, y1) = f["a"], f["b"]
            it.append(f'  (polyline (pts (xy {x0 * CELL:.2f} {y0 * CELL:.2f}) (xy {x1 * CELL:.2f} {y0 * CELL:.2f}) (xy {x1 * CELL:.2f} {y1 * CELL:.2f}) (xy {x0 * CELL:.2f} {y1 * CELL:.2f}) (xy {x0 * CELL:.2f} {y0 * CELL:.2f}))'
                      f' (stroke (width 0.508) (type solid) (color 0 0 0 1)) (uuid {U(s.name, "fr", i)}))')
            it.append(f'  (text "{f["caption"]}" (at {(x0 + x1) / 2 * CELL:.2f} {(y1 - 2) * CELL:.2f} 0) (effects (font (size 2.032 2.032) (thickness 0.4064) bold)) (uuid {U(s.name, "frc", i)}))')
        COL = {"DESIGN": "0 0 0 1", "LAYOUT": "0 0 194 1", "VERIFY": "194 0 0 1"}
        for i, b in enumerate(s.boxes):
            (x0, y0), (x1, y1) = b["a"], b["b"]; body = "\\n".join(t.replace('"', "'") for t in b["lines"])
            it.append(f'  (text_box "{body}" (at {x0 * CELL:.2f} {y0 * CELL:.2f} 0) (size {(x1 - x0) * CELL:.2f} {(y1 - y0) * CELL:.2f})'
                      f' (stroke (width 0.3048) (type solid) (color {COL[b["kind"]]})) (fill (type none)) (effects (font (size 1.27 1.27)) (justify left top)) (uuid {U(s.name, "nb", i)}))')
        for y in s.syms:
            ch = y.child
            pins = "".join(f'\n    (pin "{p.name}" {p.shape} (at {p.c[0] * CELL:.2f} {p.c[1] * CELL:.2f} {180 if p.out[0] < 0 else 0}) {EFF} (justify {"left" if p.out[0] < 0 else "right"})) (uuid {U(s.name, ch.name, "sp", p.name)}))' for p in y.pins)
            it.append(f'  (sheet (at {y.x:.2f} {y.y:.2f}) (size {y.w:.2f} {y.h:.2f}) (fields_autoplaced) (stroke (width 0.1524) (type solid)) (fill (color 255 255 194 1.0)) (uuid {ch.uuid})'
                      f'\n    (property "Sheetname" "{ch.name}" (at {y.x:.2f} {y.y - 0.7:.2f} 0) {EFF} (justify left bottom)))'
                      f'\n    (property "Sheetfile" "{ch.file}" (at {y.x:.2f} {y.y + y.h + 0.6:.2f} 0) {EFF} (justify left top)))'
                      f'{pins}\n    (instances (project "{proj}" (path "{path}" (page "{ch.number}")))))')
        tb = (f'  (title_block (title "{s.d.title}: {s.title}") (date "{s.d.date}") (rev "{s.d.rev}") (company "{s.d.company}")'
              f' (comment 1 "Drawn by hwkit {s.d.tool_version} from blocks; checked against docs/STANDARD.md"))')
        libtxt = "\n".join("    " + K.dump(d, 2) for d in libs.values())
        tail = '\n  (sheet_instances (path "/" (page "1")))' if s is s.d.root else ""
        open(os.path.join(outdir, s.file), "w").write(
            f'(kicad_sch (version 20230121) (generator hwkit)\n  (uuid {root_uuid if s is s.d.root else s.uuid})\n  (paper "{s.paper}")\n{tb}\n  (lib_symbols\n{libtxt}\n  )\n' + "\n".join(it) + tail + "\n)\n")


class Design:
    def __init__(s, name, title, rails=("GND", "+3V3", "VBUS"), rev="A", date="", company=""):
        from . import __version__
        s.name, s.title, s.rails, s.rev, s.date, s.company, s.tool_version = name, title, set(rails), rev, date, company, __version__
        s.ns = uuid.uuid5(uuid.NAMESPACE_URL, "hwkit/" + name); s.sheets = []; s.root = None

    def uid(s, *k): return str(uuid.uuid5(s.ns, "/".join(map(str, k))))

    def sheet(s, number, name, **kw):
        sh = Sheet(s, number, name, **kw); s.sheets.append(sh)
        if number == 1: s.root = sh; sh.file = s.name + ".kicad_sch"
        return sh

    def parts(s): return [q for sh in s.sheets for q in sh.parts]

    def netlist(s):
        """Intended netlist {net: sorted [(ref, pin)]} from the pin assignments, independent of the drawing."""
        nets = defaultdict(set)
        for q in s.parts():
            for p in q.pins:
                if p.net != NC: nets[p.net].add((q.ref, p.number))
        return {n: sorted(v) for n, v in nets.items()}

    def write(s, outdir):
        os.makedirs(outdir, exist_ok=True); root_uuid = s.uid("root")
        for sh in s.sheets:
            sh.write(outdir, root_uuid, f"/{root_uuid}" if sh is s.root else f"/{root_uuid}/{sh.uuid}")
        if K.CUSTOM:
            lib = s.name + "_symbols"
            open(os.path.join(outdir, lib + ".kicad_sym"), "w").write("(kicad_symbol_lib (version 20220914) (generator hwkit)\n" + "\n".join(
                "  " + K.dump(["symbol", K.Q(d[1].split(":")[1])] + d[2:], 1) for d in K.CUSTOM.values()) + "\n)\n")
            libs = sorted({k.split(":")[0] for k in K.CUSTOM})
            open(os.path.join(outdir, "sym-lib-table"), "w").write("(sym_lib_table\n" + "".join(
                f'  (lib (name "{l}")(type "KiCad")(uri "${{KIPRJMOD}}/{lib}.kicad_sym")(options "")(descr "project symbols drawn by hwkit"))\n' for l in libs) + ")\n")
        return [os.path.join(outdir, sh.file) for sh in s.sheets]
