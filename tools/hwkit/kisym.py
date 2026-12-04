"""KiCad symbol-library access for the drafter: quoted S-expressions, flattened `extends`, pins, body box."""
import re, functools, os
TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
SYMDIR = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")


class Q(str):
    """A string that was quoted in the file and must be quoted again when written."""


def parse(text):
    stack = [[]]
    for t in TOK.findall(text):
        if t == "(": stack.append([])
        elif t == ")": l = stack.pop(); stack[-1].append(l)
        elif t[0] == '"': stack[-1].append(Q(t[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
        else: stack[-1].append(t)
    return stack[0][0]


def dump(x, ind=0):
    if isinstance(x, Q): return '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if not isinstance(x, list): return str(x)
    flat = "(" + " ".join(dump(i) for i in x) + ")"
    if len(flat) < 100 or all(not isinstance(i, list) for i in x): return flat
    pad = "\n" + "  " * (ind + 1); head = []; rest = list(x)
    while rest and not isinstance(rest[0], list): head.append(dump(rest.pop(0)))
    return "(" + " ".join(head) + "".join(pad + dump(i, ind + 1) for i in rest) + "\n" + "  " * ind + ")"


def find(l, key): return [i for i in l if isinstance(i, list) and i and i[0] == key]
def first(l, key):
    r = find(l, key); return r[0] if r else None


@functools.lru_cache(None)
def _lib(name): return parse(open(os.path.join(SYMDIR, name + ".kicad_sym"), encoding="utf-8").read())

CUSTOM = {}          # lib_id -> symbol definition, registered by box_symbol()


def libsym(lib_id):
    """Symbol definition named with the full lib_id, `extends` resolved."""
    if lib_id in CUSTOM: return CUSTOM[lib_id]
    ln, sn = lib_id.split(":"); L = _lib(ln)
    def get(n): return next(s for s in find(L, "symbol") if s[1] == n)
    if ln == "power" and not any(s[1] == sn for s in find(L, "symbol")):
        return power_symbol(sn)
    s = get(sn); ext = first(s, "extends")
    if not ext: return ["symbol", Q(lib_id)] + s[2:]
    base = get(ext[1]); out = ["symbol", Q(lib_id)]
    props = {p[1]: p for p in find(base, "property")}; props.update({p[1]: p for p in find(s, "property")})
    out += [i for i in base[2:] if not (isinstance(i, list) and i[0] in ("property", "symbol", "extends"))]
    out += list(props.values())
    out += [["symbol", Q(u[1].replace(base[1], sn, 1))] + u[2:] for u in find(base, "symbol")]
    return out


def pins(symdef):
    out = []
    for u in find(symdef, "symbol"):
        m = re.match(r".*_(\d+)_(\d+)$", u[1]); unit, style = int(m.group(1)), int(m.group(2))
        if style > 1: continue          # De Morgan alternate body: KiCad draws style 1 unless told otherwise
        for p in find(u, "pin"):
            at = first(p, "at")
            out.append(dict(unit=unit, type=p[1], x=float(at[1]), y=float(at[2]), ang=int(float(at[3])) if len(at) > 3 else 0,
                            length=float(first(p, "length")[1]), name=str(first(p, "name")[1]), number=str(first(p, "number")[1]),
                            hidden="hide" in p))
    return out


def body_box(symdef):
    """(x0, y0, x1, y1) of the drawn body in library coordinates (y up); falls back to the pin inner ends."""
    xs, ys = [], []
    for u in find(symdef, "symbol"):
        for g in u[2:]:
            if not isinstance(g, list): continue
            if g[0] == "rectangle":
                for k in ("start", "end"):
                    c = first(g, k); xs.append(float(c[1])); ys.append(float(c[2]))
            elif g[0] == "polyline":
                for c in find(first(g, "pts"), "xy"): xs.append(float(c[1])); ys.append(float(c[2]))
            elif g[0] == "circle":
                c = first(g, "center"); r = float(first(g, "radius")[1])
                xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]
            elif g[0] == "arc":
                for k in ("start", "mid", "end"):
                    c = first(g, k)
                    if c: xs.append(float(c[1])); ys.append(float(c[2]))
    if not xs:
        import math
        for p in pins(symdef):
            a = math.radians(p["ang"]); xs.append(p["x"] + p["length"] * math.cos(a)); ys.append(p["y"] + p["length"] * math.sin(a))
    return (min(xs), min(ys), max(xs), max(ys)) if xs else (-1.27, -1.27, 1.27, 1.27)


def box_symbol(lib_id, ref, left=(), right=(), top=(), bottom=(), width=None, footprint="", datasheet=""):
    """Project symbol drawn the way a schematic reads: inputs left, outputs right, supplies top, ground bottom.
    Each side is a list of (number, name, electrical_type) or None for a gap. Pin numbers come from the datasheet."""
    name = lib_id.split(":")[1]; n = max(len(left), len(right), 1)
    w = width or max(20.32, 5.08 * (max(len(top), len(bottom)) + 1))
    w = round(w / 5.08) * 5.08; h = (n + 1) * 2.54; hx, hy = w / 2, round(h / 2 / 2.54) * 2.54
    eff = ["effects", ["font", ["size", "1.27", "1.27"]]]
    s = ["symbol", Q(lib_id), ["pin_names", ["offset", "1.016"]], ["in_bom", "yes"], ["on_board", "yes"]]
    for k, v, at, hide in (("Reference", ref, (-hx, hy + 1.27), 0), ("Value", name, (-hx, -hy - 1.27), 0), ("Footprint", footprint, (0, 0), 1), ("Datasheet", datasheet, (0, 0), 1)):
        e = ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left"]] + (["hide"] if hide else [])
        s.append(["property", Q(k), Q(v), ["at", f"{at[0]:.2f}", f"{at[1]:.2f}", "0"], e])
    s.append(["symbol", Q(name + "_0_1"), ["rectangle", ["start", f"{-hx:.2f}", f"{hy:.2f}"], ["end", f"{hx:.2f}", f"{-hy:.2f}"],
                                             ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]])
    u = ["symbol", Q(name + "_1_1")]
    def pin(p, x, y, ang):
        for i, num in enumerate(p[0] if isinstance(p[0], (tuple, list)) else (p[0],)):      # several numbers = stacked pins, as on KiCad's USB-C symbol
            u.append(["pin", p[2] if i == 0 else "passive", "line", ["at", f"{x:.2f}", f"{y:.2f}", str(ang)], ["length", "2.54"]] + (["hide"] if i else [])
                     + [["name", Q(p[1]), eff], ["number", Q(str(num)), eff]])
    for i, p in enumerate(left):
        if p: pin(p, -hx - 2.54, hy - (i + 1) * 2.54, 0)
    for i, p in enumerate(right):
        if p: pin(p, hx + 2.54, hy - (i + 1) * 2.54, 180)
    for lst, y, ang in ((top, hy + 2.54, 270), (bottom, -hy - 2.54, 90)):
        x0 = -(len(lst) - 1) * 5.08 / 2
        for i, p in enumerate(lst):
            if p: pin(p, round((x0 + i * 5.08) / 2.54) * 2.54, y, ang)
    s.append(u); CUSTOM[lib_id] = s
    return s


def power_symbol(net):
    """Power port for a rail KiCad's power library does not have (an isolated ground, a domain supply):
    KiCad's GND symbol for ground-like names, its VCC symbol otherwise, renamed so the port carries `net`."""
    base = libsym(("power:GNDREF" if net != "GND" else "power:GND") if "GND" in net else "power:VCC"); old = str(base[1]).split(":")[1]   # second ground: other glyph

    def ren(x):
        if isinstance(x, list):
            if x and x[0] == "property" and x[1] == "Value": return ["property", Q("Value"), Q(net)] + x[3:]
            if x and x[0] == "name": return ["name", Q(net)] + x[2:]
            if x and x[0] == "symbol" and isinstance(x[1], Q): return ["symbol", Q(str(x[1]).replace(old, net, 1))] + [ren(i) for i in x[2:]]
            return [ren(i) for i in x]
        return x
    s = ren(base); s[1] = Q("power:" + net); CUSTOM["power:" + net] = s
    return s


def first_prop(symdef, name):
    for p in find(symdef, "property"):
        if p[1] == name: return str(p[2])
    return ""


def crystal_gnd_bottom(lib_id="hwkit:Crystal_GND24_B"):
    """KiCad's Crystal_GND24 with both case grounds (pins 2 and 4) stacked at the bottom, so one ground port serves
    the case and nothing points up from the crystal. Same pin numbers as the KiCad symbol."""
    import copy
    if lib_id in CUSTOM: return CUSTOM[lib_id]
    base = copy.deepcopy(libsym("Device:Crystal_GND24")); name = lib_id.split(":")[1]
    s = ["symbol", Q(lib_id)] + [i for i in base[2:] if not (isinstance(i, list) and i[0] == "symbol")]
    for sub in find(base, "symbol"):
        sub = copy.deepcopy(sub); sub[1] = Q(str(sub[1]).replace("Crystal_GND24", name))
        keep = []
        for g in sub[2:]:
            if isinstance(g, list) and g[0] == "polyline":
                ys = [float(xy[2]) for xy in find(first(g, "pts"), "xy")]
                if min(ys) > 2.0: continue                                   # the top case-ground bracket and stub
            if isinstance(g, list) and g[0] == "pin" and str(first(g, "number")[1]) == "2":
                at = first(g, "at"); at[1:4] = ["0", "-5.08", "90"]; g.append("hide")
            keep.append(g)
        s.append(sub[:2] + keep)
    CUSTOM[lib_id] = s; return s
