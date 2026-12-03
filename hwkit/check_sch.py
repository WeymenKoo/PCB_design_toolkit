"""Schematic style and intent checks, mapped to the owner's Altium Standard (docs/STANDARD.md).
Each rule returns a Finding: id, level (REQ/REC/OPT), what was measured, pass/fail, and examples to fix.
Pure file parsing: works on any KiCad version, needs no KiCad install."""
import re, math, statistics, collections
from . import sch as M

REQ, REC, OPT, INFO = "REQ", "REC", "OPT", "INFO"
NPREFIX = re.compile(r"(^|_)n(?=[A-Z0-9])")       # nRST, DRV_nFAULT: active-low n prefix


def choice(f, cfg, section, key):
    """Turn a rule into a project choice: checked only when hwkit.toml declares it, else INFO."""
    if key not in cfg.get(section, {}):
        f.level, f.ok = INFO, True
        f.note = (f.note + " " if f.note else "") + f"Project choice: set [{section}] {key} in hwkit.toml to check it."
    return f
RAIL = re.compile(r"^(\+[\dVv]|[+-]?\d+V\d*|V(BUS|CC|DD|SS|IN|BAT)\b|GND|AGND|DGND|PGND|VREF)", re.I)
GNDNAME = re.compile(r"GND", re.I)

class Finding:
    def __init__(s, rid, level, title, measured, ok, examples=(), note=""):
        s.rid, s.level, s.title, s.measured, s.ok, s.examples, s.note = rid, level, title, measured, ok, list(examples)[:8], note
    def as_dict(s): return dict(id=s.rid, level=s.level, title=s.title, measured=s.measured, ok=s.ok, examples=s.examples, note=s.note)

def _on(v, g): return abs(v / g - round(v / g)) < 1e-3

class _UF:
    def __init__(s): s.p = {}
    def f(s, x):
        s.p.setdefault(x, x)
        while s.p[x] != x: s.p[x] = s.p[s.p[x]]; x = s.p[x]
        return x
    def u(s, a, b): s.p[s.f(a)] = s.f(b)

def _key(x, y): return (round(x, 2), round(y, 2))

