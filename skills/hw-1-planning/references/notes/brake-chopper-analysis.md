<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/Brake_Chopper_Analysis.md`. His own notes. -->
# Brake Chopper Requirement Analysis — ODrive M8325s Joint Actuator

**System:** 60V FOC motor driver, 12S LiPo, STM32G431 + DRV8323S + ISC030N10NM6
**Scope:** Regenerative energy handling for a 50cm robot limb joint
**Status:** Design decision — DNP footprint on motor driver, external chopper board (conditional)
**Date:** 2026-08-15

---

## 1. Locked Parameters

| Parameter | Value | Source |
|---|---|---|
| Bus voltage | 44.4V nominal / 50.4V full charge / 60V abs max | 12S LiPo |
| Motor | ODrive M8325s 100KV, 20 pole pairs | ODrive shop specs |
| Kt | 0.0827 Nm/A (8.27/Kv) | Derived |
| Board current rating | 10A continuous (design point) | Prior lock |
| Motor current rating | 40A continuous | ODrive community reference |
| Bulk capacitance | 300µF (effective, derated) | Bulk capacitance chat |
| Limb length | 0.5 m | User |
| Limb mass | 1.5 kg (1–2 kg range) | User |
| Gear ratio | **Undecided** — analyzed parametrically N = 1, 6, 10, 20 | User |
| DRV8323S | 60V rated | DRV8323SRTAR datasheet |
| MOSFET (ISC030N10NM6) | 100V rated | Prior schematic review |
| Buck (LMR38010) | 80V rated | Prior schematic review |

---

## 2. Premise Correction

**A motor stall does not cause a bus voltage surge.** At ω = 0, back-EMF = 0, so there is no energy to return to the bus — current flows *into* the motor. Stall is a **thermal** event (I²R concentrated in one phase pair), mitigated by firmware I²t foldback and DRV8323 VDS overcurrent protection, not by a brake chopper.

The events that actually pump the bus are: rapid deceleration, gravity back-drive, and coast-with-spinning-rotor (body-diode conduction per TI SLVAF66 §7.1).

---

## 3. Gear Ratio Analysis (decisive finding)

Gravity torque at horizontal, 1.5 kg / 0.5 m limb: **τ_gravity = 3.68 Nm**

### 3.1 Static hold capability

| N (ratio) | τ_joint @ 10A | τ_joint @ 40A | Can hold limb horizontal? |
|---|---|---|---|
| 1:1 | 0.74 Nm | 2.98 Nm | **Fails even at 40A** |
| 3:1 | 2.23 Nm | 8.93 Nm | Only above ~17A |
| 6:1 | 4.47 Nm | 17.9 Nm | Yes, at 10A design point |
| 10:1 | 7.44 Nm | 29.8 Nm | Yes, with margin |

**Conclusion:** Direct drive (1:1) is not viable. Minimum gear ratio ≈ **5–6:1** for static hold at the 10A design point; realistic range **8–15:1** for dynamic authority.

### 3.2 Back-EMF vs. bus voltage (passive regen feasibility)

Passive bus pumping (body-diode conduction, no active switching) requires back-EMF > bus voltage. This needs **5040 motor RPM** (100KV × 50.4V).

| N | Motor RPM @ 20 rad/s limb | Back-EMF | Limb speed to reach 50.4V bus |
|---|---|---|---|
| 1:1 | 191 | 1.9V | 5040 RPM (unreachable) |
| 6:1 | 1146 | 11.5V | 840 limb RPM |
| 10:1 | 1910 | 19.1V | 504 limb RPM |
| 20:1 | 3820 | 38.2V | 252 limb RPM |

**Conclusion:** At N ≤ 10:1, back-EMF stays well below bus voltage at any realistic limb speed — **no passive regen path exists.** All bus energy arrives via *active* FOC boosting below base speed. At N ≈ 20:1, margin erodes (~65V worst case with Kv-convention correction applied) — this is the threshold where passive backfeed becomes physically possible.

### 3.3 Regen energy and peak bus current (25 J kinetic energy, 20→0 rad/s limb)

| N | I @ 10A limit | I_bus | Decel time | I @ 40A limit | I_bus | Decel time |
|---|---|---|---|---|---|---|
| 6:1 | 10A | 1.8A | 280ms | 40A | 7.2A | 70ms |
| 10:1 | 10A | 3.0A | 168ms | 40A | 11.9A | 42ms |
| 20:1 | 10A | 6.0A | 84ms | 40A | **23.8A** | 21ms |

---

## 4. Electrical Mitigation Sufficiency

**Because regen requires active switching (Section 3.2), disabling PWM stops the energy transfer instantly.** What remains is only the energy trapped in motor phase inductance at shutdown:

| L_phase | Trapped energy (3φ, 14A) | Cap headroom (300µF, 50.4→56V) | Margin |
|---|---|---|---|
| 30µH | 4.4 mJ | 89 mJ | 20× |
| 100µH | 14.7 mJ | 89 mJ | 6× |

Existing bulk capacitance absorbs the PWM-disable transient with 6–20× margin — **no clamp needed for this event.**

---

## 5. Verdict

**No brake chopper on the motor driver board.** Populate a DNP footprint; leave unpopulated.

**Rationale:** The catastrophic failure mode identified in the bulk-capacitance SPICE bench (154V bus after mid-regen BMS disconnect, `bus_regen_cascade.cir`) requires regen to *continue* after the sink disappears. It cannot — the only regen mechanism is active FOC boost, which a hardware trip halts in microseconds.

**Condition that flips this decision:** gear ratio ≥ ~20:1, where (a) peak bus current reaches ~24A per board and (b) passive back-EMF backfeed becomes possible independent of firmware state.

---

## 6. Mandatory Actions (regardless of chopper decision)

| # | Action | Why |
|---|---|---|
| 1 | **Change C30 from 100nF → 1nF** | Filter τ was 208µs vs. a 280–580µs bus-rise window — consumed nearly the entire margin. At 1nF: τ = 2.1µs, f_c = 76kHz (still adequate anti-alias vs. 40kHz switching) |
| 2 | **Hardware bus-OV trip: STM32G431 COMP1 → TIM1_BRK** | Comparator + internal DAC reference at ~54V-equivalent, routed directly to timer break input. Trips in silicon time (~µs), independent of firmware liveness. Costs one GPIO pin |
| 3 | **DNP pad for bleed resistor across C30 sense node** | Failsafe bleed path if external chopper (if built) fails open |

---

## 7. System Architecture — External Brake Chopper (if gear ratio requires it)

### 7.1 Topology

The chopper is **not** per-board. It sits once, in parallel with the load array, on the common DC bus:

```
PDM output → [Common Bus Node]
                ├─→ Motor Driver Board 1–6 (parallel, XT60 each)
                └─→ Brake Chopper Board (parallel, XT60)
