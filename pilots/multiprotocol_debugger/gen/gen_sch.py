"""Generate the KiCad schematic (v7 format) from design.py. Connectivity is by global label on every pin."""
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); KICAD = _os.path.join(HERE, "..", "hardware", "kicad"); BUILD = _os.path.join(HERE, "..", "build"); _os.makedirs(BUILD, exist_ok=True)
import math, os, uuid, sys, json
from collections import defaultdict
from sx import *
import design as D
OUT = sys.argv[1] if len(sys.argv) > 1 else KICAD
os.makedirs(OUT, exist_ok=True)
NS = uuid.UUID("6f1f2c0e-0000-4000-8000-4d5044000001")
U = lambda *k: str(uuid.uuid5(NS, "/".join(map(str, k))))
ROOT = U("root")
EFF = '(effects (font (size 1.27 1.27))'
# ---------------- custom symbols
def box_symbol(name, ref, left, right, w=20.32, fp=""):
    """left/right: list of (number, name, type) or None for a gap."""
    n = max(len(left), len(right)); h = (n + 1) * 2.54; top = h / 2
    s = ['symbol', Q("MPD:" + name), ['pin_names', ['offset', '1.016']], ['in_bom', 'yes'], ['on_board', 'yes']]
    for k, v, at in (("Reference", ref, (-w/2, top + 1.27)), ("Value", name, (-w/2, -top - 1.27)), ("Footprint", fp, (0, 0)), ("Datasheet", "", (0, 0))):
        e = ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left']]
        if k in ("Footprint", "Datasheet"): e.append('hide')
        s.append(['property', Q(k), Q(v), ['at', f"{at[0]:.2f}", f"{at[1]:.2f}", '0'], e])
    s.append(['symbol', Q(name + "_0_1"), ['rectangle', ['start', f"{-w/2:.2f}", f"{top:.2f}"], ['end', f"{w/2:.2f}", f"{-top:.2f}"],
              ['stroke', ['width', '0.254'], ['type', 'default']], ['fill', ['type', 'background']]]])
    u = ['symbol', Q(name + "_1_1")]
    for side, lst, x, ang in (("l", left, -w/2 - 2.54, 0), ("r", right, w/2 + 2.54, 180)):
        for i, p in enumerate(lst):
            if p is None: continue
            y = top - (i + 1) * 2.54
            u.append(['pin', p[2], 'line', ['at', f"{x:.2f}", f"{y:.2f}", str(ang)], ['length', '2.54'],
                      ['name', Q(p[1]), ['effects', ['font', ['size', '1.27', '1.27']]]], ['number', Q(str(p[0])), ['effects', ['font', ['size', '1.27', '1.27']]]]])
    s.append(u); return s
CUSTOM = {
 "MPD:ISO1042DW": box_symbol("ISO1042DW", "U", [(1, "VCC1", "power_in"), None, (3, "TXD", "input"), (5, "RXD", "output"), None, (4, "NC", "no_connect"), (6, "NC", "no_connect"), (7, "NC", "no_connect"), None, (2, "GND1", "power_in"), (8, "GND1", "power_in")],
    [(16, "VCC2", "power_in"), (11, "VCC2", "power_in"), None, (13, "CANH", "bidirectional"), (12, "CANL", "bidirectional"), None, (14, "NC", "no_connect"), None, (9, "GND2", "power_in"), (10, "GND2", "power_in"), (15, "GND2", "power_in")], fp=D.FP["soic16w"]),
 "MPD:XFMR_PP_1CT_1CT": box_symbol("XFMR_PP_1CT_1CT", "T", [(1, "P1", "passive"), (2, "PCT", "passive"), (3, "P2", "passive")], [(6, "S1", "passive"), (5, "SCT", "passive"), (4, "S2", "passive")], w=15.24, fp="MPD:Transformer_Wuerth_760390014"),
}
def symdef(lid): return CUSTOM[lid] if lid in CUSTOM else libsym(lid)
VERT2 = {"Device:R", "Device:C"}
# ---------------- resolve pins
def resolve(part):
    d = symdef(part["lib"]); ps = pins(d); want = dict(part["pins"]); m = {}
    for p in ps:
        if p["number"] in want: m[p["number"]] = want[p["number"]]
    used = set(k for k in want if any(p["number"] == k for p in ps))
    for p in ps:
        if p["number"] in m: continue
        if p["name"] in want: m[p["number"]] = want[p["name"]]; used.add(p["name"])
    miss = [f'{p["number"]}={p["name"]}' for p in ps if p["number"] not in m]
    extra = [k for k in want if k not in used]
    assert not miss and not extra, f'{part["ref"]} {part["lib"]}: unassigned {miss} unknown {extra}'
    return d, ps, m
# ---------------- geometry
def xf(px, py, rot):
    c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    return (px * c - py * s, -(px * s + py * c))           # sheet-relative
def outward(ang, rot):
    a = math.radians(ang + rot); return (-round(math.cos(a)), round(math.sin(a)))
