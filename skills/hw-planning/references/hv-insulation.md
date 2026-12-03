<!-- Merged from the standalone skill "hv-insulation" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# HV insulation coordination

Spacing on a PCB is the end of a chain: who is protected → which voltage blocks exist → which insulation grade each barrier needs → which voltage sets each distance → which table → which EDA rule. Most tools (and AI skills) collapse the chain into one lookup and get it wrong. One audited KiCad MCP server used a made-up table with a material-group multiplier and linear extrapolation above 600 V; it was non-conservative by ~25 % at 300 V. Walk the chain explicitly and show every link, because a wrong number here arcs or tracks months later.

## Ground rules

- **Numbers come from tables, never from intuition.** Use the calculator below; its tables reproduce every value in TI SLUAAR5's worked example (self-test). Anything outside the calculator (IPC, 60601, 61010 values) is quoted from the reference section with its source, and marked `[VERIFY]` until checked against the purchased standard.
- **Two different physics.** Clearance (through air) fails fast by arcing; it is set by the *impulse/peak* voltage, pollution degree and altitude. Creepage (along a surface) fails slowly by tracking; it is set by the *RMS or DC working* voltage, pollution degree and material CTI. Never set one from the other's voltage.
- **Functional spacing ≠ safety insulation.** IPC-2221B and IPC-9592B "address proper or functional operation only and do not address user safety" (TI SLUP419 p. 4). If a person can touch the low side, you're in IEC 60664-1 + a product standard.
- **Conservative wins ties.** Where several standards apply, take the largest number (TI's own practice), then add fab tolerance.

## Workflow (TI SLUAAR5 steps, extended)

### 1. Requirements (ask; don't assume)
- Supply: mains (V, phases, wye/delta, OVC) or internal DC/battery (bus max, transient clamp level)?
- Protection class (I earthed chassis / II double-insulated) and who touches what: user, patient, operator, nobody.
- Environment → pollution degree: PD1 sealed or *qualified* coating; PD2 labs/offices/enclosed (default); PD3 conductive dust or expected condensation (outdoor field kit, unsealed aircraft bays, humid-heat demos); PD4 design it out.
- Laminate CTI → material group. Most FR-4 is IIIa (SLUP419 p. 3) but unless the fab's laminate datasheet confirms CTI ≥ 175, compute IIIb and note it.
- Altitude (>2000 m multiplies clearance), and the governing product standard (table in step 8).

### 2. Voltage blocks
Label every group of nets with no galvanic isolation between them as a block A, B, C… on the block diagram (rectifier phases, DC bus, gate-drive islands, MCU side, HMI side, PE, motor phases). Draw the diagram first; it is the review artifact. ELV note: circuits ≤ 50 V AC / 120 V DC are extra-low voltage (DVC A, IEC 61800-5-1); between ELV blocks only functional spacing applies.

### 3. Insulation grade + OVC per pair
Build an N×N matrix (TI Table 2-1 style): upper triangle = grade (functional / basic / reinforced), lower triangle = OVC for that pair. Reasoning to record per cell: which side a person can reach, whether a single fault on this barrier makes something touchable live. Reinforced = basic + supplementary in one layer; it is what a user-facing HMI or isolated comms port behind one barrier needs. Write the grade on every barrier in the block diagram before opening the PCB editor.

### 4. Working voltage per pair
Second matrix: `CL voltage _ CR voltage`. Clearance uses the system/peak voltage (with OVC → impulse); creepage uses RMS, or the DC value for DC. Get it by simulation, calculation or measurement: DC bus = √2·V_ac(max), include ripple peak, tolerance (TI used 1.1 × mains = 440 V), regen/flyback overshoot, and TVS clamp level for battery systems.

### 5. Clearance
Mains-connected: line-to-neutral voltage row + OVC → rated impulse (60664-1 Table F.1) → clearance (Table F.2, inhomogeneous field). Reinforced: next step up in the impulse series (330, 500, 800, 1500, 2500, 4000, 6000, 8000, 12000 V). Pollution minimum: PD2 0.2 mm, PD3 0.8 mm. Altitude (Table A.2): ×1.14 at 3000 m, ×1.29 at 4000 m. Clearance does not interpolate: take the next row up.
Not mains-exposed (internal DC/battery): estimate impulse ≈ recurring peak + 1200 V (SLUP419 p. 8 citing 60664-1 §5.3.3.2.3) `[VERIFY]`, or use the actual clamp voltage if a TVS defines it and you can show it. State which.

### 6. Creepage
Table F.4 (ed. 3 2020 numbers it F.5), column by PD and material group. The "printed wiring material" columns apply at PD1, and at PD2 for groups other than IIIb; they are much smaller and TI uses them for PCB conductors. Linear interpolation between neighbouring rows is how TI computes 440 V → 2.2 mm and 565 V → 2.85 mm. Reinforced = 2 × basic. Then **creepage ≥ clearance**: the PCB rule is max(CL, CR).

### 7. Cross-check functional spacing (IPC-2221B)
For every pair, also read IPC-2221B Table 6-1 with the *peak* voltage between conductors: B1 inner, B2 outer uncoated (≤3050 m), B4 outer with permanent polymer coating (solder mask does **not** count). Take max(IEC, IPC), then add fab etch tolerance (JLCPCB ±20 % → ×1.2). IPC-2221C (Dec 2023) revised Table 6-1: check before release.

### 8. Product-standard overlay
| Product | Standard | Watch for |
|---|---|---|
| Motor drives | IEC 61800-5-1 | DVC classes; creepage ≥ clearance rule |
| Lab, test, measurement (e-loads, PSUs) | IEC 61010-1 | Table K.2; measurement category |
| Medical / patient-connected (stimulators) | IEC 60601-1 | MOPP/MOOP; patient side far stricter |
| IT, AV, consumer | IEC 62368-1 | its own tables on 60664-1 |
Patient isolation is an architecture decision (isolated supply + barrier), not a spacing tweak.

### 9. EDA rules
One netclass per block (HV_POS, HV_NEG, HV_OUT, …). KiCad `.kicad_dru`: one rule per block pair for clearance and creepage, a separate `(layer inner)` rule, and **per-package exceptions last** (KiCad evaluates the last matching rule first) for parts whose own pins sit inside the rule but are rated for it (isolators, INA149-class diff amps, HV transistors). Altium: Clearance + Creepage Distance rules by net class with the same pair matrix. Rule table output in TI Table 2-4 form: pair | CR inner | CR outer | CL.

### 10. When the board can't meet it
- **Slot (NPTH)**: lengthens creepage only, never clearance. Counts only if wider than X = 0.25 / 1.0 / 1.5 mm at PD1 / 2 / 3 (60664-1 §6.2). JLCPCB minimum NPTH slot is 1.0 mm. A slot cuts every plane: nothing may cross it on any layer.
- **Coating / potting**: qualified coating per IEC 60664-3 moves you to coated columns and can lower PD. Solder mask is not a qualified coating.
- **Solid insulation / inner layers**: epoxy ~20 V/µm vs air ~1 V/µm (TI SLLA563), so inner layers need little, but voids and glass-weave paths cause partial discharge. Thicker prepreg under HV copper is free insulation.
- **Routine hipot** for functional isolation: about 2 × V_working + 1000 V (SLUP419 p. 11).

## What DRC cannot see (check by hand)
Heatsinks and their clips hanging over traces · screws, standoffs, mounting-hole keep-outs · connector shells and wire terminations · component bodies straddling the gap · plane antipads around HV vias on every inner layer · rows of HV-via antipads slotting the ground plane under LV traces · silk text "HV" and rounded HV copper corners · HV on outer layers only where possible.

## Output format
1. Block diagram with every barrier labelled A–Z and its grade.
2. Grade/OVC matrix and working-voltage matrix.
3. Calculator table (pair, grade, impulse, CL, CR, column, rule) plus the IPC cross-check column and final rule.
4. KiCad/Altium rule snippet.
5. Hand-check list for this board.
6. `[VERIFY]` list and open assumptions (CTI, PD, impulse estimate, standard edition).

## Calculator
Write the script below to a scratch file and run it. `--selftest` must print PASS before you trust it on a new machine. Input is a JSON list of barriers (see docstring).

```python
#!/usr/bin/env python3
"""IEC 60664-1 clearance/creepage calculator for voltage-block pairs (TI SLUAAR5 method).

Input: JSON list of barriers:
  {"a": "HV+", "b": "LV", "ins": "functional|basic|reinforced",
   "pd": 2, "mg": "I|II|IIIa|IIIb",
   "v_rms": 400,            # working voltage for creepage (DC: use the DC value)
   "v_peak": 565,           # recurring peak, informational
   "impulse": 4000,         # rated impulse voltage in V, OR give the next two:
   "v_ln": 230, "ovc": "III",   # line-to-neutral system voltage + overvoltage category (mains-connected)
   "internal": true,        # not mains-exposed: impulse = v_peak + 1200 V estimate (see notes)
   "pwb": true,             # allow 'printed wiring material' creepage columns (PD1/PD2 only)
   "alt_m": 2000}
Output: table with clearance, creepage, rule = max(CL, CR) rounded up to 0.1 mm.

TABLE PROVENANCE: values are IEC 60664-1:2007 Tables F.1, F.2 (case A, inhomogeneous),
F.4 and A.2 as recalled, cross-checked against TI SLUAAR5 (2023) worked example and
TI SLUP419 subsets. They reproduce every number in SLUAAR5 Table 2-3. Verify against
the purchased standard (ed. 3, 2020 renumbers F.4 -> F.5) before a safety release.
"""
import json, math, sys

IMPULSE_SERIES = [330, 500, 800, 1500, 2500, 4000, 6000, 8000, 12000]
F1 = {50: [330, 500, 800, 1500], 100: [500, 800, 1500, 2500], 150: [800, 1500, 2500, 4000],
      300: [1500, 2500, 4000, 6000], 600: [2500, 4000, 6000, 8000], 1000: [4000, 6000, 8000, 12000]}
OVC_IDX = {"I": 0, "II": 1, "III": 2, "IV": 3}
# F.2 case A inhomogeneous field: impulse kV -> clearance mm (PD1 values)
F2 = [(0.33, 0.01), (0.40, 0.02), (0.50, 0.04), (0.60, 0.06), (0.80, 0.10), (1.0, 0.15),
      (1.2, 0.25), (1.5, 0.5), (2.0, 1.0), (2.5, 1.5), (3.0, 2.0), (4.0, 3.0), (5.0, 4.0),
      (6.0, 5.5), (8.0, 8.0), (10.0, 11.0), (12.0, 14.0)]
PD_MIN_CL = {1: 0.0, 2: 0.2, 3: 0.8}
# F.4 creepage (mm): V_rms -> [pwb_pd1, pwb_pd2, pd1, pd2_I, pd2_II, pd2_III, pd3_I, pd3_II, pd3_III]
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
    if "impulse" in bar:
        u = bar["impulse"]
    elif bar.get("internal"):
        u = bar["v_peak"] + 1200  # SLUP419 citing 60664-1 5.3.3.2.3; ESTIMATE
    else:
        row = next(k for k in sorted(F1) if bar["v_ln"] <= k)
        u = F1[row][OVC_IDX[bar["ovc"]]]
    if bar["ins"] == "reinforced":  # one step higher in the preferred series
        u = next(x for x in IMPULSE_SERIES if x > u) if u < IMPULSE_SERIES[-1] else u * 1.6
    return u


def clearance(bar):
    u_kv = impulse_for(bar) / 1000
    pts = F2
    if u_kv <= pts[0][0]:
        cl = pts[0][1]
    else:  # no interpolation for clearance: take the next row up
        cl = next((c for k, c in pts if k >= u_kv - 1e-9), None)
        if cl is None:
            raise ValueError(f"impulse {u_kv} kV beyond table")
    cl = max(cl, PD_MIN_CL[bar["pd"]])
    alt = bar.get("alt_m", 2000)
    f = next((m for a, m in ALT if alt <= a), None)
    if f is None:
        raise ValueError("altitude beyond table")
    return cl * f, u_kv * 1000, f


def col_index(bar):
    pd, mg = bar["pd"], bar["mg"]
    if bar.get("pwb") and pd in (1, 2) and not (pd == 2 and mg == "IIIb"):
        return 0 if pd == 1 else 1, f"PWB PD{pd}"
    if pd == 1:
        return 2, "PD1"
    g = {"I": 0, "II": 1, "IIIa": 2, "IIIb": 2}[mg]
    if pd == 2:
        return 3 + g, f"PD2 MG{mg}"
    if pd == 3:
        if mg == "IIIb":
            raise ValueError("PD3 + material group IIIb: table gives no value above 630 V; check standard")
        return 6 + g, f"PD3 MG{mg}"
    raise ValueError("PD4 not tabulated: design it out (coat, enclose)")


def creepage(bar):
    v = bar["v_rms"]
    i, col = col_index(bar)
    rows = F4
    if v <= rows[0][0]:
        cr = rows[0][1][i]
    elif v > rows[-1][0]:
        raise ValueError("working voltage above 1000 V: outside this tool")
    else:  # linear interpolation between neighbouring rows (as SLUAAR5 eq. 2-3)
        for (v0, c0), (v1, c1) in zip(rows, rows[1:]):
            if v0 <= v <= v1:
                cr = c0[i] + (v - v0) * (c1[i] - c0[i]) / (v1 - v0)
                break
    if bar["ins"] == "reinforced":
        cr *= 2
    return cr, col


def run(barriers):
    out = []
    for b in barriers:
        cl, u, f = clearance(b)
        cr, col = creepage(b)
        rule = math.ceil(max(cl, cr) * 10 - 1e-9) / 10
        out.append(dict(pair=f"{b['a']}-{b['b']}", ins=b["ins"], impulse_V=round(u), alt_factor=f,
                        CL_mm=round(cl, 3), CR_mm=round(cr, 3), CR_col=col, rule_mm=rule,
                        estimate="impulse estimated (internal)" if b.get("internal") and "impulse" not in b else ""))
    return out


def selftest():
    """Reproduce TI SLUAAR5 Table 2-3 (380 V wye, OVC III, PD2, PWB columns)."""
    base = dict(pd=2, mg="IIIa", pwb=True, v_ln=230)
    cases = [  # (label, ins, ovc, v_rms, expect CL, expect CR)
        ("A-B", "basic", "III", 400, 3.0, 2.0),
        ("A-H", "reinforced", "III", 400, 5.5, 4.0),
        ("A-U", "basic", "III", 440, 3.0, 2.2),
        ("D-E", "functional", "I", 565, 0.5, 2.85),
        ("U-V", "functional", "I", 400, 0.5, 2.0),
        ("G-H", "basic", "III", 10, 0.2, 0.04),
    ]
    ok = True
    for lab, ins, ovc, v, ecl, ecr in cases:
        bar = dict(base, a=lab[0], b=lab[2], ins=ins, ovc=ovc, v_rms=v)
        if lab == "G-H":
            bar["v_ln"] = 50
        cl, _, _ = clearance(bar)
        cr, _ = creepage(bar)
        good = abs(cl - ecl) < 1e-6 and abs(cr - ecr) < 1e-6
        ok &= good
        print(f"{lab:4s} {ins:10s} CL {cl:.2f} (TI {ecl})  CR {cr:.2f} (TI {ecr})  {'OK' if good else 'MISMATCH'}")
    cl4000, _, _ = clearance(dict(base, ins="basic", ovc="III", v_rms=400, alt_m=4000))
    print(f"altitude 4000 m: CL {cl4000:.2f} (TI 3.87)")
    ok &= abs(cl4000 - 3.87) < 1e-6
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        sys.exit(0 if selftest() else 1)
    rows = run(json.load(open(sys.argv[1])) if len(sys.argv) > 1 else json.load(sys.stdin))
    keys = ["pair", "ins", "impulse_V", "alt_factor", "CL_mm", "CR_mm", "CR_col", "rule_mm", "estimate"]
    print("| " + " | ".join(keys) + " |")
    print("|" + "---|" * len(keys))
    for r in rows:
        print("| " + " | ".join(str(r[k]) for k in keys) + " |")
```

## Reference values (quoted, cite when used)

**IPC-2221B Table 6-1** minimum conductor spacing, mm (peak V between conductors). Via Sierra Circuits / Altium reproductions `[VERIFY]` against IPC-2221C.

| V | B1 inner | B2 outer ≤3050 m | B3 outer >3050 m | B4 outer coated | A6 comp. lead |
|---|---|---|---|---|---|
| 0–15 | 0.05 | 0.1 | 0.1 | 0.05 | 0.13 |
| 16–30 | 0.05 | 0.1 | 0.1 | 0.05 | 0.25 |
| 31–50 | 0.1 | 0.6 | 0.6 | 0.13 | 0.4 |
| 51–100 | 0.1 | 0.6 | 1.5 | 0.13 | 0.5 |
| 101–150 | 0.2 | 0.6 | 3.2 | 0.4 | 0.8 |
| 151–170 | 0.2 | 1.25 | 3.2 | 0.4 | 0.8 |
| 171–250 | 0.2 | 1.25 | 6.4 | 0.4 | 0.8 |
| 251–300 | 0.2 | 1.25 | 12.5 | 0.4 | 0.8 |
| 301–500 | 0.25 | 2.5 | 12.5 | 0.8 | 1.5 |
| >500 per V | 0.0025 | 0.005 | 0.025 | 0.00305 | 0.00305 |

**IEC 60601-1** (TI SLLA563 Tables 5-2..5-4 reproduction) at 250 V rms / 354 V DC: 1 MOPP 4.0 mm creepage / 2.5 mm clearance; 2 MOPP 8.0 / 5.0 mm. 2 MOPP test voltage at 212–354 V peak: 4000 Vrms from the mains part, 3000 Vrms from secondary circuits. `[VERIFY]`

**IEC 61010-1 Table K.2** (same source), above 300 V: basic clearance 3.0 mm; creepage 3.0 / 4.3 / 6.0 mm for groups I / II / III; double for reinforced. `[VERIFY]`

**Sources to read**: TI SLUAAR5 *Circuit Board Insulation Design According to IEC60664 for Motor Drive* (2023, the method); TI SLUP419 *Demystifying Clearance and Creepage* (2024); TI SLLA563 *Distance Through Insulation* (2021); IEC 60664-1, IEC 61800-5-1, IPC-2221B/C.

## Worked example to compare against (STIM Rev 1 bench board)
±110 V rails, worst pair +HV to −HV = 220 V DC, functional only (bench, dummy loads), PD2, IIIa assumed. IEC functional (internal impulse estimate): CL 0.5, CR 0.78 → 0.8 mm. IPC B2 171–250 V: 1.25 mm, ×1.2 etch → **1.5 mm chosen** (IPC governs). Inner layers: B1 0.2 → 0.5 mm antipads. The product version would need 2 MOPP: 8 mm / 5 mm, a different architecture. Use this to sanity-check: if your answer for a similar board is far below 1.5 mm outer, find out why.
