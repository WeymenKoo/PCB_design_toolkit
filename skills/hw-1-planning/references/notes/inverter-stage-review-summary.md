<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/inverter_stage_review_summary.md`. His own notes. -->
# Inverter Stage Review — ISC030N10NM6 + DRV8323 Gate Drive

**Project:** 60V FOC motor driver (robotic joint actuator), STM32G431 + DRV8323SRTVR
**Scope of this chat:** MOSFET capability check, DRV8323 configuration, gate turn-off diode selection

---

## 1. MOSFET Napkin Analysis — Infineon ISC030N10NM6

**Assumptions:** 60V bus, 40kHz switching, evaluated at 10A / 20A / 30A RMS per phase (continuous).

### Conduction loss
`P_cond,leg ≈ I_rms² × RDS(on,hot)`, using RDS(on,hot) ≈ 6mΩ (≈2× the 25°C max value, per datasheet Diagram 9 normalization).

| I_rms/phase | P_cond/leg | Total (3 legs) | ~per FET |
|---|---|---|---|
| 10 A | 0.6 W | 1.8 W | 0.3 W |
| 20 A | 2.4 W | 7.2 W | 1.2 W |
| 30 A | 5.4 W | 16.2 W | 2.7 W |

### Switching loss
`P_sw,FET ≈ 0.5 × V_bus × I × (tr+tf) × f_sw`, using datasheet tr=4.5ns, tf=5.3ns.

| I_rms/phase | P_sw/FET | Total (6 FETs) |
|---|---|---|
| 10 A | 0.12 W | 0.7 W |
| 20 A | 0.24 W | 1.4 W |
| 30 A | 0.35 W | 2.1 W |

### Thermal check (R_thJA = 50°C/W, 6cm² single-layer copper, Ta=40°C)

| I_rms/phase | P_total/FET | ΔT | Tj | Verdict |
|---|---|---|---|---|
| 10 A | 0.42 W | 21°C | 61°C | Large margin |
| 20 A | 1.44 W | 72°C | 112°C | Comfortable (~63°C margin) |
| **30 A** | **3.05 W** | **152°C** | **192°C** | **Exceeds 175°C max Tj** — needs more copper/thermal vias, paralleled FETs, or confirmation that 30A is peak not continuous |

### Gate charge / charge pump budget
Established ceiling: 100nC at 40kHz with 2× margin (DRV8323 charge pump = 25mA). ISC030N10NM6 Qg,max = 69nC — comfortably inside budget, ~31nC headroom (room to push switching frequency to ~55–58kHz if ever needed).

**Overall verdict:** MOSFET/driver pairing is sound at the 10–20A/phase design target with real thermal margin. 30A continuous is the number to watch — thermally marginal on a minimal-copper single-layer footprint.

---

## 2. DRV8323 Configuration Recommendation

Derived from TI's IDRIVE sizing equations (SLVSDJ3D):
`I_DRIVEP > Qgd/tr`, `I_DRIVEN > Qgd/tf`

Using Qgd,max = 14nC and target tr=100ns / tf=50ns (moderate slew, snubber-friendly):

| Parameter | Recommendation | Basis |
|---|---|---|
| PWM mode | 6x independent PWM | Matches STM32G431 TIM1/HRTIM complementary channels; full control over dead time/snubber timing |
| IDRIVEP_HS/LS | 140 mA (SPI step 0101b) | Qgd,max/100ns |
| IDRIVEN_HS/LS | 280 mA (SPI step 0101b) | Qgd,max/50ns — faster turn-off than turn-on (standard practice to limit shoot-through/reverse-recovery risk) |
| TDRIVE | 500 ns (min setting) | Qg,max(69nC)/140mA ≈ 493ns |
| Dead time | Start at 100 ns | FET's td(off)+tf ≈ 28ns; DRV8323 also does adaptive VGS-monitored dead-time insertion on top |
| VDS_OCP | ~0.3–0.6 V | VDS_OCP > Imax × RDS(on,hot,max); tune to real Imax target |
| CSA gain | Not yet set | Depends on shunt resistor value (not yet specified) |

---

## 3. Gate Turn-Off Diode: PMEG6020ER vs. 1N4148

**Question:** consolidate BOM by using PMEG6020ER (already used elsewhere) instead of 1N4148 for the gate turn-off diode.

| Parameter | 1N4148 | PMEG6020ER |
|---|---|---|
| VR (reverse) | 100 V | 60 V |
| VF @ ~280mA | ~0.85–1.0 V | ~0.35 V |
| **Junction capacitance** | **4 pF max** | **240 pF typ @ VR=1V, 80 pF @ VR=10V** |
| Reverse recovery | 4 ns | ~0 (majority carrier) |
| IFRM (repetitive peak) | 500 mA | 2 A (overkill) |

**Verdict: keep 1N4148.** The gate turn-off diode's job is to be a low-capacitance bypass around the turn-on resistor during the turn-off transition. Schottky diodes trade lower VF for larger junction area → much higher capacitance; at 40kHz+ with fast switch-node dv/dt, PMEG6020ER's 240pF would partially bypass the turn-on resistor even during turn-on (defeating the intended slew control) and adds another capacitive coupling path for switch-node noise into the gate. 1N4148 is purpose-built for exactly this low-Cj, fast-transition role.

**LCSC alternative if a Schottky is still wanted elsewhere** (not recommended for this specific gate-loop role): PMEG2010BEA,115 (20V/1A, SOD-323, LCSC C455041, ~$0.21–0.29) — smaller die/lower Cj than PMEG6020ER but still not in 1N4148's class.

### Follow-up challenge — re-examined with numbers

An earlier design-review pass (with the previous MOSFET, IPT015N10N5, Qg≈211nC) had flagged that 1N4148 "may be undersized at 1A+ gate current spikes" and suggested BAT54/PMEG2010 — because a 50ns rise-time target on that FET implied ~1.6A peak gate current, which would exceed 1N4148's 500mA repetitive rating (IFRM) by 3×.

**That concern no longer applies** with the ISC030N10NM6 + the IDRIVEN=280mA setting derived above: 280mA vs. 500mA IFRM leaves ~1.8× margin. The premise that motivated the original Schottky suggestion changed when the MOSFET changed.

**Bigger question raised:** the R+diode asymmetric turn-on/turn-off network is a workaround for gate drivers with only one fixed drive current. The DRV8323's Smart Gate Drive already provides independently programmable IDRIVEP (source) and IDRIVEN (sink) via SPI — the same asymmetry, implemented internally. TI's own app note (SLVAF66) recommends a single small/0Ω series resistor as the external gate network when using Smart Gate Drive, not a full R+diode bypass. 

**Open decision for the project:** either (a) keep the diode network for finer asymmetry control or as an H/W-mode fallback, with the current-rating question now settled, or (b) delete the diode and second resistor entirely, do all asymmetry via IDRIVEP/IDRIVEN SPI registers, and use TI's recommended single small/0Ω series resistor — a larger real BOM/footprint reduction than any diode part-number swap, and it removes the gate-loop capacitance concern outright.

---

## Open items / next steps
- Decide: keep external asymmetric diode network, or consolidate onto IDRIVEP/IDRIVEN + single series resistor per TI's Smart Gate Drive guidance
- Confirm real continuous vs. peak current target for the inverter (10A assumed; 30A flagged as thermally marginal on current footprint)
- Confirm exact role of 1N4148 in the LM5069 circuit before considering any diode consolidation there
- Build SPICE half-bridge model (Qgd/Ciss/Coss/Crss curves + DRV8323 IDRIVE current sources) to validate VDS ringing, dead-time diode conduction loss, and finalize IDRIVE/dead-time/snubber values before layout
- Determine CSA gain once shunt resistor value is set