LAB = {(1, 0): (0, "left"), (-1, 0): (180, "right"), (0, -1): (90, "left"), (0, 1): (270, "right")}
g = lambda v: f"{round(v / 1.27) * 1.27:.2f}"
class Sheet:
    def __init__(s, key, title, page):
        s.key, s.title, s.page, s.items, s.libs, s.uuid = key, title, page, [], {}, U("sheet", key)
    def place(s, part, x, y, rot, d, ps, m):
        s.libs[part["lib"]] = d; ref = part["ref"]; x, y = float(g(x)), float(g(y))
        xs = [xf(p["x"], p["y"], rot)[0] for p in ps] or [0]; ys = [xf(p["x"], p["y"], rot)[1] for p in ps] or [0]
        hide = lambda k: " hide" if k in ("Footprint", "Datasheet", "LCSC", "MPN") else ""
        props = [("Reference", ref, x + min(xs), y + min(ys) - 3.2 if len(ps) > 2 else y - 2.3), ("Value", part["value"], x + min(xs), y + max(ys) + 3.2 if len(ps) > 2 else y + 2.3),
                 ("Footprint", part["fp"], x, y), ("Datasheet", "", x, y), ("LCSC", part["lcsc"], x, y), ("MPN", part["mpn"], x, y)]
        if len(ps) == 2: props[0] = ("Reference", ref, x - 2.5, y - 2.0); props[1] = ("Value", part["value"], x + 2.5, y - 2.0)
        pr = "".join(f'\n    (property "{k}" "{v}" (at {a:.2f} {b:.2f} 0) {EFF} (justify left){hide(k)}))' for k, v, a, b in props)
        pn = "".join(f'\n    (pin "{p["number"]}" (uuid {U(s.key, ref, "pin", p["number"])}))' for p in ps)
        s.items.append(f'  (symbol (lib_id "{part["lib"]}") (at {x:.2f} {y:.2f} {rot}) (unit 1) (in_bom {"no" if ref.startswith(("#", "H", "TP")) else "yes"}) (on_board yes) (dnp {"yes" if part.get("dnp") else "no"}) (uuid {U(s.key, ref)}){pr}{pn}'
                       f'\n    (instances (project "MPD" (path "/{ROOT}/{s.uuid}" (reference "{ref}") (unit 1)))))')
        for p in ps:
            ex, ey = xf(p["x"], p["y"], rot); ex += x; ey += y; net = m[p["number"]]
            if net == D.NC:
                s.items.append(f'  (no_connect (at {ex:.4f} {ey:.4f}) (uuid {U(s.key, ref, "nc", p["number"])}))'); continue
            dx, dy = outward(p["ang"], rot); lx, ly = ex + dx * 2.54, ey + dy * 2.54; ang, just = LAB[(dx, dy)]
            s.items.append(f'  (wire (pts (xy {ex:.4f} {ey:.4f}) (xy {lx:.4f} {ly:.4f})) (stroke (width 0) (type default)) (uuid {U(s.key, ref, "w", p["number"])}))')
            s.items.append(f'  (global_label "{net}" (shape passive) (at {lx:.4f} {ly:.4f} {ang}) {EFF} (justify {just})) (uuid {U(s.key, ref, "gl", p["number"])})'
                           f'\n    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) {EFF} hide)))')
    def write(s, paper):
        libs = "\n".join("    " + dump(d, 2) for d in s.libs.values())
        tb = f'  (title_block (title "MPD - {s.title}") (date "2026-11-26") (rev "A") (company "Multiprotocol Debugger") (comment 1 "Generated from design.py; connectivity is by global label"))'
        open(f"{OUT}/{s.key}.kicad_sch", "w").write(f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {s.uuid})\n  (paper "{paper}")\n{tb}\n  (lib_symbols\n{libs}\n  )\n' + "\n".join(s.items) + "\n)\n")
# ---------------- build
resolved = {r: resolve(p) for r, p in D.PARTS.items()}
ptype = {(r, p["number"]): p["type"] for r, (d, ps, m) in resolved.items() for p in ps}
netpins = defaultdict(list)
for r, (d, ps, m) in resolved.items():
    for p in ps:
        if m[p["number"]] != D.NC: netpins[m[p["number"]]].append((r, p["number"]))
