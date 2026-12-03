---
name: hw-2-schematic
description: Use to draw, redraw, tidy, colour-code or review a schematic in KiCad or Altium so it reads like a professional engineer drew it, and to prove the drawing is the intended circuit (netlist parity, standard checks).
---

# Schematic capture

A schematic is for the next engineer. It must be the datasheet circuit **and** read like a person drew it: blocks,
wired circuits, power ports, decoupling at its pin, signal left to right. One global label per pin is never
acceptable, however correct (pilot 1: 96 % label-only pins, rejected by the user).

## Gates (run all; a sheet is done only when every required gate passes)

| Gate | How | Limit |
|---|---|---|
| Drawn netlist = intended netlist | `hwkit.parity` (KiCad's own netlister) / altium-monkey compile | 0 mismatches |
| User's standard | `python3 -m hwkit check-sch root.kicad_sch` | 0 REQ failures |
| Wired, not labelled | same | ≤ 30 % label-only pins (user's sheets 1-27 %) |
| Decoupling at its pin | same | median ≤ 60 mm |
| ERC | KiCad 8+ `kicad-cli sch erc` on the user's machine, or Altium compile | 0 errors, warnings triaged |
| Look at it | render PDF → PNG, read every sheet | no text on wires or pins, no crossings that could be avoided |

The look gate is not optional: the checker passed sheets that still had a reference designator on top of a pin.

## Method

1. **Blocks, not parts.** Each circuit is a block drawn once to the standard and reused (hwkit/blocks: USB-C device,
   3.3 V LDO, STM32G0B1 core, CAN FD port). A block states its sources in its docstring and says which pins were
   **not** re-read from a datasheet. New circuit → write the block, review it once, then reuse.
2. **Placement on the sheet** follows the user's patterns: series parts horizontal, shunt parts vertical, feedback
   returning left, supplies up, ground down, connectors at the sheet edge they face on the board.
3. **Wiring.** Power pins get power ports (never labels). Signals get orthogonal wires; tees get a dot; no four-way
   junctions. Hierarchical ports only where a net leaves the sheet. Labels only for a net that would otherwise
   cross the sheet.
4. **Project symbols** where the library symbol fights readability (pins on the wrong side, two pins of one node):
   draw a box symbol with pins grouped by function and stacked pins for shared nodes.
5. **Notation** from `hwkit.toml` (value units, active-low style, sheet numbering) and `docs/STANDARD.md`.

KiCad facts that bit: wires join only at their ends (split wires at every pin and tee, or the net is open);
stacked pins need one power port, not one each; justification of rotated text runs along the rotated axis.

## KiCad

- New sheets from blocks: `python3 -m hwkit build board.py` (drafter `hwkit/draft.py`). Low-level method and
  textbook templates: `references/kicad-schematic-draft.md`.
- Tidy an existing sheet without changing the netlist: `references/kicad-schematic-relayout.md`.

## Altium

- Tidy, align, re-lay-out a `.SchDoc` and prove no net changed: `references/altium-schematic-relayout.md`.
- Net colours by signal family, sheet titles and numbering: `references/altium-schematic-color-coding.md`.
- Read and check through altium-monkey (`AltiumDesign.from_prjpcb(...).compile()` gives nets and components; a
  sheet gives pin connection points, wires, power ports, labels). The checker's Altium adapter is roadmap U2.

## Review (someone else's schematic, or the final pass)

Precision over coverage: a short list of real issues, each with pin and datasheet section. Power tree first, then
each IC pin by pin against its datasheet, then known false positives. → `references/schematic-review.md`.
## Old skill names

These five skills (plus hw-6-mech-cad) replace nineteen. If a reference file says "load skill X", open it here instead:
hw-design-flow, ltspice-package, hv-insulation → **hw-1-planning** · kicad-schematic-draft, kicad-schematic-relayout,
altium-schematic-relayout, altium-schematic-color-coding, schematic-review → **hw-2-schematic** ·
kicad-autolayout, kicad-staged-routing, mixed-signal-pcb-layout, kicad-ground-stitching, kicad-silkscreen →
**hw-3-layout** · bringup-plan → **hw-4-bringup** · reference-deck, pcb-layer-showcase, pcb-product-renders,
kicad-client-package → **hw-5-docs**. Each lives in that skill's `references/` under its old name.

## hwkit (the user's toolkit)

Repository: `github.com/WeymenKoo/PCB_design_toolkit` (AI-run; Claude maintains it). Clone it when the task touches
KiCad files. `python3 -m hwkit <command>`; read `CLAUDE.md` and `docs/ROADMAP.md` there first.

| Command | Does | Proven on |
|---|---|---|
| `build <board.py>` | blocks → schematic → rules → placement → every gate → `docs/report.md` | pilot 2 (CAN FD to USB) |
| `check-sch <root.kicad_sch>` | the user's schematic standard (`docs/STANDARD.md`) | 4 of the user's KiCad projects, LibreVNA |
| `check-pcb <board.kicad_pcb>` | layout house rules and per-project choices | user's FoC and heart boards |
| `rules <x.kicad_pro>` | net classes, colours, `.kicad_dru`, impedance table from `hwkit.toml` | pilot 2 |
| `init <folder>` | `hwkit.toml` with the user's defaults | |
| `profile <boards...>` | metrics table to compare boards | |

Per-project choices (test-point side and labels, assembly sides, value notation, active-low style, fab) live in
`hwkit.toml`; undeclared choices report INFO, never FAIL. Altium files are read through `altium-monkey`
(AGPL, optional; read is trusted, writes are not until Altium reopens the file).
