"""Full routing run: pairs, critical nets, plane fan-out, remaining nets, planes, labels, project rules."""
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); KICAD = _os.path.join(HERE, "..", "hardware", "kicad"); BUILD = _os.path.join(HERE, "..", "build"); _os.makedirs(BUILD, exist_ok=True)
import pcbnew, sys, time, json, re
from route import Router, G
import design as D
SRC = _os.path.join(KICAD, "MPD_place_a.kicad_pcb"); REV = sys.argv[1] if len(sys.argv) > 1 else "r2"; OUT = _os.path.join(KICAD, f"MPD_auto_{REV}")
GAPS = [(30, 0, 34, 14), (30, 10, 96, 14), (92, 10, 96, 54), (30, 28, 92, 32), (30, 28, 34, 54)]
MM = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
NETS = json.load(open(_os.path.join(HERE, "netlist_expected.json")))
def dom(net):
    if net.startswith(("T_", "VTGT", "GND_TGT", "+3V3_TGT", "VSEC_TGT", "VLIM_TGT", "LIM_", "SEC2_", "LED_VTGT")): return "TGT"
    if net.startswith(("GND_CAN", "+5V_CAN", "VSEC_CAN", "SEC1_", "CAN_SHIELD", "LED_CAN_A")) or re.match(r"CAN[12]_(H|L|TM|TSW)$", net): return "CAN"
    return "USB"
b = pcbnew.LoadBoard(SRC); R = Router(b, 120.0, 54.0, GAPS); log = {"pairs": {}, "fail": {}, "fanout_fail": {}}; t00 = time.time()
PLANES = {"GND": "USB", "GND_TGT": "TGT", "GND_CAN": "CAN", "+3V3": "USB", "VTGT": "TGT", "+5V_CAN": "CAN"}
W40 = {"VBUS", "+3V3_TGT", "VTGT_PROBE", "VSEC_CAN", "VSEC_TGT", "VLIM_TGT", "LIM_E", "PP1_A", "PP1_B", "PP2_A", "PP2_B", "SEC1_A", "SEC1_B", "SEC2_A", "SEC2_B"}
W25 = {"+1V1", "HUB_3V3"}
done = set()
def rt(name, w, layers=(0, 1), mate=None):
    ok, fails = R.route(name, w, layers, mate)
    if not ok and layers == (0,): ok, fails = R.route(name, w, (0, 1), mate)
    if fails: log["fail"][name] = fails
    done.add(name); return ok
for p, n in (("USB_DP", "USB_DM"), ("RP_USB_DP_H", "RP_USB_DM_H"), ("RP_USB_DP", "RP_USB_DM"), ("ST_USB_DP", "ST_USB_DM"), ("CAN1_H", "CAN1_L"), ("CAN2_H", "CAN2_L")):
    ok = R.pair(p, n, 0.25, 0); log["pairs"][p] = ok
    rt(p, 0.25, (0, 1)); rt(n, 0.25, (0, 1), None if ok else p)
for name in ("HUB_XI", "HUB_XO", "RP_XIN", "RP_XOUT", "RP_XOUT_X", "ST_OSC_IN", "ST_OSC_OUT"): rt(name, 0.15, (0,))
for name in ("PP1_A", "PP1_B", "PP2_A", "PP2_B", "SEC1_A", "SEC1_B", "SEC2_A", "SEC2_B", "VSEC_CAN", "VSEC_TGT", "LIM_E", "VLIM_TGT"): rt(name, 0.4, (0,))
for name in ("LIM_B", "CAN1_TM", "CAN1_TSW", "CAN2_TM", "CAN2_TSW"): rt(name, 0.25 if name.startswith("CAN") else 0.15, (0,))
print("critical done", round(time.time() - t00), "s", "pairs", log["pairs"]); sys.stdout.flush()
for name in PLANES:
    f = R.fanout(name)
    if f: log["fanout_fail"][name] = f
    done.add(name)
print("fanout done", round(time.time() - t00), "s", {k: len(v) for k, v in log["fanout_fail"].items()}); sys.stdout.flush()
def span(n):
    pts = [p[2] for p in R.padcells.get(R.net(n), [])]
    return (max(p[0] for p in pts) - min(p[0] for p in pts)) + (max(p[1] for p in pts) - min(p[1] for p in pts)) if len(pts) > 1 else 0
rest = sorted([n for n in NETS if n not in done], key=span)
for name in rest: rt(name, 0.4 if name in W40 else 0.25 if name in W25 else 0.15, (0, 1))
print("signals done", round(time.time() - t00), "s"); sys.stdout.flush()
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
for x1, y1, x2, y2 in GAPS: zone([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], keepout=True)
for net, d in PLANES.items(): zone(POLY[d], pcbnew.In1_Cu if net.startswith("GND") else pcbnew.In2_Cu, net)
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
# ---------------- project rules
classes = [{"name": c, "clearance": 0.15, "track_width": 0.15, "via_diameter": 0.6, "via_drill": 0.3, "diff_pair_width": 0.25, "diff_pair_gap": 0.15, "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "diff_pair_via_gap": 0.25} for c in ("Default", "USB", "TGT", "CAN")]
pro = {"board": {"design_settings": {"rules": {"min_clearance": 0.127, "min_track_width": 0.127, "min_copper_edge_clearance": 0.25, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25, "min_via_diameter": 0.45, "min_via_annular_width": 0.1, "min_through_hole_diameter": 0.2, "min_silk_clearance": 0.0, "min_text_height": 0.4, "min_text_thickness": 0.06, "solder_mask_to_copper_clearance": 0.0},
       "rule_severities": {"silk_over_copper": "ignore", "silk_overlap": "ignore", "silk_edge_clearance": "ignore", "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore", "text_height": "ignore", "text_thickness": "ignore"}}},
       "meta": {"filename": f"MPD_auto_{REV}.kicad_pro", "version": 1},
       "net_settings": {"classes": classes, "meta": {"version": 3}, "netclass_patterns": [{"netclass": dom(n), "pattern": n} for n in sorted(NETS)]}}
json.dump(pro, open(OUT + ".kicad_pro", "w"), indent=1)
open(OUT + ".kicad_dru", "w").write('(version 1)\n(rule "domain isolation"\n  (condition "A.NetClass != B.NetClass && A.NetClass != \'Default\' && B.NetClass != \'Default\'")\n  (constraint clearance (min 4mm)))\n')
ntr = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"); nv = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
log.update(tracks=ntr, vias=nv, seconds=round(time.time() - t00)); json.dump(log, open(_os.path.join(BUILD, f"route_{REV}.json"), "w"))
print("tracks", ntr, "vias", nv, "| pairs", log["pairs"], "| failed nets", len(log["fail"]), sorted(log["fail"])[:40], "| fanout fails", {k: len(v) for k, v in log["fanout_fail"].items()})
