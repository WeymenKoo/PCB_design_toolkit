import json, math, sys
IMPULSE_SERIES = [330, 500, 800, 1500, 2500, 4000, 6000, 8000, 12000]
F1 = {50: [330, 500, 800, 1500], 100: [500, 800, 1500, 2500], 150: [800, 1500, 2500, 4000],
      300: [1500, 2500, 4000, 6000], 600: [2500, 4000, 6000, 8000], 1000: [4000, 6000, 8000, 12000]}
OVC_IDX = {"I": 0, "II": 1, "III": 2, "IV": 3}
F2 = [(0.33, 0.01), (0.40, 0.02), (0.50, 0.04), (0.60, 0.06), (0.80, 0.10), (1.0, 0.15),
      (1.2, 0.25), (1.5, 0.5), (2.0, 1.0), (2.5, 1.5), (3.0, 2.0), (4.0, 3.0), (5.0, 4.0),
      (6.0, 5.5), (8.0, 8.0), (10.0, 11.0), (12.0, 14.0)]
PD_MIN_CL = {1: 0.0, 2: 0.2, 3: 0.8}
F4 = [
 (10,   [0.025, 0.04, 0.08, 0.40, 0.40, 0.40, 1.00, 1.00, 1.00]),
 (12.5, [0.025, 0.04, 0.09, 0.42, 0.42, 0.42, 1.05, 1.05, 1.05]),
 (16,   [0.025, 0.04, 0.10, 0.45, 0.45, 0.45, 1.10, 1.10, 1.10]),
 (20,   [0.025, 0.04, 0.11, 0.48, 0.48, 0.48, 1.20, 1.20, 1.20]),
 (25,   [0.025, 0.04, 0.125, 0.50, 0.50, 0.50, 1.25, 1.25, 1.25]),
 (32,   [0.025, 0.04, 0.14, 0.53, 0.53, 0.53, 1.30, 1.30, 1.30]),
 (40,   [0.025, 0.04, 0.16, 0.56, 0.80, 1.10, 1.40, 1.60, 1.80]),
 (50,   [0.025, 0.04, 0.18, 0.60, 0.85, 1.20, 1.50, 1.70, 1.90]),
 (63,   [0.040, 0.063, 0.20, 0.63, 0.90, 1.25, 1.60, 1.80, 2.00]),
 (80,   [0.063, 0.10, 0.22, 0.67, 0.95, 1.30, 1.70, 1.90, 2.10]),
 (100,  [0.10, 0.16, 0.25, 0.71, 1.00, 1.40, 1.80, 2.00, 2.20]),
 (125,  [0.16, 0.25, 0.28, 0.75, 1.05, 1.50, 1.90, 2.10, 2.40]),
 (160,  [0.25, 0.40, 0.32, 0.80, 1.10, 1.60, 2.00, 2.20, 2.50]),
 (200,  [0.40, 0.63, 0.42, 1.00, 1.40, 2.00, 2.50, 2.80, 3.20]),
 (250,  [0.56, 1.00, 0.56, 1.25, 1.80, 2.50, 3.20, 3.60, 4.00]),
 (320,  [0.75, 1.60, 0.75, 1.60, 2.20, 3.20, 4.00, 4.50, 5.00]),
 (400,  [1.00, 2.00, 1.00, 2.00, 2.80, 4.00, 5.00, 5.60, 6.30]),
 (500,  [1.30, 2.50, 1.30, 2.50, 3.60, 5.00, 6.30, 7.10, 8.00]),
 (630,  [1.80, 3.20, 1.80, 3.20, 4.50, 6.30, 8.00, 9.00, 10.0]),
 (800,  [2.40, 4.00, 2.40, 4.00, 5.60, 8.00, 10.0, 11.0, 12.5]),
 (1000, [3.20, 5.00, 3.20, 5.00, 7.10, 10.0, 12.5, 14.0, 16.0]),
]
ALT = [(2000, 1.00), (3000, 1.14), (4000, 1.29), (5000, 1.48), (6000, 1.70), (7000, 1.95), (8000, 2.25)]
def impulse_for(bar):
    if "impulse" in bar: u = bar["impulse"]
    elif bar.get("internal"): u = bar["v_peak"] + 1200
    else:
        row = next(k for k in sorted(F1) if bar["v_ln"] <= k)
        u = F1[row][OVC_IDX[bar["ovc"]]]
    if bar["ins"] == "reinforced":
        u = next(x for x in IMPULSE_SERIES if x > u) if u < IMPULSE_SERIES[-1] else u * 1.6
    return u
