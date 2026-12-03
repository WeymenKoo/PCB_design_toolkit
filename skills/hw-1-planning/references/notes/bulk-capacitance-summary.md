<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/bulk_capacitance_summary.md`. His own notes. -->
# Bulk Capacitance Sizing — Chat Summary

**Board:** Single-axis FOC joint controller, 12S battery bus (44.4V nominal, 60V abs max), 10A RMS/phase continuous, 40kHz switching, ISC030N10NM6 MOSFETs. Six boards share one 12S pack via daisy-chained XT60 connectors.

---

## 1. Napkin Calculation — Ripple Current & Capacitance Target

- DC-link ripple current (3-phase SVPWM, napkin estimate): **I_ripple,rms ≈ 0.5–0.6 × I_phase,pk ≈ 7.8A RMS** (I_phase,pk = 10A×√2 = 14.1A)
- Target bus ripple voltage: ~2% of Vbus ≈ 0.9V pk-pk
- **Minimum nameplate capacitance: C_min ≈ I_ripple / (fsw × ΔV) ≈ 217µF**
- Design target with margin: **~300µF effective**

## 2. Regen / Fault-Bridging Backstop (No Brake Resistor — Open Decision)

- Prior SPICE bench (`bus_regen_cascade.cir`, 3 boards × 220µF, no clamp) showed an unclamped mid-regen BMS disconnect driving the bus to **154V** — bulk capacitance alone cannot absorb a sustained regen event.
- Reframed bulk cap's real job: **bridge a bounded fault-response window** (~150µs assumed, DRV8323/MCU OV trip) until active protection engages — not survive full regen energy.
- Bridging calc (10A regen, 50.4V→58V trip threshold, 150µs): **C ≈ 197µF** — consistent with the ripple-driven 217µF figure.
- **Flag carried through the whole chat:** this only protects against a bounded fault window. Full sustained regen (e.g., a landing impact) with battery disconnected is not solvable by capacitance alone — revisit brake resistor if real leg inertia/deceleration numbers firm up.

## 3. MLCC-Only Feasibility (Theoretical)

Tested whether Murata GRM31CZ72A475KE11L (4.7µF/100V/1206) alone could meet the 220–300µF effective target once DC-bias derating (60–80% loss at 44.4V) is applied:

| Derating | Nameplate needed (220µF eff.) | Piece count |
|---|---|---|
| 60% loss | 550µF | ~117 pcs |
| 80% loss | 1100µF | ~234 pcs |

**Conclusion: technically possible, practically wrong.** Board area, part count, assembly cost, and solder-joint reliability all rule this out — this is exactly the role bulk polymer/electrolytic capacitors exist to fill.

## 4. Candidate Bulk Capacitor Evaluation

| Part | Mfr/Source | V | C | ESR | Ripple @100kHz | Ripple @40kHz (×0.7) | Package | Notes |
|---|---|---|---|---|---|---|---|---|
| TDK B40910A0107M100 | DigiKey | 80V | 100µF | 22mΩ | 3.2A | 2.24A | SMD can 10×13.1mm | 19-week lead time flagged |
| MA80V100M10X12 | JIERR/JLCPCB | 80V | 100µF | 35mΩ | 2900mA | 2.03A | SMD 10×12.5mm | Confirmed via datasheet |
| C42371899 (217EC0028, KHG series) | KNSCHA/JLCPCB | 100V | 100µF | 35mΩ | 2500mA | 1.75A | THT leaded 10×15mm | Better voltage margin (60% derating vs 75%) |

**Frequency correction factor applied per datasheet table:** 10kHz–100kHz band = 0.7× coefficient — both JLCPCB parts' datasheets confirm identical coefficients.

## 5. Bank Sizing Against 7.8A Ripple Requirement

| Qty | C42371899 combined ripple @40kHz | Combined C | Combined ESR |
|---|---|---|---|
| 3 | 5.25A — **fails** (67% of req.) | 300µF | 11.7mΩ |
| 4 | 7.0A — borderline | 400µF | 8.75mΩ |
| **5** | **8.75A — passes with margin** | 500µF | 7mΩ |

Same conclusion held for MA80V100M10X12 (5 pcs needed). **Downsizing to 47µF or lower parts does not help** — ripple current in this cap family tracks case surface area, not capacitance value, so smaller-µF parts in similar cans give almost no ripple headroom while requiring more pieces to hit the capacitance target (net footprint increase, not decrease).

## 6. Impedance-Divider Model: Can the 9× MLCC Bank Offload the Polymer Bank?

Modeled current split between 3× C42371899 and 12× GRM31CZ72A475KE11L at 40kHz using Z = √(ESR²+Xc²):

- Z_MLCC (12 pcs, 60%-derated) ≈ 176mΩ — stays high regardless of poly bank size due to DC-bias derating
- **Result: MLCC bank only ever absorbs ~7–10% of ripple current.** Polymer bank still carries ~91–94% of the full 7.8A alone.
- At n=3: required I_poly = 7.09A vs. 5.25A rated → **35% overload, not feasible**
- At n=4: 104% of rating — marginal, not recommended
- **5 pieces remains the minimum defensible count.**

## 7. Footprint / Sourcing Notes

- KiCad stock footprint `Capacitor_THT:CP_Radial_D10.0mm_P5.00mm` matches C42371899's 10mm diameter / 5mm lead pitch — no custom footprint or Ultra Librarian download needed.
- Nichicon UPW2A101MHD has a UL-downloadable model but is a standard wet electrolytic (worse ESR/ripple, larger 12.5×20mm can) — not a true spec match, only useful as a footprint reference.

## 8. Real-World Reference Check: Do Commercial Joint Controllers Use MLCC-Only?

Investigated MIT Cheetah/Mini Cheetah (Ben Katz) motor controller history — **premise did not hold up**. His own build log states he "switched to lower-ESR through-hole electrolytic capacitors, **from** surface mount ones" — i.e., moved toward bulk electrolytics, not away from them, for the same ESR reasons driving this chat's analysis.

Where lean local bulk capacitance genuinely appears in multi-joint robot designs, it's due to **system architecture**, not component selection:
- Short, low-inductance bus bars/cabling to the battery (electrically "close" source)
- Shared/aggregate capacitance across many actuators on one bus, with ripple partial cancellation
- Bursty duty cycle and shorter accepted cap lifetime vs. continuous industrial duty
- Lower continuous current per axis than this design's 10A RMS/phase

None of these apply directly to a standalone single-joint controller board with a longer cable run — not a basis for reducing local bulk cap sizing.

## 9. Effect of Shared 12S Pack Across 6 Daisy-Chained Boards

- **High-frequency (40kHz) local ripple sizing: unchanged.** Daisy-chain wiring inductance isolates each board from the battery and from each other at switching frequency — same physics as the single-board cable-inductance analysis.
- **Worst-case board = last in the daisy chain** (most cumulative wiring impedance, least help from upstream). Since all boards share one PCB design, sizing must assume worst-case chain position — no board gets a ripple-current "discount."
- **Regen risk scales unfavorably.** The earlier 3-board/220µF bench already produced a 154V catastrophic spike on unclamped BMS disconnect during regen. With 6 real joints on a legged robot, simultaneous multi-axis regen (e.g., a landing) is a realistic event, and a shared-bus fault during that moment could dump ~6× a single board's local worst-case energy through one connection. **Strengthens the case for reconsidering a brake resistor or system-level protection**, rather than relying on a fault-bridging-only strategy.
- **Not quantifiable via napkin calc:** actual coupling/isolation depends on real daisy-chain segment length/gauge, and possible beat-frequency interaction if the 6 boards' PWM clocks aren't synchronized. Next step: extend the existing `bus_regen_cascade.cir` SPICE bench to a 6-board topology with real cable-segment data.

---

## Current Working BOM (Bulk Capacitance)

```
C_BULK1-5: KNSCHA 217EC0028 / JLCPCB C42371899 (or MA80V100M10X12 alt.)
  100uF, 100V (or 80V alt.), Al-polymer
  Qty 5 -> 500uF nameplate, ~7mOhm combined ESR,
  ~8.75A combined ripple current @ 40kHz (0.7x correction applied)

C_HF1-9 (under review, see Section 6): Murata GRM31CZ72A475KE11L
  4.7uF, 100V, X7R, 1206 SMD
  Contributes only ~7-10% of ripple current after DC-bias derating —
  role is high-frequency ESL reduction at half-bridge inputs, not
  bulk ripple absorption. Do not count toward reducing polymer qty.
```

## Open Items Carried Forward

1. Confirm DRV8323/MCU actual bus-overvoltage fault response time (150µs was an assumption, not a datasheet number).
2. Pull real Murata SimSurfing DC-bias curve for GRM31CZ72A475KE11L at 44.4V — 60–80% derating range used was an estimate.
3. Reconsider brake resistor / system-level regen protection given confirmed 6-board shared-bus topology.
4. Re-run `bus_regen_cascade.cir` with actual 6-board topology and real daisy-chain cable-segment length/gauge.
5. Confirm live LCSC/JLCPCB stock listing, pricing, and footprint source for whichever bulk cap part is finalized.
