"""The look gate, by script: nothing on a drawn sheet overlaps anything else.

Works on a finished hwkit.draft.Sheet (before or after writing). Every visible item gets a box in mm: part bodies,
reference and value text, power ports and their names, labels (text over the stub), hierarchical ports, free text,
note boxes, frame captions and the sheet heading; wires and frame edges are segments. Reported: text on text, text on
a wire or a frame edge, text on a part body, a wire through a part body, and part bodies on each other.
Text width is estimated for KiCad's stroke font (0.95 x size per character), so a pass is a strong hint, not proof:
the rendered sheet is still looked at.
"""
from .draft import CELL, PAPER

CW = 0.95


def _w(t, size=1.27): return len(t) * CW * size


def _ov(a, b, tol=0.05):
    return a[0] < b[2] - tol and b[0] < a[2] - tol and a[1] < b[3] - tol and b[1] < a[3] - tol


def _seg_hits(box, seg, tol=0.1):
    (x1, y1), (x2, y2) = seg; x0, y0, x3, y3 = box
    if y1 == y2: return x0 + tol < max(x1, x2) and min(x1, x2) < x3 - tol and y0 + tol < y1 < y3 - tol
    return y0 + tol < max(y1, y2) and min(y1, y2) < y3 - tol and x0 + tol < x1 < x3 - tol


def items(sh):
    """[(kind, name, box)] for text-like things, [(name, box)] for bodies, [(name, seg)] for wires and frame edges."""
    T, B, S = [], [], []
    for q in sh.parts:
        if q.lib.startswith("Mechanical:"): continue
        x0, y0, x1, y1 = q.box; B.append((q.ref, (x0 + 0.15, y0 + 0.15, x1 - 0.15, y1 - 0.15)))
        pos, ang = sh._textpos(q)
        for k, v in (("Reference", q.ref), ("Value", q.value)):
            if k == "Value" and sh._hidden_value(q, k): continue
            x, y, j = pos[k]; w = _w(v)
            xa = x if j == "left" else (x - w if j == "right" else x - w / 2); box = (xa, y - 0.7, xa + w, y + 0.7)   # KiCad shows fields upright
            T.append(("text", f"{q.ref} {k.lower()}", box))
    for y in sh.syms: B.append((y.ref, y.box))
    at_pin = {}
    for q in sh.parts:
        for p in q.pins: at_pin.setdefault(p.c, set()).add(q.ref)
    for w in sh.powers:
        x, y = w["c"][0] * CELL, w["c"][1] * CELL; flag = bool(w.get("lib")); up = "GND" not in w["net"] or flag; own = at_pin.get(w["c"], set())
        name = "PWR_FLAG" if flag else w["net"]; tw = _w(name)
        if up:
            T.append(("power", w["net"] + " port", (x - 0.8, y - 2.6, x + 0.8, y - 0.4), own))
            T.append(("power", w["net"] + " name", (x - tw / 2, y - 4.3, x + tw / 2, y - 2.8), own))
        else:
            T.append(("power", w["net"] + " port", (x - 1.3, y + 0.4, x + 1.3, y + 2.6), own))       # ground names are hidden (almanac 04)
    for l in sh.labels:
        x, y = l["c"][0] * CELL, l["c"][1] * CELL; ox, oy = l["out"]; w = _w(l["net"])
        if oy == 0: xa, xb = sorted((x, x - ox * w)); T.append(("label", l["net"], (xa, y - 1.75, xb, y - 0.3)))
        else: ya, yb = sorted((y, y - oy * w)); T.append(("label", l["net"], (x - 1.75, ya, x - 0.3, yb)))
    for l in sh.ports:
        x, y = l["c"][0] * CELL, l["c"][1] * CELL; ox, oy = l["out"]; w = _w(l["net"]) + 2.0
        if oy == 0: xa, xb = sorted((x + ox * 0.2, x + ox * w)); T.append(("port", l["net"], (xa, y - 0.9, xb, y + 0.9)))
        else: ya, yb = sorted((y + oy * 0.2, y + oy * w)); T.append(("port", l["net"], (x - 0.9, ya, x + 0.9, yb)))
    for t, c, z in sh.texts:
        x, y = c[0] * CELL, c[1] * CELL; T.append(("text", t[:24], (x, y - z, x + _w(t, z), y)))
    for i, b in enumerate(sh.boxes):
        (x0, y0), (x1, y1) = b["a"], b["b"]; T.append(("note", b["lines"][0] + str(i), (x0 * CELL, y0 * CELL, x1 * CELL, y1 * CELL)))
    for f in sh.frames:
        (x0, y0), (x1, y1) = f["a"], f["b"]; X0, Y0, X1, Y1 = x0 * CELL, y0 * CELL, x1 * CELL, y1 * CELL
        w = _w(f["caption"], 2.032); mx = (X0 + X1) / 2; yc = Y1 - 2 * CELL
        T.append(("caption", f["caption"], (mx - w / 2, yc - 1.1, mx + w / 2, yc + 1.1)))
        S += [("frame " + f["caption"], s) for s in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X0, Y1), (X1, Y1)), ((X0, Y0), (X0, Y1)))]
    if sh.frames or sh.boxes:
        W = PAPER[sh.paper][0]; head = sh.title; w = _w(head, 5.08) + 8; T.append(("heading", head, (W / 2 - w / 2, 21.0, W / 2 + w / 2, 27.3)))
    for net in sh.edges:
        for a, b in sh._segments(net): S.append((net, ((a[0] * CELL, a[1] * CELL), (b[0] * CELL, b[1] * CELL))))
    return T, B, S


def audit(sh):
    T, B, S = items(sh); out = []
    own = {i: (t[3] if len(t) > 3 else set()) for i, t in enumerate(T)}; T = [t[:3] for t in T]
    for i in range(len(T)):
        for j in range(i + 1, len(T)):
            if _ov(T[i][2], T[j][2]): out.append(f"{T[i][0]} '{T[i][1]}' overlaps {T[j][0]} '{T[j][1]}'")
    for i, (k, n, box) in enumerate(T):
        for wn, seg in S:
            if k == "note" and wn.startswith("frame"): continue
            if _seg_hits(box, seg): out.append(f"{k} '{n}' on wire {wn}"); break
        for r, b in B:
            if r not in own[i] and _ov(box, b): out.append(f"{k} '{n}' on body of {r}")
    for i in range(len(B)):
        for j in range(i + 1, len(B)):
            if _ov(B[i][1], B[j][1]): out.append(f"body {B[i][0]} overlaps body {B[j][0]}")
    pin_mm = {q.ref: {(round(p.c[0] * CELL, 2), round(p.c[1] * CELL, 2)) for p in q.pins} for q in sh.parts}
    for wn, seg in S:
        if wn.startswith("frame"): continue
        ends = {(round(x, 2), round(y, 2)) for x, y in seg}
        for r, b in B:
            if ends & pin_mm.get(r, set()): continue          # a wire leaving the part's own pin
            if _seg_hits(b, seg, tol=0.3): out.append(f"wire {wn} crosses body of {r}")
    W, H = PAPER[sh.paper]
    for k, n, (x0, y0, x1, y1) in T:
        if x0 < 10 or y0 < 10 or x1 > W - 10 or y1 > H - 10: out.append(f"{k} '{n}' outside the border")
        elif x1 > W - 10 - 110 and y1 > H - 10 - 34: out.append(f"{k} '{n}' inside the title block")
    return out
