"""Schematic model: one KiCad sheet file reduced to geometry the checks need.
Coordinates in mm, schematic frame (Y down). Pin positions are resolved from the lib_symbols embedded in the file."""
import math, os
from . import sexpr as S

GRID_KICAD = 1.27          # 50 mil: KiCad connectivity grid
GRID_STD = 2.54            # 100 mil: owner's standard

def _r(v): return round(v, 4)

class Pin:
    __slots__ = ("ref", "number", "name", "etype", "x", "y")
    def __init__(s, ref, number, name, etype, x, y): s.ref, s.number, s.name, s.etype, s.x, s.y = ref, number, name, etype, x, y

class Symbol:
    __slots__ = ("ref", "value", "lib_id", "x", "y", "angle", "mirror", "unit", "is_power", "pins", "dnp", "footprint")

class Sheet:
    """One .kicad_sch file."""
    def __init__(s, path, name=None):
        s.path = path; s.name = name or os.path.splitext(os.path.basename(path))[0]
        t = S.parse(open(path, encoding="utf-8").read())
        s.version = S.val(t, "version"); s.paper = S.val(t, "paper")
        s.libs = {L[1]: L for L in S.kids(S.kid(t, "lib_symbols") or [], "symbol")}
        s.wires = [tuple(float(v) for p in S.kids(S.kid(w, "pts"), "xy") for v in p[1:3]) for w in S.kids(t, "wire")]
        s.buses = [tuple(float(v) for p in S.kids(S.kid(w, "pts"), "xy") for v in p[1:3]) for w in S.kids(t, "bus")]
        s.junctions = [S.at(j)[:2] for j in S.kids(t, "junction")]
        s.no_connects = [S.at(j)[:2] for j in S.kids(t, "no_connect")]
        s.labels = []                                   # (kind, text, x, y, angle)
        for kind, key in (("local", "label"), ("global", "global_label"), ("hier", "hierarchical_label")):
            for L in S.kids(t, key):
                a = S.at(L); s.labels.append((kind, L[1], a[0], a[1], a[2]))
        s.texts = [T[1] for T in S.kids(t, "text")] + [S.val(T, "text", "") or "" for T in S.kids(t, "text_box")]
        s.sheet_refs = []                               # child sheets: (name, file)
        for sh in S.kids(t, "sheet"):
            props = {p[1]: p[2] for p in S.kids(sh, "property")}
            name = props.get("Sheetname", props.get("Sheet name", "")); f = props.get("Sheetfile", props.get("Sheet file", ""))
            s.sheet_refs.append((name, f))
        s.symbols = [s._symbol(n) for n in S.kids(t, "symbol") if S.kid(n, "lib_id") is not None]

    def _symbol(s, n):
        sym = Symbol(); sym.lib_id = S.val(n, "lib_id"); sym.x, sym.y, sym.angle = S.at(n)
        m = S.kid(n, "mirror"); sym.mirror = m[1] if m else None
        sym.unit = int(S.val(n, "unit", "1")); sym.dnp = S.flag(n, "dnp")
        props = {p[1]: p[2] for p in S.kids(n, "property")}
        sym.ref = props.get("Reference", "?"); sym.value = props.get("Value", ""); sym.footprint = props.get("Footprint", "")
        inst = S.kid(n, "instances")                  # KiCad 7+: the annotated reference lives in instances for shared sheets
        if inst is not None:
            for proj in S.kids(inst, "project"):
                for path in S.kids(proj, "path"):
                    r = S.val(path, "reference")
                    if r: sym.ref = r; break
        lib = s.libs.get(sym.lib_id)
        sym.is_power = bool(lib is not None and (S.kid(lib, "power") is not None or "power" in lib)) or sym.ref.startswith("#PWR") or sym.ref.startswith("#FLG")
        sym.pins = []
        for (px, py, num, name, et) in s._lib_pins(lib, sym.unit):
            x, y = s.transform(px, py, sym)
            sym.pins.append(Pin(sym.ref, num, name, et, _r(x), _r(y)))
        return sym

    def _lib_pins(s, lib, unit):
        if lib is None: return []
        out = []
        def walk(node, u):
            for c in node:
                if isinstance(c, list) and c and c[0] == "symbol" and isinstance(c[1], str):
                    parts = c[1].rsplit("_", 2)
                    cu = int(parts[-2]) if len(parts) == 3 and parts[-2].isdigit() else 0
                    cs = int(parts[-1]) if len(parts) == 3 and parts[-1].isdigit() else 1
                    if cu in (0, unit) and cs in (0, 1): walk(c, cu)
                elif isinstance(c, list) and c and c[0] == "pin":
                    a = S.at(c); out.append((a[0], a[1], S.val(S.kid(c, "number") or [], "number", "") or (S.kid(c, "number") or ["", ""])[1],
                                             (S.kid(c, "name") or ["", ""])[1], c[1] if len(c) > 1 else ""))
        walk(lib, 0); return out

    ORDER = "rotate-then-mirror"                       # validated by tools/validate_transform (pins land on wires)
    @staticmethod
    def transform(px, py, sym):
        x, y = px, -py                                 # library Y-up -> sheet Y-down
        a = math.radians(sym.angle)
        def rot(x, y): return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))
        def mir(x, y):
            if sym.mirror == "x": return x, -y
            if sym.mirror == "y": return -x, y
            return x, y
        if Sheet.ORDER == "rotate-then-mirror": x, y = mir(*rot(x, y))
        else: x, y = rot(*mir(x, y))
        return sym.x + x, sym.y + y

def load_hierarchy(root_path):
    """Root sheet plus every child sheet file (each file once). Returns list of (sheet_name, Sheet)."""
    seen = {}; out = []
    def visit(path, name):
        ap = os.path.abspath(path)
        if ap in seen: return
        sh = Sheet(path, name); seen[ap] = sh; out.append(sh)
        for cname, f in sh.sheet_refs:
            cp = os.path.join(os.path.dirname(path), f)
            if os.path.exists(cp): visit(cp, cname)
    visit(root_path, None)
    return out