def _dir(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    return ((dx > 1e-3) - (dx < -1e-3), (dy > 1e-3) - (dy < -1e-3))

def sheet_graph(sh):
    """In-sheet connectivity. Returns (uf, degree per point, segments).
    Degree = number of distinct directions leaving a point (a straight wire split in two is degree 2, a T is 3),
    plus one per symbol with a pin there (stacked pins of one symbol count once)."""
    uf = _UF(); segs = []
    for w in sh.wires:
        pts = [(w[i], w[i + 1]) for i in range(0, len(w), 2)]
        for a, b in zip(pts, pts[1:]):
            segs.append((a, b)); uf.u(("P",) + _key(*a), ("P",) + _key(*b))
    dirs = collections.defaultdict(set)
    for a, b in segs:
        dirs[_key(*a)].add(_dir(a, b)); dirs[_key(*b)].add(_dir(b, a))
    juncs = {_key(*j) for j in sh.junctions}
    nodes = set(dirs) | {_key(p.x, p.y) for s in sh.symbols for p in s.pins} | {_key(l[2], l[3]) for l in sh.labels} | juncs
    for q in nodes:                                    # a wire END or pin on the middle of another wire joins it (T); a bare crossing only with a junction dot
        for a, b in segs:
            if _key(*a) == q or _key(*b) == q: continue
            if min(a[0], b[0]) - 1e-3 <= q[0] <= max(a[0], b[0]) + 1e-3 and min(a[1], b[1]) - 1e-3 <= q[1] <= max(a[1], b[1]) + 1e-3:
                if abs((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) < 1e-3:
                    uf.u(("P",) + q, ("P",) + _key(*a)); dirs[q] |= {_dir(q, a), _dir(q, b)}
    deg = collections.Counter({q: len(d) for q, d in dirs.items()})
    for s in sh.symbols:
        stacked = set()
        for p in s.pins:
            q = _key(p.x, p.y)
            if q not in stacked: deg[q] += 1; stacked.add(q)
            uf.u(("PIN", s.ref, p.number, id(s)), ("P",) + q)
    for l in sh.labels: uf.u(("L", l[0], l[1], l[2], l[3]), ("P",) + _key(l[2], l[3]))
    return uf, deg, segs

def check_sheets(sheets, root_name=None, cfg=None):
    cfg = cfg or {}; sc = cfg.get("schematic", {}); F = []; per = {}; act_n = []; act_b = []
    pts_all = pts_100 = pts_50 = 0; off_ex = []
    diag = []; four = []; glob_rail = []; glob_all = 0; lower = []; diffbad = []; values_dot = []; values_unit = []
    label_only = pins_total = 0; lone_ex = []; wires = parts = 0; gnd_rot = []; decap_d = []
    sheetnames = []; annot = []
    for sh in sheets:
        uf, deg, segs = sheet_graph(sh)
        real = [s for s in sh.symbols if not s.is_power]
        parts += len(real); wires += len(segs)
        # grid
        pts = [p for w in sh.wires for p in zip(w[0::2], w[1::2])] + [(s.x, s.y) for s in sh.symbols] + [(l[2], l[3]) for l in sh.labels] + [(p.x, p.y) for s in sh.symbols for p in s.pins]
        for x, y in pts:
            pts_all += 1; a = _on(x, M.GRID_STD) and _on(y, M.GRID_STD); b = _on(x, M.GRID_KICAD) and _on(y, M.GRID_KICAD)
            pts_100 += a; pts_50 += b
            if not b and len(off_ex) < 8: off_ex.append(f"{sh.name} ({x:.2f}, {y:.2f})")
        # geometry
        for a, b in segs:
            if abs(a[0] - b[0]) > 1e-3 and abs(a[1] - b[1]) > 1e-3: diag.append(f"{sh.name} ({a[0]:.1f},{a[1]:.1f})")
        for q, d in deg.items():
            if d >= 4: four.append(f"{sh.name} ({q[0]:.2f},{q[1]:.2f})")
        # labels
        for kind, text, x, y, _ in sh.labels:
            if kind == "global":
                glob_all += 1
                if RAIL.match(text): glob_rail.append(f"{sh.name}: {text}")
            base = re.sub(r"\{[^}]*\}", "", text)
            if NPREFIX.search(base): act_n.append(f"{sh.name}: {text}")
            if re.search(r"_B$", base): act_b.append(f"{sh.name}: {text}")
            if any(c.islower() for c in NPREFIX.sub(r"\1", base)): lower.append(f"{sh.name}: {text}")
            if re.search(r"(D[PM]|[+-]|_DP|_DM)$", base) and not re.search(r"_(P|N|H|L)$", base): diffbad.append(f"{sh.name}: {text}")
        # wired vs label-only pins
        groups = collections.defaultdict(lambda: {"pins": 0, "labels": 0, "power": 0})
        for s in sh.symbols:
            for p in s.pins:
                g = groups[uf.f(("PIN", s.ref, p.number, id(s)))]
                if s.is_power: g["power"] += 1
                else: g["pins"] += 1
        for l in sh.labels: groups[uf.f(("L", l[0], l[1], l[2], l[3]))]["labels"] += 1
        nc = {_key(x, y) for x, y in sh.no_connects}
        sheet_lone = 0; sheet_pins = 0
        for s in real:
            for p in s.pins:
                if _key(p.x, p.y) in nc: continue
                g = groups[uf.f(("PIN", s.ref, p.number, id(s)))]
                pins_total += 1; sheet_pins += 1
                if g["pins"] == 1 and g["power"] == 0 and g["labels"] >= 1:
                    label_only += 1; sheet_lone += 1
                    if len(lone_ex) < 8: lone_ex.append(f"{sh.name}: {s.ref}.{p.number}")
        # values
        for s in real:
            v = s.value.strip()
            if re.match(r"^\.\d", v) or re.search(r"[\s(]\.\d", v): values_dot.append(f"{s.ref}={v}")
            if re.match(r"^\d+(\.\d+)?\s*[pnuµmkKM]?\s*(F|Ω|ohm|Ohm|H)$", v): values_unit.append(f"{s.ref}={v}")
        # ground symbols drawn pointing down (angle 0 in KiCad's power library)
        for s in sh.symbols:
            if s.is_power and GNDNAME.search(s.value or s.lib_id) and int(s.angle) % 360 != 0: gnd_rot.append(f"{sh.name}: {s.ref} at {int(s.angle)} deg")
        # decoupling distance: 2-pin cap whose two pins sit on a rail and a ground, to nearest IC pin of that rail
        names = {}
        for s in sh.symbols:
            if s.is_power:
                for p in s.pins: names[uf.f(("PIN", s.ref, p.number, id(s)))] = s.value
        for l in sh.labels: names.setdefault(uf.f(("L", l[0], l[1], l[2], l[3])), l[1])
        ics = [s for s in real if len(s.pins) >= 8]
        for s in real:
            if not (s.ref.startswith("C") and len(s.pins) == 2): continue
            nm = [names.get(uf.f(("PIN", s.ref, p.number, id(s)))) for p in s.pins]
            if not all(nm) or not any(GNDNAME.search(n) for n in nm): continue
            rail = [n for n in nm if not GNDNAME.search(n)]
            if not rail: continue
            best = None
            for ic in ics:
                for p in ic.pins:
                    if names.get(uf.f(("PIN", ic.ref, p.number, id(ic)))) == rail[0]:
                        d = math.hypot(p.x - s.x, p.y - s.y); best = d if best is None or d < best else best
            if best is not None: decap_d.append((best, f"{sh.name}: {s.ref} {best:.0f} mm from {rail[0]} pin"))
        # sheet naming and annotation
        if sh.name and sh is not sheets[0]: sheetnames.append(sh.name)
        nums = [int(m.group(1)) for s in real for m in [re.match(r"^[A-Z]+(\d+)", s.ref)] if m]
        if nums: annot.append((sh.name, collections.Counter(n // 100 for n in nums).most_common(1)[0][1] / len(nums), len(set(n // 100 for n in nums))))
        per[sh.name] = dict(parts=len(real), wires=len(segs), labels=len(sh.labels), label_only_pins=sheet_lone, pins=sheet_pins)
    lo = label_only / pins_total if pins_total else 0.0
    F += [
        Finding("grid-100", OPT, "Everything on the 100 mil grid (Altium rule; informational in KiCad)", f"{pts_100}/{pts_all} points ({100 * pts_100 / max(1, pts_all):.1f} %)", pts_all and pts_100 / pts_all >= 0.99, [], "Owner's KiCad projects sit at 20-30 %% on 100 mil; the KiCad rule is off-grid (50 mil). 50 mil: %d/%d" % (pts_50, pts_all)),
        Finding("off-grid", REQ, "Nothing off KiCad's 50 mil grid (connection risk)", f"{pts_all - pts_50} points", pts_all == pts_50, off_ex),
        Finding("junction-3way", REQ, "Only three-way junctions", f"{len(four)} four-way points", not four, four),
        Finding("no-diagonals", REQ, "No diagonal wires", f"{len(diag)} diagonal segments", not diag, diag),
        Finding("rails-as-ports", REQ, "Rails use power ports, not labels", f"{len(glob_rail)} rail labels", not glob_rail, glob_rail),
        Finding("net-uppercase", REQ, "Net and port names uppercase", f"{len(lower)} names", not lower, lower),
        Finding("leading-decimal", REQ, "No leading decimal in values (.1u)", f"{len(values_dot)} values", not values_dot, values_dot),
        Finding("diff-suffix", REQ, "Differential nets end _P/_N or _H/_L", f"{len(diffbad)} names", not diffbad, diffbad),
        Finding("wired-not-labelled", REC, "Pins wired to their circuit, not one label per pin", f"{label_only}/{pins_total} pins reach their net only through a label ({100 * lo:.0f} %)", lo <= 0.30, lone_ex,
                "Limit 30 %: owner's sheets 1-27 %, LibreVNA 12 %, generated pilot 96 % (calibration 2026-12-03)."),
        Finding("global-labels", REC, "Hierarchy with local labels and ports, few global labels", f"{glob_all} global labels", glob_all <= 5 * max(1, len(sheets)), []),
        Finding("gnd-down", REC, "Ground symbols point down", f"{len(gnd_rot)} rotated", not gnd_rot, gnd_rot),
        choice(Finding("value-units", REC, "Value notation as declared (" + ("100nF" if sc.get("value_units") else "100n") + ")", f"{len(values_unit)} values carry units", not values_unit or sc.get("value_units") is True, [] if sc.get("value_units") else values_unit), cfg, "schematic", "value_units"),
        choice(Finding("sheet-prefix", REC, "Sheet names start with a number" + ("" if sc.get("sheet_numbers", True) else " (declared off)"), f"{sum(1 for n in sheetnames if re.match(r'^\d', n))}/{len(sheetnames)}", sc.get("sheet_numbers") is False or all(re.match(r"^\d", n) for n in sheetnames), [n for n in sheetnames if not re.match(r"^\d", n)]), cfg, "schematic", "sheet_numbers"),
        Finding("annotation-by-sheet", REC, "References numbered by sheet (2xx on sheet 2)", f"{sum(1 for a in annot if a[1] >= 0.9)}/{len(annot)} sheets use one hundreds block", all(a[1] >= 0.9 for a in annot) and len({a[0] for a in annot}) == len(annot), [f"{a[0]}: {a[2]} blocks" for a in annot if a[1] < 0.9]),
    ]
    want = sc.get("active_low")
    wrong = act_b if want and want.lstrip("_").lower().startswith("n") else act_n
    F.append(choice(Finding("active-low", REC, f"Active-low names use one style ({want or 'undeclared'})",
                            f"{len(act_n)} n-prefix, {len(act_b)} _B suffix", not wrong, wrong), cfg, "schematic", "active_low"))
    if decap_d:
        med = statistics.median(d for d, _ in decap_d); far = [e for d, e in sorted(decap_d, reverse=True) if d > 100]
        F.append(Finding("decap-adjacent", REC, "Decoupling drawn next to the power pin it serves", f"median {med:.0f} mm (limit 60), {len(far)} caps > 100 mm", med <= 60, far,
                         "Owner's sheets: median 29-49 mm; generated pilot 152 mm (calibration 2026-12-03)."))
    stats = dict(sheets=len(sheets), parts=parts, wires=wires, wires_per_part=round(wires / max(1, parts), 2), label_only_pin_share=round(lo, 3), per_sheet=per)
    return F, stats

def check(root_path, cfg=None):
    from . import project
    return check_sheets(M.load_hierarchy(root_path), cfg=project.load(root_path) if cfg is None else cfg)
