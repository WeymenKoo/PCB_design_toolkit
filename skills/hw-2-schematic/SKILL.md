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
4. **Part changes.** Adding, removing or changing a part (value, MPN, package, rating) reruns the whole parameter check
   on every line, the BoM build and datasheet acquisition and index (`almanac/07`, "After any part change").
5. **Project symbols** where the library symbol fights readability (pins on the wrong side, two pins of one node):
   draw a box symbol with pins grouped by function and stacked pins for shared nodes.
6. **Notation** from `hwkit.toml` (value units, active-low style, sheet numbering) and `almanac/04_schematic_style.md`.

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
## His notes: schematic checklist and review

His own notes, copied from his EE logbook. Open the one that answers the question in hand.

| Note | Quick answer |
|---|---|
| `references/notes/schematic-capture-checklist.md` | Run this before you call a schematic done. Net-label everything, sanity-check critical values, arrange for readability, and never leave 4 junctions on a node. |
| `references/notes/conveying-design-intent-on-schematics.md` | The schematic is a communication document. If a design decision only lives in your head or the BOM, it will be undone by the next person. |
| `references/notes/pcb-design-review-checklist.md` | Walk the change log against the schematic row by row. Confirm each change is present, correct, and tested. Sign and date. |

His guide's schematic section (sheet formatting, design intent, "other things to do"):
`../hw-7-fab-order/references/how-to-altium-aerodesign.md`, section "Schematic Capture".

"Net label on every net" in his checklist means **naming** every net on its wire. It does not mean connecting pins
only through labels: label-per-pin connectivity is in `almanac/03_dislikes.md`.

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