need_flag = [n for n, pl in netpins.items() if any(ptype[x] == "power_in" for x in pl) and not any(ptype[x] == "power_out" for x in pl)]
flag_sheet = {}
for n in need_flag: flag_sheet[n] = D.PARTS[netpins[n][0][0]]["sheet"]
PAPER = {"A3": (420, 297), "A2": (594, 420)}
sheets = []
for page, (key, title) in enumerate(D.SHEETS, 2):
    S = Sheet(key, title, page); parts = [p for p in D.PARTS.values() if p["sheet"] == key]
    flags = [n for n in need_flag if flag_sheet[n] == key]
    for i, n in enumerate(flags):
        parts.append(dict(ref=f"#FLG{len(sheets)*10+i+1:02d}", lib="power:PWR_FLAG", value="PWR_FLAG", fp="", sheet=key, pins={"1": n}, lcsc="", mpn="", dnp=False))
    for p in parts:
        if p["ref"].startswith("#"): resolved[p["ref"]] = resolve(p)
    big = [p for p in parts if len(resolved[p["ref"]][1]) > 2 or len(resolved[p["ref"]][1]) == 0]
    small = [p for p in parts if p not in big]
    def bbox(p, rot):
        ps = resolved[p["ref"]][1]
        if not ps: return (-5, 5, -5, 5, False, False)
        pts = [xf(q["x"], q["y"], rot) for q in ps]; outs = [outward(q["ang"], rot) for q in ps]
        return (min(a for a, b in pts), max(a for a, b in pts), min(b for a, b in pts), max(b for a, b in pts), any(o[0] for o in outs), any(o[1] for o in outs))
    for paper in ("A3", "A2"):
        W, H = PAPER[paper]; S.items, S.libs = [], {}; x, y, rowh, ok = 15, 22, 0, True
        for p in big:
            x0, x1, y0, y1, hz, vt = bbox(p, 0); mx = 30 if hz else 8; my = 30 if vt else 8
            w, h = (x1 - x0) + 2 * mx, (y1 - y0) + 2 * my
            if x + w > W - 15: x, y, rowh = 15, y + rowh, 0
            S.place(p, x + mx - x0, y + my - y0, 0, *resolved[p["ref"]]); x += w; rowh = max(rowh, h)
        y += rowh + 6; cw, ch = 60, 7.62; ncol = int((W - 30) // cw)
        for i, p in enumerate(small):
            rot = 90 if p["lib"] in VERT2 else 0
            if p["lib"] in ("power:PWR_FLAG", "Connector:TestPoint"): rot = 90
            S.place(p, 15 + 30 + (i % ncol) * cw, y + (i // ncol) * ch, rot, *resolved[p["ref"]])
        if y + (len(small) // ncol + 1) * ch < H - 12: break
    S.write(paper); sheets.append(S); print(key, paper, len(parts), "symbols")
# ---------------- root
it = []
for i, S in enumerate(sheets):
    x, y = 30 + (i % 3) * 90, 50 + (i // 3) * 50
    it.append(f'  (sheet (at {x} {y}) (size 70 25) (fields_autoplaced) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0)) (uuid {S.uuid})'
              f'\n    (property "Sheetname" "{S.title}" (at {x} {y - 0.7} 0) {EFF} (justify left bottom)))'
              f'\n    (property "Sheetfile" "{S.key}.kicad_sch" (at {x} {y + 25.6} 0) {EFF} (justify left top)))'
              f'\n    (instances (project "MPD" (path "/{ROOT}" (page "{S.page}")))))')
notes = ["Multiprotocol Debugger (MPD) rev A", "USB-C -> CH334R hub -> RP2040 (CMSIS-DAP: SWD, JTAG, UART) and STM32G0B1 (2x CAN FD, gs_usb)",
         "Three ground domains: GND (USB), GND_TGT (debug target), GND_CAN (CAN bus). 4 mm isolation rule on every barrier.",
         "All nets are global labels; net names match design.py and the PCB."]
for i, t in enumerate(notes): it.append(f'  (text "{t}" (at 30 {20 + i * 5} 0) (effects (font (size {2.0 if i == 0 else 1.5} {2.0 if i == 0 else 1.5})) (justify left bottom)) (uuid {U("note", i)}))')
open(f"{OUT}/MPD.kicad_sch", "w").write(f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {ROOT})\n  (paper "A4")\n  (title_block (title "MPD - Multiprotocol Debugger") (date "2026-11-26") (rev "A"))\n  (lib_symbols)\n'
    + "\n".join(it) + '\n  (sheet_instances (path "/" (page "1")))\n)\n')
open(f"{OUT}/MPD.kicad_sym", "w").write("(kicad_symbol_lib (version 20220914) (generator mpd_gen)\n" + "\n".join("  " + dump(['symbol', Q(d[1].split(":")[1])] + d[2:], 1) for d in CUSTOM.values()) + "\n)\n")
open(f"{OUT}/sym-lib-table", "w").write('(sym_lib_table\n  (lib (name "MPD")(type "KiCad")(uri "${KIPRJMOD}/MPD.kicad_sym")(options "")(descr "MPD project symbols"))\n)\n')
open(f"{OUT}/fp-lib-table", "w").write('(fp_lib_table\n  (lib (name "MPD")(type "KiCad")(uri "${KIPRJMOD}/MPD.pretty")(options "")(descr "MPD project footprints"))\n)\n')
if not os.path.exists(f"{OUT}/MPD.kicad_pro"): json.dump({"meta": {"filename": "MPD.kicad_pro", "version": 1}}, open(f"{OUT}/MPD.kicad_pro", "w"))
json.dump({n: sorted(v) for n, v in netpins.items()}, open(_os.path.join(HERE, "netlist_expected.json"), "w"))
print("flags:", need_flag)
