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
## Old skill names

These five skills (plus hw-6-mech-cad) replace nineteen. If a reference file says "load skill X", open it here instead:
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
