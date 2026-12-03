"""Finish a board whose signals were routed by KiCadRoutingTools (see route_krt.sh): plane fan-out, planes, labels, rules.
Usage: route_finish.py <rev> <signals_routed.kicad_pcb>
(derived from the r3 routing run: signals before plane fan-out, wide-window retry, failures promoted on the next run.
Run repeatedly: python3 route_r3.py r3 ; each run reads build/prio_r3.json written by the previous one.)"""
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); KICAD = _os.path.join(HERE, "..", "hardware", "kicad"); BUILD = _os.path.join(HERE, "..", "build"); _os.makedirs(BUILD, exist_ok=True)
import pcbnew, sys, time, json, re
from route import Router, G
import design as D
MODE = sys.argv[3] if len(sys.argv) > 3 else "both"      # fanout-only | finish-only | zones-only | finish-nozones | both
SRC = sys.argv[2]; REV = sys.argv[1] if len(sys.argv) > 1 else "r3"; OUT = _os.path.join(KICAD, f"MPD_auto_{REV}")
import geom
GAPS = geom.GAPS
MM = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
NETS = json.load(open(_os.path.join(HERE, "netlist_expected.json")))
def dom(net):
    if net.startswith(("T_", "VTGT", "GND_TGT", "+3V3_TGT", "VSEC_TGT", "VLIM_TGT", "LIM_", "SEC2_", "LED_VTGT")): return "TGT"
    if net.startswith(("GND_CAN", "+5V_CAN", "VSEC_CAN", "SEC1_", "CAN_SHIELD", "LED_CAN_A")) or re.match(r"CAN[12]_(H|L|TM|TSW)$", net): return "CAN"
    return "USB"
b = pcbnew.LoadBoard(SRC)
R = Router(b, geom.W, geom.H, GAPS); log = {"pairs": {}, "fail": {}, "fanout_fail": {}}; t00 = time.time()
print("existing copper:", R.load_existing())
PLANES = {"GND": "USB", "GND_TGT": "TGT", "GND_CAN": "CAN", "+3V3": "USB", "VTGT": "TGT", "+5V_CAN": "CAN"}
for name in (PLANES if MODE in ("both", "fanout-only") else ()):
    f = R.fanout(name)
    if f: f = R.fanout(name, reach=44, only=set(f))
    if f: log["fanout_fail"][name] = f
print("fanout done", round(time.time() - t00), "s", {k: len(v) for k, v in log["fanout_fail"].items()}); sys.stdout.flush()
if MODE == "fanout-only":
    pcbnew.SaveBoard(OUT + "_fanout.kicad_pcb", b); print("fan-out only saved; fails", {k: len(v) for k, v in log["fanout_fail"].items()}); sys.exit(0)
# ---------------- planes, keep-outs
def zone(pts, layer=None, net=None, keepout=False):
    z = pcbnew.ZONE(b); ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(MM(x), MM(y))
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)]; z.SetLayerSet(ls)
    else:
        z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.2))
    b.Add(z)
POLY = {"USB": [(0.3, 0.3), (30, 0.3), (30, 14), (92, 14), (92, 28), (30, 28), (30, 53.7), (0.3, 53.7)], "TGT": [(34, 32), (92, 32), (92, 53.7), (34, 53.7)],
        "CAN": [(34, 0.3), (119.7, 0.3), (119.7, 53.7), (96, 53.7), (96, 10), (34, 10)]}
POLY = {k: [(geom.X(x), y) for x, y in v] for k, v in POLY.items()}
if MODE != "finish-nozones":
    for x1, y1, x2, y2 in GAPS: zone([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], keepout=True)
    for net, d in PLANES.items(): zone(POLY[d], pcbnew.In1_Cu if net.startswith("GND") else pcbnew.In2_Cu, net)
if MODE == "zones-only":
    pcbnew.SaveBoard(OUT + "_zones.kicad_pcb", b); sys.exit(0)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# ---------------- silkscreen: bottom test-point labels, top function labels
def text(t, x, y, layer, size=0.7, mirror=False, just=None):
    s = pcbnew.PCB_TEXT(b); s.SetText(t); s.SetPosition(V(x, y)); s.SetLayer(layer); s.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); s.SetTextThickness(MM(size * 0.16)); s.SetMirrored(mirror)
    if just is not None: s.SetHorizJustify(just)
    b.Add(s)
