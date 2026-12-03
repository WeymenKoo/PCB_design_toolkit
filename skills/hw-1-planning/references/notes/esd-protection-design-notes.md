<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/esd_protection_design_notes.md`. His own notes. -->
# ESD Protection Design Notes

**Board:** Motor controller (STM32G431, DRV8323, AS5047P, TCAN1051) — USB-C, dual CAN, SPI aux sensor, NTC temp, SWD
**Environment:** Industrial/outdoor, human-handled cables (per design review)
**Status:** Design review complete — see Open Items at end

---

## 1. Standards Reference

| Standard | Scope | Notes |
|---|---|---|
| **IEC 61000-4-2** | General EMC immunity (consumer/industrial) | "Level 4" = 8kV contact / 15kV air. Basis for most connector-level TVS datasheet ratings (USBLC6 family, etc.). |
| **ISO 10605** | Automotive-specific ESD immunity | Derived from IEC 61000-4-2 but harsher: no fixed upper limit (2–15kV contact / 15–25kV air common, up to 30kV on some OEM specs), multiple RC discharge networks (330Ω/150pF up to 330Ω/330pF) giving longer pulse decay (60–600ns) than the standard IEC network. **Relevant if this board sees vehicle/mobile harnessing.** |
| **AEC-Q101** | Automotive qualification for discrete semiconductors | Both USBLC6 family and PESD2CANFD24V-UX are AEC-Q101 qualified. |

**Further reading:**
- TI SLVA954 — ISO 10605 vs IEC 61000-4-2: https://www.ti.com/lit/pdf/slva954
- ST USBLC6-2 datasheet (parasitic inductance math, PSpice model): https://www.st.com/resource/en/datasheet/usblc6-2.pdf
- ST USBLC6-4 datasheet: https://www.st.com/resource/en/datasheet/usblc6-4.pdf
- Nexperia PESD2CANFD24V-U product page: https://www.nexperia.com/products/esd-protection-tvs-filtering-and-signal-conditioning/automotive-esd-protection-and-tvs/lin-can-fd-flexray/PESD2CANFD24V-U.html
- Altium — TVS PCB layout guidelines: https://resources.altium.com/p/pcb-design-guidelines-using-tvs-diode-transient-protection
- JEDEC JEP164 (system-level ESD / SEED design): https://www.jedec.org/standards-documents/docs/jep164

---

## 2. TVS Selection Criteria (checklist used in this review)

1. **Working voltage (VRWM)** ≥ max signal swing on that line, with margin.
2. **Clamping voltage (VCL)** at rated pulse current < absolute-max rating of the downstream IC pin.
3. **Capacitance** — must not degrade signal integrity on high-speed lines (see USB HS note below).
4. **Placement** — TVS is the *first component* seen coming in from the connector; short, low-inductance ground/chassis return. Every extra mm of return-path inductance directly raises the effective clamping voltage seen at the IC (ST datasheet shows ~31V → >300V with 10mm/6nH of trace under an 8kV strike).

---

## 3. Connector-by-Connector Audit

| Connector | Signals | ESD device | Status / Action |
|---|---|---|---|
| J9 – USB-C | D+/D− | USBLC6-2SC6 (D1) | ✅ Correct, textbook implementation |
| J9 – USB-C | VBUS | CR3 "SN5B17PL-TP" | ⚠️ Part number unverified in any distributor DB — **confirm before BOM lock**. Must sit *before* any OR-ing diode (see §4.1). |
| J9 – USB-C | CC1/CC2 | none (5.1kΩ Rd pulldowns only — functional, not ESD) | ⚠️ Consider adding protection given exposed human-handled connector |
| J9 – USB-C | SBU1/SBU2 | none | OK if genuinely unused/unrouted — confirm |
| J3 – SPI AUX | CLK/MISO/MOSI/CS | D13+D14 (2× PESD2CANFD24V-UX) | ✅ Full 4-channel coverage |
| J3 – SPI AUX | +5V/+3V3 pins to sensor | none identified | ⚠️ Confirm whether power pins need protection given exposure |
| J7/J8 – CAN | CAN_H/CAN_L | D10/D12 (PESD2CANFD24V-UX) | ✅ Correct, purpose-built automotive part |
| J6 – spare CAN pads | CAN_H/CAN_L | none (bare solder pads) | ⚠️ **Gap** — higher risk than housed connectors (no shell/strain relief). Add 3rd PESD2CANFD24V-UX + local chassis stitch. |
| J10 – Temperature (NTC) | MOT_NTC_H/L | none | ⚠️ **Gap** — off-board harness to motor, outdoor/human-handled. Add TVS referenced to 3V3 (see §4.3) + series R (~100Ω–1kΩ) + small cap (1–10nF) to GND. |
| J11 – SWD (Tag-Connect) | RESET/SWCLK/SWDIO/+3V3 | C97 (100pF filter cap on SWDIO only) | ✅ No action needed — confirmed lab/production-fixture only, never exposed |

---

## 4. Design Decisions & Rules Established

### 4.1 TVS vs. OR-ing/blocking diode
- An OR-ing diode is a **forward-conduction** device, not characterized for repetitive ESD pulse energy in reverse.
- **Rule: TVS goes before the OR-ing diode** (connector side), never after.
  `Connector → TVS (to chassis) → OR-ing diode → system rail`
- This also preserves USBLC6-2SC6's rail-clamp topology: its VBUS pin must reference the *raw, unprotected* VBUS net for the internal zener clamp to work as characterized. Inserting a diode between the connector and that pin adds series impedance into the clamp path itself.
- Consequence: if the OR-ing diode merges two power sources (e.g., USB + external DC-in), **each input needs its own TVS at its own point of entry** — a single downstream TVS protects neither input properly.

### 4.2 TVS ground reference: chassis vs. signal GND
- **Rule: TVS returns to chassis, not signal/board GND** (this board already does this correctly on D10/D12/D13/D14 via the `CHASSIS` net).
- Signal GND and chassis GND should be tied at a **single point** (e.g., an RC network) located away from all TVS return paths — never route a TVS return through that RC junction, since the resistor adds impedance directly into the discharge path and defeats the purpose of the chassis bond.
- Each connector's TVS gets its own short, direct trace to a local chassis pour/stitch.

### 4.3 TVS voltage reference (for rail-clamp topologies only)
- Applies only to devices with a dedicated rail-reference pin (e.g., USBLC6 family), not to simple line-to-GND devices like PESD2CANFD24V-UX.
- **Rule: reference the TVS's rail pin to the same rail that powers the protected circuit** (e.g., 3V3 line protection → reference to 3V3, not 5V).
- Referencing to a higher rail than the signal's actual supply creates a dead band where the line can exceed the downstream IC's absolute max rating before the TVS clamp engages (steering diode doesn't turn on until rail-voltage + ~0.6V).
- The reference rail node at the TVS should be locally decoupled (bulk cap nearby) so it doesn't bounce when it absorbs diverted current during a strike.

### 4.4 Part-specific notes
- **USBLC6-2SC6 vs. USBLC6-4SC6**: same SOT23-6L footprint, **not pin-compatible**. 2-ch part: pins 1&6 = I/O1 (same net), pins 3&4 = I/O2. 4-ch part: pins 1/3/4/6 are four independent I/O nets. Swapping requires re-layout, not just a BOM substitution.
- **PESD2CANFD24V-UX** (~6pF, 24V standoff, 42V clamp): correct/ideal for CAN_H/CAN_L (all 3 access points). Also viable for SPI, NTC, VBUS, CC/SBU (slow/low-speed lines) as a BOM-consolidation move.
- **Not recommended for USB D+/D−**: USB 2.0 HS signal integrity budget is ~2pF; PESD2CANFD24V-UX's ~6pF risks eye-diagram degradation (rise/fall time) at 480Mbps per published ESD-device eye-diagram comparisons. Keep USBLC6-2SC6 dedicated to D+/D−.

---

## 5. BOM Consolidation Plan

| Net function | Recommended part | Instances |
|---|---|---|
| USB D+/D− | USBLC6-2SC6 | 1 |
| SPI AUX (CLK/MISO/MOSI/CS) | USBLC6-4SC6 (replaces 2× PESD2CANFD24V-UX) — *or* PESD2CANFD24V-UX for further consolidation | 1 |
| CAN H/L — J7, J8, J6 | PESD2CANFD24V-UX | 3 |
| NTC temp (J10) | PESD2CANFD24V-UX (simple, no rail-reference needed) *or* 3.3V-referenced rail-clamp array (tighter margin) | 1 |
| USB VBUS | TBD pending CR3 part verification | 1 |
| CC1/CC2 | TBD — pending exposure decision | — |

**Target: 2–3 distinct ESD part numbers total** (USBLC6-2SC6, PESD2CANFD24V-UX, optionally USBLC6-4SC6), down from 5+ line items in the original schematic, while closing the J6/J10 gaps.

---

## 6. Open-Source Reference Designs

| Project | Relevance | Link |
|---|---|---|
| ODrive (ODriveHardware) | Closest architectural match — STM32 + CAN + USB + encoder + gate driver | https://github.com/odriverobotics/ODriveHardware |
| ODrive USB-CAN Adapter | VBUS OR-ing diode + PTC fuse + 33V clamp reference | https://docs.odriverobotics.com/v/latest/hardware/usb-can-datasheet.html |
| mjbots moteus | Apache-2.0, full KiCad source, CAN-FD servo controller, multiple HW revisions to diff | https://github.com/mjbots/moteus |
| CANable 2.0 | Open (KiCad) USB-to-CAN adapter — USB + CAN_H/L + power | https://canable.io/ |
| CANvas (Source Robotics) | Open slcan USB-CAN adapter with public TVS rationale | https://source-robotics.com/products/canvas-usb-to-can-adapter |
| RudolphRiedel/USB_CAN-FD | Open USB-to-CAN-FD interface, second data point on CAN-FD TVS selection | https://github.com/RudolphRiedel/USB_CAN-FD |

---

## 7. Open Items

- [ ] Verify CR3 "SN5B17PL-TP" is genuinely a VBUS-rated TVS (not a rectifier/OR-ing diode) — part not found in any distributor database during review.
- [ ] Confirm whether J3's +5V/+3V3 sensor power pins need ESD protection (currently only the 4 SPI signal lines are covered).
- [ ] Decide on CC1/CC2 and SBU1/SBU2 protection given human-handled outdoor exposure.
- [ ] Confirm J6 net assignment matches J7/J8 (spare CAN pads) before adding the 3rd PESD2CANFD24V-UX.
- [ ] Finalize J10 TVS choice: PESD2CANFD24V-UX (simplicity) vs. 3.3V-referenced rail-clamp part (tighter margin) — add series R + decoupling cap either way.
- [ ] If a literal single-part BOM (PESD2CANFD24V-UX everywhere incl. USB D+/D−) is still desired, validate against actual USB PHY eye-diagram/compliance testing before committing — not recommended from datasheet comparison alone.
