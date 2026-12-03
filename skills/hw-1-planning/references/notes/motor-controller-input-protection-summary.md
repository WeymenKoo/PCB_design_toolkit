<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/motor_controller_input_protection_summary.md`. His own notes. -->
# Motor Controller Input Protection — Design Chat Summary

**Scope:** Power input & transient protection stage for a FOC motor controller board (DRV8323 + IPT015N10N5 MOSFETs), designed for a multi-board robotic system (≥6 joints, one 12S LiPo battery source, Y-harness topology).

---

## 1. Locked Design Requirements

| Parameter | Value |
|---|---|
| Battery | 12S LiPo — 50.4 V max charge, 36 V UV cutoff (3.0 V/cell) |
| DC bus current (per board) | 10 A target (motor: ODrive M8325s, rated 40 A — conservative margin chosen) |
| Bulk capacitance downstream | 300 µF (245 µF + safety margin) |
| Topology | **Y-harness, leaf-node** — each board carries only its own current, no daisy-chain pass-through |
| System scale | ≥6 boards, single battery source |
| OV/UV response | Hard disconnect (board de-powers on fault) |
| Hot-swap | Avoided during motion (safety risk), but capability retained as a feature |
| Ambient | ~10–15 °C (Vancouver lab), heatsink baseline, fan optional |

---

## 2. Original Schematic Review — Findings

Reviewed the "Power Input, Transient Protection" sheet (dual XT60 connectors, CR1/CR2 SMBJ58CA TVS diodes).

| Priority | Issue | Resolution |
|---|---|---|
| 🔴 Critical | TVS clamp voltage (93.6 V) exceeds DRV8323 VM absolute max (65 V) | Solved via **active OVLO disconnect** (LM5069), not TVS clamping |
| 🟡 | Parallel unmatched TVS diodes (CR1/CR2) — poor current sharing | Single higher-power TVS instead |
| 🟡 | TVS return routed to CHASSIS net, not GND | Route return directly to GND; CHASSIS bonded via **hybrid (capacitive) single-point bond** |
| 🟠 | No reverse-polarity protection | Back-to-back N-FET solution via LM5069 |
| 🟠 | No fuse/overcurrent protection | Covered by LM5069 current limit + circuit breaker |
| 🟡 | Hot-plug inrush into bulk caps (~1000 A theoretical) | Addressed by LM5069 soft-start (power-limit controlled charge) |

---

## 3. Two-Stage TVS Coordination — Investigated, Ruled Out

Explored cascaded TVS (connector-level + IC-level clamp, decoupled by an inductor/ferrite) as a way to protect the DRV8323's 65 V limit.

**Conclusion: physically impossible for this design.** No standard SMBJ/SMCJ TVS closes the gap between the 50.4 V bus and 65 V ceiling — the clamp ratio (~1.6×) plus required standoff margin (~1.1×) needs ~1.76× headroom; the design only has 1.29×. The V<sub>BR(max)</sub> floor and its positive temperature coefficient close the window entirely above ~61 °C junction temperature.

Also reframed the threat model: TVS is only relevant for **fast/low-energy transients** (ESD, connector arcing). Switching overshoot is a snubber/layout problem; regeneration into an open bus is a brake-chopper problem — neither is a TVS problem.

**Decision: replace passive TVS clamping of the DRV8323 rail with an active hot-swap controller (LM5069) providing hard OVLO disconnect**, keeping a TVS only for fast connector-level transients.

---

## 4. Daisy-Chain Challenge & Chassis/Ground Architecture

**Daisy-chain (dual XT60 pass-through) challenged and replaced with Y-harness:**
- Pass-through forces every board to carry worst-case chain current (30 A for 3 boards), not just its own load — copper, fusing, and FET sizing all inflate for a feature only the first board needs.
- Failure propagation runs the wrong direction (proximal fault kills distal joints).
- **Decision: single Y-branched harness, each board is a leaf node** carrying only its own 10 A.

**Chassis vs. power ground:**
- GND (power return) must never share current with CHASSIS (shield/EMC reference) — multi-point bonding creates ground loops and converts differential transients into common-mode noise injected into the whole robot structure.
- TVS return moved from CHASSIS to GND (short, direct path).
- **Single hybrid (capacitive) bond** — 4.7 nF ≥250 V ∥ 1 MΩ ∥ 0 Ω DNP — recommended at the power entry connector, once per board.

---

## 5. Hot-Swap Controller Selection: LM5069

Selected TI **LM5069** (over familiar LM5069 baseline knowledge) for programmable UVLO/OVLO, current limit, power limiting, and inrush control in one device.

### Key mechanism understood
- Pass FET must survive **linear-mode operation** during startup — this is where most hot-swap designs fail silently, because standard low-R<sub>DS(on)</sub> trench MOSFETs (like the board's own IPT015N10N5 inverter FETs) have **catastrophically poor SOA** in this region (Spirito effect / thermal instability).
- **Do not reuse inverter FETs as pass FETs.** A dedicated **Linear FET** family part is required.

### FET Selection: Infineon IPB017N10N5LF
- 100 V, 1.7 mΩ, D²PAK-7, "OptiMOS 5 Linear FET" — purpose-built for hot-swap/e-fuse, wide SOA.
- Confirmed via TI's own official LM5069 Design Calculator (custom Non-TI MOSFET entry): **1 FET meets SOA** with 6–7× margin across startup, hot-short, and steady-state conditions.
- Used as a **back-to-back pair (Q1/Q2)**, shared gate — not for current sharing, but for **reverse-polarity blocking** per SNVA683.

### ⚠️ LCSC sourcing trap identified
Searching LCSC for "IPB017N10N5LF" surfaces **C536479**, whose title contains the string but whose actual MPN is the *standard* (non-Linear) IPB017N10N5 — SOA ~0.5 A vs. the Linear FET's 11.5 A at the same test point. **Correct part: C3289286** (verify C<sub>iss</sub> = 650 pF on the listing, not 15.6 nF).

---

## 6. Reverse-Polarity & Reference Design (SNVA683)

**TI App Note SNVA683 — "Surge Stopping and Reverse Voltage Protection with the LM5069"** adopted as the reference topology.

| Page | Content |
|---|---|
| p.2, Figure 1 | Reference schematic — back-to-back Q1/Q2, D1 (GND-tracking), D2+R11 (gate discharge), bidirectional TVS |
| p.3, Eq. 1–3 | UVLO/OVLO resistor equations corrected for D1's standing ~0.7 V offset on the LM5069's GND reference |
| p.4–5 | Alternative: soft zener clamp (sustained linear conduction, board stays powered during OV) vs. hard OVLO disconnect (board loses power) — explored as a tradeoff, hard disconnect kept per user requirement |
| p.6 | Confirms LM5069's power-limit/fault-timer machinery also protects the FET during a sustained clamp condition |

**Clarified:** the calculator's own built-in Q2/D2 reverse-block feature only activates in "Soft Start" mode — irrelevant to this design, which uses **Power Limit mode** + SNVA683's independent reverse-block addition.

**dv/dt startup circuitry (C<sub>dv/dt</sub>, optional diode):** confirmed **not required**. It's an alternate startup technique (forces a fixed Vout slew rate) for downstream-regulator-sensitive loads — this board's soft-start already comes from the power-limit loop, and nothing downstream needs a controlled ramp. Left DNP.

**PMEG6020ER (Schottky) vs. 1N4148W for D1/D2:** rejected. 60 V reverse rating leaves ~zero margin against a plausible -60 to -70 V reverse transient; 1N4148W's 75 V rating gives real headroom. Forward-drop advantage of the Schottky doesn't matter here since both diodes only conduct transiently.

---

## 7. Design Calculation Summary (napkin math, cross-validated against TI's official LM5069 Design Calculator)

| Parameter | Hand calc | TI Calculator | Notes |
|---|---|---|---|
| Current limit (typ) | 18.3 A | 18.33 A | R<sub>SNS</sub> = 3 mΩ |
| P<sub>LIM,MIN</sub> floor | 84 W | 84.0 W | Sense-amp accuracy floor |
| R<sub>PWR</sub> (→ ~100 W) | 31.6 kΩ | **37.4 kΩ** (use this) | → 99.7 W actual |
| Startup time | 3.8–4.6 ms | 3.96 ms | 300 µF bulk cap charge |
| C<sub>TIMER</sub> | 150 nF | 150 nF | → t<sub>fault</sub> = 7.06 ms |
| R1/R2/R3/R4 (UVLO/OVLO) | 95.3/7.50/95.3/4.32 kΩ | **95.3/7.32/95.3/4.32 kΩ** (use this) | E96 corrected |
| R<sub>SNS</sub> power | 0.30 W (nominal only) | **1.26 W** (at 20.5 A fault) | ⚠️ Uprate to 2 W part |
| # FETs required | assumed 1 | confirmed 1 | 2nd FET is for reverse-block only |
| SOA margin (startup/hot-short/steady-state) | — | 7.25× / 6.14× / 6.58× | All ≫ TI's 1.3× minimum |

**UVLO/OVLO actual thresholds (after D1's 0.7 V offset):** UVH ≈ 37.7 V, UVL ≈ 35.7 V, OVH ≈ 58.3 V, OVL ≈ 56.3 V — inside the DRV8323's 65 V ceiling with margin.

---

## 8. Final BOM

| Ref | Part | Value | Package | Rating | LCSC # |
|---|---|---|---|---|---|
| U1 | LM5069MM-1/NOPB | — | VSSOP-10 | 9–80 V, latch-off | **C486026** ✅ |
| Q1, Q2 | IPB017N10N5LF | — | TO-263-7 | 100 V, 1.7 mΩ, Linear FET | **C3289286** ✅ |
| R<sub>SNS</sub> | Sense resistor | 3 mΩ | 2512 | 1%, **2 W** | select |
| R<sub>PWR</sub> | — | 37.4 kΩ | 0603 | 1%, 1/10 W | select |
| R1 | UVLO div. | 95.3 kΩ | 0603 | 1% | select |
| R2 | UVLO div. | 7.32 kΩ | 0603 | 1% | select |
| R3 | OVLO div. | 95.3 kΩ | 0603 | 1% | select |
| R4 | OVLO div. | 4.32 kΩ | 0603 | 1% | select |
| R<sub>PG</sub> | PGD pull-up | 10 kΩ | 0603 | 1% | select |
| C<sub>TIMER</sub> | Fault timer | 150 nF | 0603 | X7R, 50 V | select |
| C<sub>IN</sub> | VIN bypass | 1 µF | 1210 | X7R, 100 V (Kelvin-placed near R<sub>SNS</sub>) | select |
| D1 | GND-tracking diode | 1N4148W-7-F | SOD-123 | 100 V | select |
| D2 | Gate discharge | 1N4148W-7-F | SOD-123 | 100 V | select |
| R11 | Gate bleed | 1 MΩ | 0603 | 1% | select |
| Z1 | TVS | SMCJ51CA | DO-214AB | 51 V standoff, bidirectional | select |

**Not populated:** C<sub>dv/dt</sub>, associated diode (dv/dt startup mode not used).

---

## 9. Open Items / Next Steps

1. **Schematic review (Step 4 of workflow)** — walk BOM values onto actual net/connectivity.
2. **Layout guidance still to apply:** Kelvin-sense R<sub>SNS</sub>, C<sub>IN</sub> placed at R<sub>SNS</sub> not VIN pin, LM5069 close to input connector, short TVS return to GND.
3. **Verify on first article:** gate reaches ~12 V above OUT (I<sub>GSS</sub> leakage margin is TI's minimum-spec corner case); measure actual R<sub>θCA</sub> vs. the 40 °C/W datasheet assumption.
4. **Confirm 100 µs/1 ms/100 ms SOA points** used in the calculator (extrapolated via t<sup>-0.5</sup> power law) against the actual Diagram 3 curve if operating margin ever tightens below ~3×.
5. Brake-chopper design (regeneration into open bus) — flagged as out of scope, needs separate treatment.