```

### 7.2 Why external, not per-board

| Factor | Per-board chopper | External board |
|---|---|---|
| Replication | ×6 (FET, driver, resistor each) | ×1 |
| Dissipation | Split across 6× 80×80mm boards | Concentrated, dedicated thermal design |
| Bus sense arbitration | Needed across 6 boards | Single independent divider |
| Trip latency | Firmware/ADC loop per board | Direct comparator → gate, ~5µs |
| Control coupling | Requires cross-board coordination | Autonomous, no board awareness needed |

### 7.3 Chopper board block diagram

```
V_BUS ──[39k/2.2k divider]──[1nF]── COMP+ (STM32L0/G0 or LM393)
                                        │
                                    COMP− ← internal DAC, ~54V-equiv threshold
                                        │
                              [gate driver, e.g. UCC27517]
                                        │
                        [10Ω + 1nF gate resistor] ── [100V N-FET, e.g. SiC C3M0065090D]
                                        │
                              PGND ──[external 2.2Ω/150W power resistor]── Bus return
```

### 7.4 Sizing

```
Trip threshold:        54V (6V margin below 60V DRV8323 abs max)
Peak regen current:    24A (worst case, N=20:1)
R = V_clamp / I_peak = 54 / 24 ≈ 2.2Ω
P_peak = V_clamp² / R ≈ 1.3kW (pulse, ~20ms)
P_continuous (gravity backdrive, N=20) ≈ 147W ← sets steady-state resistor rating
```

**Recommendation:** 2.2Ω / 150W aluminum-housed wirewound resistor, thermally coupled to frame or heatspreader.

### 7.5 Connectors

- XT60 in (parallel to PDM XT60 to motor drivers)
- XT60 out / pass-through (per PDM chain design)
- External resistor connector: Anderson SB50 or XT90-rated for pulse current
- Optional: CAN/GPIO status line to a reference motor driver board for diagnostics only — not required for operation

---

## 8. PDM Interface Requirements (send to PDM team)

| Item | Requirement |
|---|---|
| Regen sink capability | A continuous / A peak, per-node and 6-node aggregate. Worst case per node: 24A (N=20:1) |
| Disconnect behavior | Does BMS assert a warning before opening the charge path? Lead time? |
| Guaranteed bus ceiling | Voltage ceiling at motor driver connector during regen, including cable inductance |
| SoC ceiling policy | If PDM never charges above ~4.05V/cell, BMS-trip-mid-regen scenario is eliminated |
| E-stop sequencing | Do all 6 axes decelerate simultaneously? Aggregate case: 150J, up to ~140A system-wide |
| Chopper power tie-in | Chopper board parallels PDM output; confirm no reverse-current path issue (check for series diode in PDM) |

---

## 9. Residual Risk — Mechanical, Not Electrical

Hardware OV trip disables PWM and safes the inverter, but **the limb then free-falls** unless actively braked. Options:
- Hard low-side short (all low FETs on): at 19V back-EMF into ~100mΩ phase resistance → ~180A, exceeds FET/motor ratings. Must be PWM'd with current limit → requires firmware alive, not a true hardware backstop.
- If uncontrolled limb drop is a safety hazard, a **mechanical fail-safe brake** is required — this is outside the scope of the electrical design.

---

## 10. Open Items / Next Steps

1. **Lock gear ratio.** This single decision determines whether Section 7 (external chopper) is required at all.
2. **SPICE validation:** Modify `bus_regen_cascade.cir` — replace fixed regen current source with a *gated* source that switches off at comparator trip; sweep trip latency 0–200µs to confirm C30/comparator margin. Sweep N = 6/10/20 to find the exact chopper-mandatory threshold.
3. Verify DRV8323S absolute max VM against exact datasheet revision in use.
4. Confirm Kv → back-EMF conversion convention (line-to-line vs. per-phase) against ODrive's own documentation — affects the N=20:1 margin call in Section 3.2.

---

## 11. References

- TI **SLVAF66** §7 (project files) — brake vs. coast, external active brake circuit (Fig. 7-2)
- TI **SLUA470**-class app notes — DC-link ripple vs. transient capacitor sizing
- ODrive docs, `docs.odriverobotics.com` — `dc_max_negative_current`, `dc_bus_overvoltage_trip_level`, brake resistor sizing, regen clamp datasheet
- ST **RM0440** — COMP and TIM1 break-input routing (STM32G4 reference manual)
- Wolfspeed SiC MOSFET datasheets — surge capability, switching speed for chopper FET
- TI **UCC27517** datasheet — gate driver for chopper FET
- Project chats: *Bulk capacitance sizing for ODrive motor*, *FOC motor controller design requirements* (`bus_regen_cascade.cir` bench), *60V FOC motor driver schematic design review*