LEDNAME = {"LED_PWR_A": "PWR", "LED_VCP_A": "VCP", "LED_DAP_A": "DAP", "LED_DBG1_A": "D1", "LED_RX_A": "RX", "LED_TX_A": "TX", "LED_DBG2_A": "D2", "LED_VTGT_A": "VTGT", "LED_CAN_A": "5V"}
FIXED = {"SW1": "TGT|PRB", "SW2": "CAN1 LISTEN", "SW3": "CAN2 LISTEN", "SW4": "CAN1 TERM", "SW5": "CAN2 TERM", "SW6": "BOOTSEL", "SW7": "BOOT0", "J2": "CORTEX", "J3": "STDC14", "J4": "LEADS", "J8": "CAN1  H L G", "J9": "CAN2  H L G", "J6": "CAN2", "J7": "CAN2", "J5": "CAN1"}
for fp in b.GetFootprints():
    ref = fp.GetReference(); p = fp.GetPosition(); x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.5), MM(0.5))); fp.Reference().SetTextThickness(MM(0.08))
    if ref.startswith("TP"):
        fp.Reference().SetVisible(False); text(D.PARTS[ref]["value"], x, y + 1.25, pcbnew.B_SilkS, 0.6, True)
    elif ref in FIXED:
        dy = -3.4 if y > 27 else 3.4
        if ref.startswith("SW") and ref not in ("SW6", "SW7"): dy = 2.6 if y < 27 else -2.6
        if ref in ("J2", "J3", "J4"): dy = -5.4
        text(FIXED[ref], x + (3.5 if ref in ("J8", "J9") else 0), y + dy, pcbnew.F_SilkS, 0.7)
    elif D.PARTS.get(ref, {}).get("lib") == "Device:LED":
        nm = LEDNAME.get(D.PARTS[ref]["pins"]["A"])
        if nm: text(nm, x, y - 1.9 if y > 27 else y + 1.9, pcbnew.F_SilkS, 0.55)
text("MPD rev A", 16, 33.6, pcbnew.F_SilkS, 1.0)
pcbnew.SaveBoard(OUT + ".kicad_pcb", b)
b.BuildConnectivity(); _c = b.GetConnectivity(); _c.RecalculateRatsnest(); log["unconnected"] = _c.GetUnconnectedCount(False); print("KiCad unconnected:", log["unconnected"])
# ---------------- project rules
classes = [{"name": c, "clearance": 0.127, "track_width": 0.15, "via_diameter": 0.45, "via_drill": 0.2, "diff_pair_width": 0.25, "diff_pair_gap": 0.15, "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "diff_pair_via_gap": 0.25} for c in ("Default", "USB", "TGT", "CAN")]
pro = {"board": {"design_settings": {"rules": {"min_clearance": 0.127, "min_track_width": 0.127, "min_copper_edge_clearance": 0.2, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25, "min_via_diameter": 0.45, "min_via_annular_width": 0.1, "min_through_hole_diameter": 0.2, "min_silk_clearance": 0.0, "min_text_height": 0.4, "min_text_thickness": 0.06, "solder_mask_to_copper_clearance": 0.0},
       "rule_severities": {"silk_over_copper": "ignore", "silk_overlap": "ignore", "silk_edge_clearance": "ignore", "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore", "text_height": "ignore", "text_thickness": "ignore"}}},
       "meta": {"filename": f"MPD_auto_{REV}.kicad_pro", "version": 1},
       "net_settings": {"classes": classes, "meta": {"version": 3}, "netclass_patterns": [{"netclass": dom(n), "pattern": n} for n in sorted(NETS)]}}
json.dump(pro, open(OUT + ".kicad_pro", "w"), indent=1)
open(OUT + ".kicad_dru", "w").write('(version 1)\n(rule "domain isolation"\n  (condition "A.NetClass != B.NetClass && A.NetClass != \'Default\' && B.NetClass != \'Default\' && A.NetName != \'\' && B.NetName != \'\'")\n  (constraint clearance (min 4mm)))\n')
ntr = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"); nv = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
log.update(tracks=ntr, vias=nv, seconds=round(time.time() - t00)); json.dump(log, open(_os.path.join(BUILD, f"route_{REV}.json"), "w"))
print("tracks", ntr, "vias", nv, "| pairs", log["pairs"], "| failed nets", len(log["fail"]), sorted(log["fail"])[:40], "| fanout fails", {k: len(v) for k, v in log["fanout_fail"].items()})
