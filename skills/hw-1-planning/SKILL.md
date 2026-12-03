---
name: hw-1-planning
description: Use for any new board, power stage or revision before schematic work starts, and for simulation and safety spacing: requirements, napkin calcs, SPICE, parts, thermal, BoM, standards, isolation. KiCad and Altium.
---

# Hardware design and planning

The user is an EE who wants a collaborator, not a lookup tool. Move a design through fixed stages in order, refuse
to skip ahead, and ask about requirements instead of inventing them. Every number gets a source.

## Stages (each ends with a short checkpoint the user can approve)

1. **Requirements.** Rails (nominal, max, transient), currents (continuous, peak, fault), interfaces and speeds,
   environment, enclosure, safety class, fab target, governing standard. If told to proceed, state assumptions in
   one block at the top. → `references/hw-design-flow.md` (full question list, sourcing rules).
2. **Napkin calcs.** First principles: power, stress, loss, timing. Equation, then number, then source.
3. **SPICE where it answers a question.** Folder package, readable `.asc`, directives entered, results checklist.
   → `references/ltspice-package.md`.
4. **Parts.** DigiKey.ca and JLCPCB/LCSC (Basic vs Extended, stock, EOL). Pinouts from the datasheet **pin table**,
   never from a package figure or from memory (memory got ISO1042 pin 11 wrong; an automatic read of an ST
   package figure gave wrong STM32 pins; the table gave the right ones).
5. **Power and thermal.** RθJA with the real copper, ceramic DC-bias derating, inductor saturation at peak.
6. **BoM consolidation.** Merge values and families; keep a part when merging costs margin.
7. **Hand-off** to hw-2-schematic with: block list, pin map per IC with sources, rails, assumptions.

## Failure-mode checks (stage 2 and again before layout)

Clamp sets the ceiling (TVS clamp vs FET/IC abs max, ≥20 % margin) · gate charge × f_sw vs driver ·
OCP that cannot trip · CSA gain and ADC headroom · sensorless at stall · shared boot/debug pins (BOOT0 on a CAN RX
cost a revision) · analog supply isolation · hardware E-stop independent of firmware · transceiver and regulator
supply minimum at worst-case cable drop (USB 4.4 V vs a 4.5 V CAN transceiver).

## Isolation and HV

Any two nets more than ~50 V apart, mains, patient or user-touchable: IEC 60664-1 voltage-block method (TI SLUAAR5),
cross-check IPC-2221B, overlay 61010/60601/62368, ×1.2 for fab tolerance, output as KiCad/Altium rules.
→ `references/hv-insulation.md`. In hwkit: `pilots/multiprotocol_debugger/tools/iec60664_calc.py` in branch `archive/toolkit-v0.1`.

## Stackup and impedance

Pick the fab's standard stack first (JLCPCB 4-layer 1.6 mm: JLC04161H-7628, L1-L2 0.2 mm prepreg, er 4.6).
`hwkit rules` computes widths in closed form (±8 %) and marks them **UNCONFIRMED** until the fab calculator's value is
recorded in `hwkit.toml [impedance.confirmed]`. Never present an estimate as a fab number.

## KiCad / Altium

Planning is tool-agnostic. Output the constraint set once (net classes by name pattern, widths, clearances, diff
pairs, isolation) and apply it with `hwkit rules` (KiCad) or as an Altium rule list the user pastes (Altium rule
writing through altium-monkey is not yet proven).

## Output

Markdown by default. A design record to keep → hw-5-docs (reference deck or doc).
## His notes: component and power design (by question)

His own notes, copied from his EE logbook. Open the one that answers the question in hand.

