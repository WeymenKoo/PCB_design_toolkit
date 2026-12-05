"""One command from a board file to a checked project: `python3 -m hwkit build <board.py>`.

The board file defines build() -> hwkit.draft.Design and BOARD (floorplan). This runs every stage and its gate,
writes the KiCad project to <board dir>/hardware, previews and report.md to <board dir>/docs, and returns non-zero
if a required gate fails. It never calls a board fab-ready: routing, silkscreen and KiCad ERC are later stages.
"""
import importlib.util, json, os, shutil, subprocess, sys
from . import check_sch, check_pcb, parity, project, preview


def _load(path):
    spec = importlib.util.spec_from_file_location("board_file", path); m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path))); spec.loader.exec_module(m); return m


def run(board_py):
    here = os.path.dirname(os.path.abspath(board_py)); hw = os.path.join(here, "hardware"); docs = os.path.join(here, "docs")
    os.makedirs(docs, exist_ok=True); m = _load(board_py); d = m.build(); d.write(hw)
    root = os.path.join(hw, d.name + ".kicad_sch"); cfg = project.load(root); rows = []; ok = True
    def gate(stage, name, passed, detail, required=True):
        nonlocal ok
        rows.append((stage, name, "PASS" if passed else ("FAIL" if required else "OPEN"), detail)); ok = ok and (passed or not required)
    unrouted = [u for sh in d.sheets for u in sh.unrouted]
    gate("schematic", "every net drawn", not unrouted, f"{len(unrouted)} connections the drafter could not draw")
    if parity.have_kicad():
        probs = parity.compare(d.netlist(), parity.kicad_netlist(root))
        gate("schematic", "drawn netlist = intended netlist (KiCad's own netlister)", not probs, f"{len(d.netlist())} nets, {len(probs)} mismatches" + ("".join("; " + p[:120] for p in probs[:3])))
    else: gate("schematic", "drawn netlist = intended netlist", False, "kicad-cli not installed: not run", required=False)
    F, st = check_sch.check(root, cfg); bad = [f for f in F if f.level == "REQ" and not f.ok]
    gate("schematic", "docs/STANDARD.md required rules", not bad, f"{len(bad)} failed" + "".join(f"; {f.rid}" for f in bad))
    gate("schematic", "wired, not one label per pin (limit 30 %)", st["label_only_pin_share"] <= 0.30, f"{st['label_only_pin_share'] * 100:.0f} % of pins reach their net only through a label")
    dec = next((f for f in F if f.rid == "decap-adjacent"), None)
    if dec: gate("schematic", "decoupling drawn at its pin (median limit 60 mm)", dec.ok, dec.measured)
    from . import look
    ov = [(sh.name, x) for sh in d.sheets for x in look.audit(sh)]
    gate("schematic", "look: nothing overlaps (text, wires, bodies, frames, title block)", not ov, f"{len(ov)} overlaps" + "".join(f"; {n}: {x}" for n, x in ov[:3]))
    gate("schematic", "KiCad ERC", False, "not run: needs KiCad 8 or newer (this sandbox has KiCad 7)", required=False)
    if shutil.which("kicad-cli"):
        pdf = os.path.join(docs, d.name + "_schematic.pdf"); subprocess.run(["kicad-cli", "sch", "export", "pdf", "-o", pdf, root], capture_output=True)
        if shutil.which("pdftoppm") and os.path.exists(pdf): subprocess.run(["pdftoppm", "-r", "110", "-png", pdf, os.path.join(docs, "sch")], capture_output=True)
    pcb_path = None
    try:
        from . import place
    except ImportError:
        place = None; gate("layout", "placement", False, "pcbnew not installed: not run", required=False)
    if place and hasattr(m, "BOARD"):
        P = place.Placer(d, m.BOARD); pcb_path = P.run(os.path.join(hw, d.name + ".kicad_pcb"), cfg)
        gate("layout", "every footprint placed", len(P.placed) == len(P.items) and not P.log, f"{len(P.placed)}/{len(P.items)} placed" + "".join("; " + l for l in P.log))
        gate("layout", "local layout", P.tracks > 0, f"{P.tracks} satellite-to-pin tracks, {P.vias} decoupling ground vias", required=False)
        G, met = check_pcb.check(pcb_path, cfg); bad = [f for f in G if f.level == "REQ" and not f.ok]
        gate("layout", "house and project layout rules (check-pcb)", not bad, f"{len(bad)} required failed" + "".join(f"; {f.rid}" for f in bad))
        counts, _ = place.drc(pcb_path)
        hard = {k: counts.get(k, 0) for k in ("courtyards_overlap", "clearance", "shorting_items", "copper_edge_clearance", "track_width", "hole_clearance", "solder_mask_bridge")}
        gate("layout", "KiCad DRC: overlaps, clearance, shorts, edge, class widths", not any(hard.values()), ", ".join(f"{k} {v}" for k, v in hard.items()))
        gate("layout", "routing", False, f"{counts.get('unconnected_items', 0)} connections open: routing is the next stage", required=False)
        silk = sum(v for k, v in counts.items() if k.startswith("silk"))
        gate("layout", "silkscreen", silk == 0, f"{silk} silkscreen findings: silkscreen stage not done", required=False)
        imp = [f"{r['name']} {r['width']} mm" + (" confirmed" if r["confirmed"] else " estimate") for r in P.impedance]
        gate("rules", "net classes, DRC rules and impedance table written", True, "; ".join(imp))
        gate("rules", "impedance widths confirmed with the fab calculator", all(r["confirmed"] for r in P.impedance), "record them in hwkit.toml [impedance.confirmed]", required=False)
        preview.render(pcb_path, os.path.join(docs, "layout_top.png"), "top"); preview.render(pcb_path, os.path.join(docs, "layout_bottom.png"), "bottom", 1100)
        json.dump(dict(drc=dict(counts), metrics=met), open(os.path.join(docs, "layout_metrics.json"), "w"), indent=1, default=str)
        for junk in (".kicad_prl", ".drc.rpt"):
            p = os.path.join(hw, d.name + junk)
            if junk == ".kicad_prl" and os.path.exists(p): os.remove(p)
    import csv
    def in_bom(q): return q.fp and not q.ref.startswith(("H", "FID", "TP")) and "SolderJumper" not in q.fp and "NetTie" not in q.fp
    bom = [q for q in sorted(d.parts(), key=lambda q: (q.ref.rstrip("0123456789"), int("0" + q.ref[len(q.ref.rstrip("0123456789")):]))) if in_bom(q)]
    missing = [q.ref for q in bom if not all(q.props.get(k) for k in ("Manufacturer", "MPN", "LCSC"))]
    gate("schematic", "every BoM part has Manufacturer, MPN and LCSC (JLCPCB) numbers", not missing, f"{len(bom) - len(missing)}/{len(bom)} numbered" + (f"; missing: {' '.join(missing[:12])}" if missing else ""))
    with open(os.path.join(docs, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Ref", "Value", "Footprint", "Manufacturer", "MPN", "LCSC", "Fitted"])
        for q in bom: w.writerow([q.ref, q.value, q.fp.split(":")[1], q.props.get("Manufacturer", ""), q.props.get("MPN", ""), q.props.get("LCSC", ""), "no" if q.dnp else "yes"])
    groups = {}
    for q in bom:
        if not q.dnp: groups.setdefault((q.value, q.fp.split(":")[1], q.props.get("LCSC", "")), []).append(q.ref)
    with open(os.path.join(docs, "bom_jlcpcb.csv"), "w", newline="") as f:      # JLCPCB assembly upload format
        w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for (v, fp, l), refs in groups.items(): w.writerow([v, ",".join(refs), fp, l])
    lines = [f"# Gate report: {d.title}", "", f"Generated by `python3 -m hwkit build` (hwkit {d.tool_version}). PASS/FAIL are required gates; OPEN marks a stage that is not done yet.", "",
             f"Parts: {len(d.parts())}. Sheets: {len(d.sheets)}. Schematic wires per part: {st['wires_per_part']}.", "", "| Stage | Gate | Result | Measured |", "|---|---|---|---|"]
    lines += [f"| {a} | {b} | **{c}** | {e} |" for a, b, c, e in rows]
    open(os.path.join(docs, "report.md"), "w").write("\n".join(lines) + "\n")
    return ok, rows


def main(argv):
    ok, rows = run(argv[0])
    for a, b, c, e in rows: print(f"  [{c:4s}] {a:9s} {b}: {e}")
    print("required gates:", "all passed" if ok else "FAILED")
    return 0 if ok else 1
