"""Tier A: scripted critical nets on the chosen placement."""
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); KICAD = _os.path.join(HERE, "..", "hardware", "kicad"); BUILD = _os.path.join(HERE, "..", "build"); _os.makedirs(BUILD, exist_ok=True)
import pcbnew, sys, time, json
from route import Router
SRC, OUT = _os.path.join(KICAD, "MPD_place_a.kicad_pcb"), _os.path.join(KICAD, "MPD_auto_r1.kicad_pcb")
GAPS = [(30, 0, 34, 14), (30, 10, 96, 14), (92, 10, 96, 54), (30, 28, 92, 32), (30, 28, 34, 54)]
b = pcbnew.LoadBoard(SRC); t0 = time.time(); R = Router(b, 120.0, 54.0, GAPS); print("maps built", round(time.time() - t0, 1), "s")
PLAN = [  # (net, width, layers, pair-mate)
 ("USB_DP", 0.25, (0,), None), ("USB_DM", 0.25, (0,), "USB_DP"),
 ("RP_USB_DP_H", 0.25, (0,), None), ("RP_USB_DM_H", 0.25, (0,), "RP_USB_DP_H"), ("RP_USB_DP", 0.25, (0,), None), ("RP_USB_DM", 0.25, (0,), "RP_USB_DP"),
 ("ST_USB_DP", 0.25, (0,), None), ("ST_USB_DM", 0.25, (0,), "ST_USB_DP"),
 ("HUB_XI", 0.15, (0,), None), ("HUB_XO", 0.15, (0,), None), ("RP_XIN", 0.15, (0,), None), ("RP_XOUT", 0.15, (0,), None), ("RP_XOUT_X", 0.15, (0,), None),
 ("ST_OSC_IN", 0.15, (0,), None), ("ST_OSC_OUT", 0.15, (0,), None),
 ("PP1_A", 0.4, (0,), None), ("PP1_B", 0.4, (0,), None), ("PP2_A", 0.4, (0,), None), ("PP2_B", 0.4, (0,), None),
 ("SEC1_A", 0.4, (0,), None), ("SEC1_B", 0.4, (0,), None), ("SEC2_A", 0.4, (0,), None), ("SEC2_B", 0.4, (0,), None),
 ("VSEC_CAN", 0.4, (0,), None), ("VSEC_TGT", 0.4, (0,), None), ("LIM_E", 0.4, (0,), None), ("LIM_B", 0.15, (0,), None), ("VLIM_TGT", 0.4, (0,), None),
 ("CAN1_H", 0.25, (0,), None), ("CAN1_L", 0.25, (0,), "CAN1_H"), ("CAN2_H", 0.25, (0,), None), ("CAN2_L", 0.25, (0,), "CAN2_H"),
 ("CAN1_TM", 0.25, (0,), None), ("CAN1_TSW", 0.25, (0,), None), ("CAN2_TM", 0.25, (0,), None), ("CAN2_TSW", 0.25, (0,), None),
]
res = {}
for name, w, layers, mate in PLAN:
    t = time.time(); ok, fails = R.route(name, w, layers, mate)
    if not ok: ok, fails = R.route(name, w, (0, 1), mate)
    res[name] = fails
    print(f"{name:12s} {'ok ' if ok else 'FAIL'} {round(time.time() - t, 1)}s {fails if fails else ''}")
pcbnew.SaveBoard(OUT, b); json.dump(res, open(_os.path.join(BUILD, "route_a.json"), "w"))
print("tracks", len(b.GetTracks()), "failed nets", [k for k, v in res.items() if v])
