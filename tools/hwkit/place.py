"""Board placement with local layout, from a hwkit Design. Needs KiCad's pcbnew Python module (KiCad 7+).

Order of work, the same as a person's:
  1. anchors: connectors on their edges, ICs, switches, LEDs, holes (positions come from the board file),
  2. satellites: every part a block marked `near=(host, pin)` goes next to that host pin, its shared pad facing it,
  3. everything else: next to the pads it connects to (signal nets weigh more than rails),
  4. test points on the side hwkit.toml declares, each labelled with its net on that side's silkscreen,
  5. local layout: a short track from each satellite to its host pin, and a via to the plane for decoupling grounds,
  6. planes on the inner layers, board outline.
Nothing here routes the board. Geometry is computed; no coordinate is typed into the .kicad_pcb.
"""
import json, math, os, re
import pcbnew
from .draft import NC
from . import rules

MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
LIBDIR = os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))


def _rot(x, y, deg):
    """KiCad footprint rotation (counter-clockwise on screen, y down)."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c


class Item:
    """One footprint with its geometry cached for the four rotations, so the search is plain arithmetic."""
    def __init__(s, part, fp):
        s.part, s.fp, s.ref = part, fp, part.ref; s.x = s.y = None; s.rot = 0; s.side = "F"
        fp.SetOrientationDegrees(0); fp.SetPosition(V(0, 0))
        xs, ys = [], []
        for g in fp.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd) and "TEXT" not in g.GetClass():
                b = g.GetBoundingBox(); xs += [TOMM(b.GetLeft()), TOMM(b.GetRight())]; ys += [TOMM(b.GetTop()), TOMM(b.GetBottom())]
        s.pads0 = []
        for p in fp.Pads():
            pos = p.GetPosition(); b = p.GetBoundingBox()
            s.pads0.append(dict(num=p.GetNumber(), x=TOMM(pos.x), y=TOMM(pos.y), w=TOMM(b.GetWidth()), h=TOMM(b.GetHeight()),
                                net=p.GetNetname(), tht=p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH))
            if not xs or True:
                xs += [TOMM(b.GetLeft()) - 0.2, TOMM(b.GetRight()) + 0.2]; ys += [TOMM(b.GetTop()) - 0.2, TOMM(b.GetBottom()) + 0.2]
        if not xs:
            b = fp.GetBoundingBox(False, False); xs, ys = [TOMM(b.GetLeft()), TOMM(b.GetRight())], [TOMM(b.GetTop()), TOMM(b.GetBottom())]
        s.box0 = (min(xs), min(ys), max(xs), max(ys)); s.tht = any(p["tht"] for p in s.pads0)

    def box(s, x=None, y=None, rot=None):
        x = s.x if x is None else x; y = s.y if y is None else y; rot = s.rot if rot is None else rot
        cs = [_rot(a, b, rot) for a in (s.box0[0], s.box0[2]) for b in (s.box0[1], s.box0[3])]
        return (x + min(c[0] for c in cs), y + min(c[1] for c in cs), x + max(c[0] for c in cs), y + max(c[1] for c in cs))

    def pads(s, x=None, y=None, rot=None):
        x = s.x if x is None else x; y = s.y if y is None else y; rot = s.rot if rot is None else rot
        out = []
        for p in s.pads0:
            dx, dy = _rot(p["x"], p["y"], rot); w, h = (p["h"], p["w"]) if rot in (90, 270) else (p["w"], p["h"])
            out.append(dict(p, x=x + dx, y=y + dy, w=w, h=h))
        return out

    def commit(s, x, y, rot):
        s.x, s.y, s.rot = x, y, rot; s.fp.SetOrientationDegrees(rot); s.fp.SetPosition(V(x, y))


def _overlap(a, b, gap): return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


class Placer:
    def __init__(s, design, spec):
        s.d, s.spec = design, spec; s.W, s.H = spec["size"]; s.ox, s.oy = spec.get("origin", (100.0, 80.0))
        s.rails = set(design.rails); s.gap = spec.get("gap", 0.4); s.log = []
        s.board = pcbnew.BOARD(); s.board.SetCopperLayerCount(spec.get("layers", 4))
        nl = design.netlist(); s.net = {}
        for n in sorted(nl):
            ni = pcbnew.NETINFO_ITEM(s.board, n); s.board.Add(ni); s.net[n] = ni
        pinnet = {(r, p): n for n, pl in nl.items() for r, p in pl}
        s.items = {}
        for q in design.parts():
            if not q.fp: continue
            lib, name = q.fp.split(":"); fp = pcbnew.FootprintLoad(os.path.join(LIBDIR, lib + ".pretty"), name)
            if fp is None: raise ValueError(f"{q.ref}: footprint {q.fp} not found")
            fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(q.ref); fp.SetValue(q.value[:24]); s.board.Add(fp); fp.Value().SetVisible(False)
            if q.dnp: fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_DNP) if hasattr(pcbnew, "FP_DNP") else None
            for pad in fp.Pads():
                n = pinnet.get((q.ref, pad.GetNumber()))
                if n: pad.SetNet(s.net[n])
            s.items[q.ref] = Item(q, fp)
        s.placed = []; s.tracks = 0; s.vias = 0; s.keepout_b = []

    # ------------------------------------------------------------ helpers
    def _fits(s, it, x, y, rot, side="F", gap=None):
        b = it.box(x, y, rot); gap = s.gap if gap is None else gap; m = s.spec.get("edge", 0.5)
        if b[0] < m or b[1] < m or b[2] > s.W - m or b[3] > s.H - m: return False
        for o in s.placed:
            if o is it or (o.side != side and not o.tht and not it.tht): continue
            if _overlap(b, o._b, gap): return False
        if side == "B" and any(_overlap(b, k, 0.3) for k in s.keepout_b): return False
        return True

    def _put(s, it, x, y, rot, side="F"):
        if side == "B" and it.side != "B": it.fp.Flip(it.fp.GetPosition(), False)
        it.side = side; it.commit(x, y, rot); it._b = it.box(); s.placed.append(it)

    def _netpads(s, exclude):
        m = {}
        for o in s.placed:
            if o is exclude: continue
            for p in o.pads():
                if p["net"]: m.setdefault(p["net"], []).append((p["x"], p["y"]))
        return m

    def _search(s, it, target, cost, side="F", rmax=18.0, step=0.25, rots=(0, 90, 180, 270), slack=2.5):
        """Nearest valid spot to `target` by `cost(pads) -> float`; candidates are tried in rings around the target."""
        best = None; r = 0.0; first = None
        while r <= rmax:
            n = max(1, int(2 * math.pi * r / step))
            for k in range(n):
                a = 2 * math.pi * k / n; x = round((target[0] + r * math.cos(a)) / step) * step; y = round((target[1] + r * math.sin(a)) / step) * step
                for rot in rots:
                    if not s._fits(it, x, y, rot, side): continue
                    c = cost(it.pads(x, y, rot))
                    if best is None or c < best[0]: best = (c, x, y, rot)
            if best is not None and first is None: first = r
            if first is not None and r > first + slack: break
            r += step
        return best

    # ------------------------------------------------------------ stages
    def anchors(s):
        for ref, a in s.spec["anchors"].items():
            it = s.items[ref]
            if "edge" in a:
                side, overhang, along = a["edge"]; rot = {"left": 270, "right": 90, "top": 180, "bottom": 0}[side]
                it.commit(s.W / 2, s.H / 2, rot); fb = s._fab(it); b = it.box()
                if side == "left": x, y = it.x + (-overhang - fb[0]), it.y + along - (fb[1] + fb[3]) / 2
                elif side == "right": x, y = it.x + (s.W + overhang - fb[2]), it.y + along - (fb[1] + fb[3]) / 2
                elif side == "top": x, y = it.x + along - (fb[0] + fb[2]) / 2, it.y + (-overhang - fb[1])
                else: x, y = it.x + along - (fb[0] + fb[2]) / 2, it.y + (s.H + overhang - fb[3])
                it.side = "F"; it.commit(x, y, rot); it._b = it.box(); s.placed.append(it); it.edge = True
            else:
                s._put(it, a["at"][0], a["at"][1], a.get("rot", 0))
        for i, a in enumerate(s.placed):
            for b in s.placed[i + 1:]:
                if _overlap(a._b, b._b, 0.0): s.log.append(f"floorplan: {a.ref} overlaps {b.ref}")

    def _fab(s, it):
        xs, ys = [], []
        for g in it.fp.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and "TEXT" not in g.GetClass():
                b = g.GetBoundingBox(); xs += [TOMM(b.GetLeft()), TOMM(b.GetRight())]; ys += [TOMM(b.GetTop()), TOMM(b.GetBottom())]
        return (min(xs), min(ys), max(xs), max(ys)) if xs else it.box()

    def _host(s, q):
        if not q.near: return None
        prefix, pin = q.near
        for h in q.sheet.parts:
            if h is not q and h.ref.startswith(prefix) and h.ref[len(prefix):].isdigit():
                try: return h, h.p(pin)
                except KeyError: continue
        return None

    def satellites(s):
        todo = [it for it in s.items.values() if it not in s.placed and s._host(it.part)]
        todo.sort(key=lambda it: -len(it.pads0))            # ICs before passives: the bigger part gets the better spot
        for _ in range(4):                                  # hosts that are satellites themselves get placed first
            for it in list(todo):
                host, hpin = s._host(it.part); hi = s.items.get(host.ref)
                if hi is None or hi not in s.placed: continue
                hp = next(p for p in hi.pads() if p["num"] == hpin.number); shared = hpin.net
                others = s._netpads(it)
                def cost(pads, hp=hp, shared=shared, others=others):
                    c = 0.0
                    for p in pads:
                        if p["net"] == shared: c += 3.0 * math.hypot(p["x"] - hp["x"], p["y"] - hp["y"])
                        elif p["net"] and p["net"] not in s.rails and p["net"] in others:
                            c += 0.5 * min(math.hypot(p["x"] - a, p["y"] - b) for a, b in others[p["net"]])
                    return c
                best = s._search(it, (hp["x"], hp["y"]), cost)
                if best is None: s.log.append(f"no room for {it.ref} near {host.ref}.{hpin.name}"); continue
                s._put(it, *best[1:]); it.host = (hi, hp["num"], shared); todo.remove(it)
        return todo

    def fiducials(s, inset=7.0):
        """Fiducials with no fixed position go towards three different corners (JLCPCB asks for three, not in a line)."""
        corners = [(inset, s.H - inset), (s.W - inset, inset), (inset, inset), (s.W - inset, s.H - inset)]
        for i, it in enumerate([i for i in s.items.values() if i.ref.startswith("FID") and i not in s.placed]):
            t = corners[i % 4]; best = s._search(it, t, lambda pads: math.hypot(pads[0]["x"] - t[0], pads[0]["y"] - t[1]), rots=(0,), rmax=30.0, step=0.5, slack=0.0)
            if best: s._put(it, best[1], best[2], 0)
            else: s.log.append(f"no room for {it.ref}")

    def rows(s):
        """Each schematic frame's loose two-pin parts as one straight row or column beside what they connect to (Glowstick V4,
        2026-12-09: placement by connectivity alone was sent back as untidy). Call after satellites() and before rest()."""
        def frame(q):
            cx, cy = q.x / 1.27, q.y / 1.27
            for i, f in enumerate(q.sheet.frames):
                if f["a"][0] <= cx <= f["b"][0] and f["a"][1] <= cy <= f["b"][1]: return (q.sheet.number, i)
            return (q.sheet.number, -1)
        groups = {}
        for it in s.items.values():
            if it in s.placed or it.ref.startswith(("TP", "FID")): continue
            groups.setdefault(frame(it.part), []).append(it)
        for key in sorted(groups, key=lambda k: (-len(groups[k]), k)): s._array(sorted(groups[key], key=lambda i: i.ref))

    def _array(s, items, gap=0.15, rmax=14.0):
        others = s._netpads(None)
        pts = [pt for it in items for p in it.pads0 if p["net"] and p["net"] not in s.rails for pt in others.get(p["net"], [])] or [(s.W / 2, s.H / 2)]
        tx, ty = sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts); best = None
        n = int(rmax / 0.5)
        cands = sorted(((round(tx * 2) / 2 + i * 0.5, round(ty * 2) / 2 + j * 0.5) for i in range(-n, n + 1) for j in range(-n, n + 1)), key=lambda c: math.hypot(c[0] - tx, c[1] - ty))
        for row in (True, False):
            rot0 = 90 if row else 0                  # row: parts side by side, long axes parallel; column: stacked
            wid = [(lambda b: (b[2] - b[0]) if row else (b[3] - b[1]))(it.box(0, 0, rot0)) for it in items]
            offs, a = [], 0.0
            for w_ in wid: offs.append(a + w_ / 2); a += w_ + gap
            total = a - gap
            for x, y in cands:
                d0 = 0.25 * math.hypot(x - tx, y - ty)
                if best is not None and d0 > best[0]: break
                cost, plan = d0, []
                for it, o in zip(items, offs):
                    px, py = (x - total / 2 + o, y) if row else (x, y - total / 2 + o); cb = None
                    for rot in (rot0, rot0 + 180):
                        if not s._fits(it, px, py, rot): continue
                        c = sum((1.0 if p["net"] not in s.rails else 0.08) * min(math.hypot(p["x"] - u, p["y"] - v) for u, v in others[p["net"]])
                                for p in it.pads(px, py, rot) if p["net"] in others)
                        if cb is None or c < cb[0]: cb = (c, rot)
                    if cb is None: break
                    cost += cb[0]; plan.append((it, px, py, cb[1]))
                else:
                    if best is None or cost < best[0]: best = (cost, plan)
        if best is None: s.log.append("no room for the row " + " ".join(i.ref for i in items)); return
        for it, px, py, rot in best[1]: s._put(it, px, py, rot)

    def rest(s):
        todo = [it for it in s.items.values() if it not in s.placed and not it.ref.startswith(("TP", "FID"))]
        def links(it):
            placed = s._netpads(it)
            return sum(1 for p in it.pads0 if p["net"] and p["net"] not in s.rails and p["net"] in placed)
        while todo:
            todo.sort(key=lambda it: -links(it)); it = todo.pop(0); others = s._netpads(it)
            pts = [pt for p in it.pads0 if p["net"] and p["net"] not in s.rails and p["net"] in others for pt in others[p["net"]]]
            if not pts: pts = [pt for p in it.pads0 if p["net"] in others for pt in others[p["net"]][:1]] or [(s.W / 2, s.H / 2)]
            target = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
            def cost(pads, others=others):
                c = 0.0
                for p in pads:
                    if p["net"] in others:
                        c += (1.0 if p["net"] not in s.rails else 0.05) * min(math.hypot(p["x"] - a, p["y"] - b) for a, b in others[p["net"]])
                return c
            best = s._search(it, target, cost, rmax=40.0, step=0.5)
            if best is None: s.log.append(f"no room for {it.ref}"); continue
            s._put(it, *best[1:])

    def testpoints(s, side="bottom", labels=True):
        sd = "B" if side == "bottom" else "F"; silk = pcbnew.B_SilkS if sd == "B" else pcbnew.F_SilkS
        for it in [i for i in s.items.values() if i.ref.startswith("TP") and i not in s.placed]:
            net = next((p["net"] for p in it.pads0 if p["net"]), ""); others = s._netpads(it)
            pts = [pt for pt in others.get(net, [])]
            smd = [(p["x"], p["y"]) for o in s.placed if not o.tht for p in o.pads() if p["net"] == net]
            src = smd or pts or [(s.W / 2, s.H / 2)]
            target = src[0] if net in s.rails else (sum(a for a, _ in src) / len(src), sum(b for _, b in src) / len(src))
            sgn = -1 if sd == "B" else 1             # bottom text is mirrored: it runs towards -x on the board
            if labels:                               # reserve room for the label beside the pad
                w = 0.75 * len(net) + 1.0; b = it.box0
                it.box0 = (b[0] - (w if sgn < 0 else 0), min(b[1], -0.6), b[2] + (w if sgn > 0 else 0), max(b[3], 0.6))
            best = s._search(it, target, lambda pads: math.hypot(pads[0]["x"] - target[0], pads[0]["y"] - target[1]), side=sd, rots=(0,), rmax=40.0, step=0.5)
            if best is None: s.log.append(f"no room for {it.ref}"); continue
            s._put(it, best[1], best[2], 0, sd)
            if labels:
                t = pcbnew.PCB_TEXT(s.board); t.SetText(net); t.SetLayer(silk); t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); t.SetTextThickness(MM(0.15))
                t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); t.SetMirrored(sd == "B")
                t.SetPosition(V(s.ox + best[1] + sgn * 1.1, s.oy + best[2])); s.board.Add(t); it.label = t

    def _clear(s, x1, y1, x2, y2, net, w):
        """True when a straight track would not touch a pad of another net."""
        b = (min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2)
        for o in s.placed:
            if o.side != "F" and not o.tht: continue
            for p in o.pads():
                if p["net"] == net: continue
                if _overlap(b, (p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2), 0.2): return False
        return True

    def _track(s, x1, y1, x2, y2, net, w):
        t = pcbnew.PCB_TRACK(s.board); t.SetStart(V(s.ox + x1, s.oy + y1)); t.SetEnd(V(s.ox + x2, s.oy + y2)); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(s.net[net]); s.board.Add(t); s.tracks += 1

    def local_layout(s, sig_w=0.2, pwr_w=0.3, via=(0.45, 0.2), reach=4.0):
        """Satellite to host-pin track (straight or one corner), and a plane via for satellite capacitors' ground."""
        vias = []
        for it in s.placed:
            if not hasattr(it, "host"): continue
            hi, hnum, net = it.host; hp = next(p for p in hi.pads() if p["num"] == hnum)
            sp = min((p for p in it.pads() if p["net"] == net), key=lambda p: math.hypot(p["x"] - hp["x"], p["y"] - hp["y"]), default=None)
            if sp is None: continue
            w = rules.width_for(net, getattr(s, "cfg", {})) or (pwr_w if net in s.rails else sig_w)
            w = min(w, max(hp["w"], hp["h"])); d = math.hypot(sp["x"] - hp["x"], sp["y"] - hp["y"])
            if 0.05 < d <= reach:
                if abs(sp["x"] - hp["x"]) < 0.02 or abs(sp["y"] - hp["y"]) < 0.02:
                    if s._clear(sp["x"], sp["y"], hp["x"], hp["y"], net, w): s._track(sp["x"], sp["y"], hp["x"], hp["y"], net, w)
                else:
                    for cx, cy in ((hp["x"], sp["y"]), (sp["x"], hp["y"])):
                        if s._clear(sp["x"], sp["y"], cx, cy, net, w) and s._clear(cx, cy, hp["x"], hp["y"], net, w):
                            s._track(sp["x"], sp["y"], cx, cy, net, w); s._track(cx, cy, hp["x"], hp["y"], net, w); break
            if it.ref.startswith("C"):
                for gp in it.pads():
                    if gp["net"] != "GND": continue
                    ux, uy = gp["x"] - it.x, gp["y"] - it.y; n = math.hypot(ux, uy) or 1.0; ux, uy = ux / n, uy / n
                    for k, (dx, dy) in [(k, d) for d in ((ux, uy), (-uy, ux), (uy, -ux)) for k in (0.9, 1.1, 1.3)]:   # away from the part first, then sideways
                        vx, vy = gp["x"] + dx * k, gp["y"] + dy * k; r = via[0] / 2
                        vb = (vx - r, vy - r, vx + r, vy + r)
                        if not (1.0 < vx < s.W - 1.0 and 1.0 < vy < s.H - 1.0): continue
                        if any(o is not it and _overlap(vb, o._b, 0.0) for o in s.placed if o.side == "F" or o.tht): continue   # never under another part
                        if any(_overlap(vb, (p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2), 0.2)
                               for o in s.placed for p in o.pads() if not (o is it and p["num"] == gp["num"])): continue
                        if any(math.hypot(vx - a, vy - b) < via[0] + 0.2 for a, b in vias): continue
                        v = pcbnew.PCB_VIA(s.board); v.SetPosition(V(s.ox + vx, s.oy + vy)); v.SetWidth(MM(via[0])); v.SetDrill(MM(via[1]))
                        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(s.net["GND"]); s.board.Add(v)
                        s._track(gp["x"], gp["y"], vx, vy, "GND", min(pwr_w, gp["w"], gp["h"])); vias.append((vx, vy)); s.vias += 1
                        s.keepout_b.append((vx - 0.5, vy - 0.5, vx + 0.5, vy + 0.5)); break

    def finish(s, path, planes=(("In1.Cu", "GND"), ("In2.Cu", "+3V3"))):
        for it in s.items.values():                  # move from working coordinates to the page
            if it.x is None: continue
            it.fp.SetPosition(V(s.ox + it.x, s.oy + it.y))
        e = pcbnew.PCB_SHAPE(s.board); e.SetShape(pcbnew.SHAPE_T_RECT); e.SetStart(V(s.ox, s.oy)); e.SetEnd(V(s.ox + s.W, s.oy + s.H)); e.SetLayer(pcbnew.Edge_Cuts); e.SetWidth(MM(0.1)); s.board.Add(e)
        for layer, net in planes:
            z = pcbnew.ZONE(s.board); z.SetLayer(s.board.GetLayerID(layer)); z.SetNet(s.net[net]); o = z.Outline(); o.NewOutline()
            for x, y in ((0, 0), (s.W, 0), (s.W, s.H), (0, s.H)): o.Append(MM(s.ox + x), MM(s.oy + y))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); s.board.Add(z)
        pcbnew.SaveBoard(path, s.board)
        pro = os.path.splitext(path)[0] + ".kicad_pro"
        if not os.path.exists(pro): json.dump({"meta": {"filename": os.path.basename(pro), "version": 1}, "net_settings": {}}, open(pro, "w"), indent=2)
        s.impedance = rules.apply(pro)                 # net classes, .kicad_dru, impedance.md from hwkit.toml
        b = pcbnew.LoadBoard(path); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)   # filling needs a loaded board
        return path

    def run(s, path, choices=None):
        L = (choices or {}).get("layout", {})
        s.cfg = choices or {}
        s.anchors(); s.satellites(); s.rest(); s.fiducials(); s.local_layout(); s.testpoints(L.get("testpoints", "bottom"), L.get("testpoint_labels", True))
        return s.finish(path)


def drc(path):
    """KiCad's own DRC through the scripting API. Returns ({violation type: count}, report text)."""
    import collections
    b = pcbnew.LoadBoard(path); rpt = os.path.splitext(path)[0] + ".drc.rpt"
    pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rpt).read()
    return collections.Counter(re.findall(r"^\[(\w+)\]", txt, re.M)), txt
