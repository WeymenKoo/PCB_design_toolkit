"""check-pcb: the owner's layout preferences as measurable rules (docs/STANDARD.md, "Layout rules").

Geometry and house style only. Electrical DRC stays with KiCad (`kicad-cli pcb drc`); this file never
claims a board is fab-ready.
"""
from .check_sch import Finding, REQ, REC, OPT, INFO, choice
from . import pcb as P, project



def check(path, cfg=None):
    cfg = project.load(path) if cfg is None else cfg; L = cfg.get("layout", {})
    fab = project.FABS[L.get("fab", "jlcpcb")]; MIN_PASSIVE = L.get("min_passive", "0402")
    b = P.Board(path); m = P.metrics(b); F = []
    parts = [f for f in b.footprints if not f["ref"].startswith("#")]

    small = [f"{f['ref']} {P.passive_size(f)}" for f in parts
             if P.passive_size(f) and P._IMP_RANK.get(P.passive_size(f), 99) < P._IMP_RANK[MIN_PASSIVE]]
    F.append(Finding("min-passive", REQ, f"Passives {MIN_PASSIVE} or larger", f"{len(small)} smaller", not small, small))

    tps = [f for f in parts if P.is_testpoint(f)]
    side = L.get("testpoints", "any"); want = {"bottom": "B.Cu", "top": "F.Cu"}.get(side)
    wrong = [f["ref"] for f in tps if want and f["layer"] != want]
    F.append(choice(Finding("tp-side", REQ, f"Test points on the declared side ({side})", f"{m['testpoints_bottom']}/{len(tps)} on bottom", not wrong, wrong),
                    cfg, "layout", "testpoints"))
    unl = [f["ref"] for f in tps if not P.tp_labelled(b, f)] if L.get("testpoint_labels", True) else []
    F.append(choice(Finding("tp-labelled", REQ, "Test points labelled with the net name on their silkscreen side",
                     f"{len(tps) - len(unl)}/{len(tps)} labelled", not unl, unl, "Label must be a silkscreen text on the test point's side equal to the net name within 5 mm."), cfg, "layout", "testpoint_labels"))

    leds = [f["ref"] for f in parts if f["ref"].upper().startswith(("D", "LED")) and "LED" in f["name"].upper()]
    F.append(Finding("leds", REC, "Debug, status and power LEDs fitted", f"{len(leds)} LEDs", len(leds) >= 2, leds[:6],
                     "Needs at least power + status; debug is firmware-driven and counted the same."))

    single = L.get("assembly", "single") == "single"
    F.append(choice(Finding("assembly", REC, f"Assembly sides as declared ({L.get('assembly', 'undeclared')})", f"{m['bottom_parts']} parts on bottom (test points excluded)",
                            not single or m["bottom_parts"] == 0, m["bottom_examples"] if single else []), cfg, "layout", "assembly"))

    bad_via = [f"{v['size']}/{v['drill']} at ({v['x']:.1f},{v['y']:.1f})" for v in b.vias
               if v["size"] < fab["via_size"] - 1e-6 or v["drill"] < fab["via_drill"] - 1e-6]
    F.append(Finding("via-fab", REQ, f"Vias at or above {fab['name']} no-surcharge {fab['via_size']}/{fab['via_drill']} mm",
                     f"{len(bad_via)} below", not bad_via, bad_via))
    F.append(Finding("via-set", REC, "One or two via sizes on the board", f"{len(m['via_sizes'])} sizes {m['via_sizes']}",
                     len(m["via_sizes"]) <= 2, []))
    thin = sorted({t["w"] for t in b.tracks if t["w"] < fab["track"] - 1e-6})
    F.append(Finding("track-fab", REQ, f"Tracks at or above {fab['track']} mm", f"{len(thin)} widths below", not thin, [str(w) for w in thin]))

    if b.tracks:
        F.append(Finding("width-set", REC, "Few track widths (one pitch per class)",
                         f"top 3 widths carry {m['top3_width_share']*100:.0f} % of segments ({m['width_count']} widths)",
                         m["top3_width_share"] >= 0.9, list(m["track_widths"])[3:],
                         "Owner's boards: 96-97 %."))
        odd = [f"{t['net'] or '?'} on {t['layer']} at ({t['x1']:.1f},{t['y1']:.1f})" for t in b.tracks if P._angle_class(t) == "any"]
        F.append(Finding("angles", REC, "Tracks at 0/45/90 degrees only (deliberate look)",
                         f"{m['angle_45_90_share']*100:.1f} % on 45/90", m["angle_45_90_share"] >= 0.99, odd,
                         "Owner's boards: 100 %."))
    return F, m


def report(path, as_json=False):
    import json
    F, m = check(path)
    if as_json:
        return json.dumps(dict(board=path, metrics=m, findings=[f.as_dict() for f in F]), indent=1)
    cfg = project.load(path)
    lines = [f"project choices: {cfg.get('_path', 'none (no hwkit.toml): choices reported as INFO')}", f"{path}: {m['layers']} layers, {m['parts']} parts, {m['tracks']} segments, {m['vias']} vias, size {m['size_mm']} mm"]
    for f in F:
        lines.append(f"  [{'INFO' if f.level == INFO else 'PASS' if f.ok else 'FAIL'}] {f.level:4s} {f.rid:12s} {f.title}: {f.measured}")
        if not f.ok and f.examples: lines.append("         e.g. " + ", ".join(map(str, f.examples[:5])))
    lines.append(f"  required rules failed: {sum(1 for f in F if f.level == REQ and not f.ok)}  (house style only; run KiCad DRC separately)")
    return "\n".join(lines)


def profile(paths):
    """Markdown table of metrics over several boards (the owner's own boards are the calibration set)."""
    keys = ["layers", "size_mm", "parts", "smallest_passive", "passive_sizes", "handsolder_share", "bottom_parts",
            "testpoints", "testpoints_bottom", "testpoints_labelled", "via_sizes", "signal_width", "top3_width_share", "angle_45_90_share"]
    ms = [P.metrics(P.Board(p)) for p in paths]
    out = ["| metric | " + " | ".join(m["board"] for m in ms) + " |", "|---" * (len(ms) + 1) + "|"]
    for k in keys:
        out.append(f"| {k} | " + " | ".join(str(m[k]) for m in ms) + " |")
    return "\n".join(out)