def clearance(bar):
    u_kv = impulse_for(bar) / 1000
    pts = F2
    if u_kv <= pts[0][0]: cl = pts[0][1]
    else:
        cl = next((c for k, c in pts if k >= u_kv - 1e-9), None)
        if cl is None: raise ValueError("beyond table")
    cl = max(cl, PD_MIN_CL[bar["pd"]])
    alt = bar.get("alt_m", 2000)
    f = next((m for a, m in ALT if alt <= a), None)
    return cl * f, u_kv * 1000, f
def col_index(bar):
    pd, mg = bar["pd"], bar["mg"]
    if bar.get("pwb") and pd in (1, 2) and not (pd == 2 and mg == "IIIb"):
        return 0 if pd == 1 else 1, f"PWB PD{pd}"
    if pd == 1: return 2, "PD1"
    g = {"I": 0, "II": 1, "IIIa": 2, "IIIb": 2}[mg]
    if pd == 2: return 3 + g, f"PD2 MG{mg}"
    if pd == 3: return 6 + g, f"PD3 MG{mg}"
def creepage(bar):
    v = bar["v_rms"]; i, col = col_index(bar); rows = F4
    if v <= rows[0][0]: cr = rows[0][1][i]
    else:
        for (v0, c0), (v1, c1) in zip(rows, rows[1:]):
            if v0 <= v <= v1:
                cr = c0[i] + (v - v0) * (c1[i] - c0[i]) / (v1 - v0); break
    if bar["ins"] == "reinforced": cr *= 2
    return cr, col
def selftest():
    base = dict(pd=2, mg="IIIa", pwb=True, v_ln=230)
    cases = [("A-B","basic","III",400,3.0,2.0),("A-H","reinforced","III",400,5.5,4.0),("A-U","basic","III",440,3.0,2.2),
             ("D-E","functional","I",565,0.5,2.85),("U-V","functional","I",400,0.5,2.0),("G-H","basic","III",10,0.2,0.04)]
    ok = True
    for lab, ins, ovc, v, ecl, ecr in cases:
        bar = dict(base, a=lab[0], b=lab[2], ins=ins, ovc=ovc, v_rms=v)
        if lab == "G-H": bar["v_ln"] = 50
        cl,_,_ = clearance(bar); cr,_ = creepage(bar)
        ok &= abs(cl-ecl)<1e-6 and abs(cr-ecr)<1e-6
    print("SELFTEST", "PASS" if ok else "FAIL")
selftest()
base = dict(pd=2, mg="IIIb", internal=True)
for name, ins, v, pd in [("USB-debug 72V func PD2","functional",72,2),("USB-CAN 72V func PD2","functional",72,2),
                     ("debug-CAN 144V func PD2","functional",144,2),("USB-x 72V basic PD2","basic",72,2),
                     ("USB-x 72V reinforced PD2","reinforced",72,2),("debug-CAN 144V func PD3 (IIIa)","functional",144,3)]:
    b = dict(base, ins=ins, v_rms=v, v_peak=v, pd=pd)
    if pd==3: b["mg"]="IIIa"
    cl,u,f = clearance(b); cr,col = creepage(b)
    print(f"{name:34s} imp {u:.0f} V  CL {cl:.2f}  CR {cr:.2f} ({col})  rule {math.ceil(max(cl,cr)*10-1e-9)/10}")