| Note | Quick answer |
|---|---|
| `references/notes/power-topology-selection.md` | Vout < Vin and efficiency matters → buck. Vout > Vin → boost. Small step-down, low noise, low current → LDO. |
| `references/notes/synchronous-buck-converter.md` | Replace the freewheeling diode with a second FET to kill the diode drop. Switching frequency is the central trade: low fsw is efficient but needs bigger L and C. |
| `references/notes/mosfet-power-losses.md` | Two buckets: conduction loss (I²·Rds(on), dominant at high current and low frequency) and switching loss (dominant at high frequency). Turn-on and turn-off are calculated separately. |
| `references/notes/mosfet-ideal-diode-oring.md` | Replace an ORing Schottky with an N-channel MOSFET plus a controller. You lose the forward drop and the heatsink, you gain a control IC and some complexity. |
| `references/notes/hot-swap-circuit-design.md` | Controls inrush when a board is connected to a live bus by ramping a series FET on slowly. The FET must survive that ramp inside its safe operating area. |
| `references/notes/current-sense-topologies.md` | High-side sensing sees load current and catches shorts to ground but needs a common-mode-capable amplifier. Low-side is simpler but puts impedance in the ground return. |
| `references/notes/fuse-selection-and-derating.md` | Pick trip time from what the load can survive, then derate current rating for ambient temperature. And ask first whether a fuse is the right answer at all. |
| `references/notes/tvs-diode-key-specifications.md` | Set VRWM above your max operating voltage, IPP above your surge current, and VCLAMP below the protected part's absolute maximum. Those three, in that order. |
| `references/notes/ceramic-capacitor-dielectric-codes.md` | C0G/NP0 = stable and low value, use for timing and precision. X7R/X7S = high value per volume but drifts with voltage, temperature and age — decoupling and bulk only. |
| `references/notes/resistor-power-derating.md` | Spec a resistor rated for at least 1.5–2x the calculated dissipation, then check the manufacturer's temperature derating curve at your actual ambient. |
| `references/notes/pulse-withstanding-resistors.md` | Laser-trimmed resistors that survive short high-energy pulses. Use them where inrush dumps energy into a small package — soft-start on a hot-swap, for example. |
| `references/notes/voltage-divider-sizing.md` | Vout = Vin × R2/(R1+R2). Keep the pair in roughly 1k–100k: small enough that the load doesn't shift it, large enough that you aren't burning current. |
| `references/notes/decoupling-capacitor-selection.md` | One capacitor per power pin, roughly 10 nF–1 µF, placed as close to the pin as physically possible. Add bulk electrolytic separately for load steps. |
| `references/notes/through-hole-vs-surface-mount.md` | THT for high power, rework, and things you expect to break or swap. SMD for density, cost, assembly, and everything else. |
| `references/notes/scope-creep.md` | A feature or modification introduced after the design cycle started — outside the original scope. Usually said as a warning. |
| `references/notes/lm5069.md` | Hot-swap controller used for the Project Z power board inrush design. Sets soft-start ramp, current limit, and UVLO around an external series FET. |
| `references/notes/isl8117a.md` | Synchronous buck controller used for the AeroDesign 16.4 V to 5 V power module. Switching frequency set by a resistor from RT to GND. |
| `references/notes/ina214.md` | Current-sense amplifier used with a 0.5 mΩ shunt on the Power Monitor CAN board. |
| `references/notes/mcp2551.md` | CAN transceiver on the Power Monitor CAN board. |
| `references/notes/bno055.md` | 9-axis IMU used on the Simple Flight Controller. Onboard fusion outputs orientation directly. |

### Worked examples from his FoC motor controller (read before a similar block)

| Note | Use it for |
|---|---|
| `references/notes/motor-controller-input-protection-summary.md` | 60 V input protection, LM5069 hot-swap sizing, why two-stage TVS was ruled out |
| `references/notes/esd-protection-design-notes.md` | TVS placement rules: before the ORing diode, return to chassis, reference rail = protected rail |
| `references/notes/estop-design-summary.md` | Four-tier hardware e-stop on one signal, power sequencing, re-arm conditions |
| `references/notes/inverter-stage-review-summary.md` | MOSFET napkin analysis, DRV8323 gate-drive settings, gate turn-off diode choice |
| `references/notes/bulk-capacitance-summary.md` | DC-link bulk capacitance from ripple current, ESR and frequency |
| `references/notes/brake-chopper-analysis.md` | When regeneration needs a brake chopper and when the bus can absorb it |
| `references/notes/stm32g431-pin-assignment.md` | MCU pin assignment method and cautions |
| `references/notes/foc-can-si-review-and-node-id.md` | CAN/SPI signal-integrity review, CAN node ID by resistor-divider strap |

Component selection in his own guide (requirements, constraints, goals; package choice; JLCPCB Basic vs Extended):
`../hw-7-fab-order/references/how-to-altium-aerodesign.md`, section "Component Selection".

## Old skill names

These skills (hw-1 to hw-8) replace nineteen older ones. If a reference file says "load skill X", open it here instead:
hw-design-flow, ltspice-package, hv-insulation → **hw-1-planning** · kicad-schematic-draft, kicad-schematic-relayout,
altium-schematic-relayout, altium-schematic-color-coding, schematic-review → **hw-2-schematic** ·
kicad-autolayout, kicad-staged-routing, mixed-signal-pcb-layout, kicad-ground-stitching, kicad-silkscreen →
**hw-3-layout** · bringup-plan → **hw-4-bringup** · reference-deck, pcb-layer-showcase, pcb-product-renders,
kicad-client-package → **hw-5-docs**. Each lives in that skill's `references/` under its old name.

## The almanac (read first, update last)

`github.com/WeymenKoo/PCB_design_toolkit` is the user's PCB almanac. Before work: `CLAUDE.md`, then
`almanac/00`-`03` (profile, likes, **dislikes**) and the file for this stage. Never produce anything listed in
`almanac/03_dislikes.md` without asking. When the user states a preference, rejects an output or finishes a board,
record it in the almanac as `CLAUDE.md` describes and merge by pull request.

## hwkit (optional helpers in the almanac's `tools/`)

Run from `tools/` with `python3 -m hwkit <command>`.

| Command | Does |
|---|---|
| `check-sch <root.kicad_sch>` | schematic against the user's standard (`almanac/04`) |
| `check-pcb <board.kicad_pcb>` | layout house rules and per-project choices (`almanac/05`) |
| `profile <boards...>` | measure a finished board for the almanac |
| `rules <x.kicad_pro>` | net classes, colours, `.kicad_dru`, impedance table from `hwkit.toml` |
| `init <folder>` | `hwkit.toml` with the user's defaults |
| `build <board.py>` | blocks → schematic → rules → placement → gates (example: `examples/can_usb_adapter/`) |

Per-project choices (test-point side and labels, assembly sides, notation, fab) live in the project's `hwkit.toml`;
undeclared choices report INFO, never FAIL. Altium files are read through `altium-monkey` (AGPL, optional; reads are
trusted, writes are not until Altium reopens the file).
