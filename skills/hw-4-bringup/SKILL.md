---
name: hw-4-bringup
description: Use when a new or revised board is about to be powered for the first time, or firmware is about to drive a power stage: pre-power checklist, staged tests with hard limits, measurement log, findings for the next revision.
---

# PCB bring-up

Goal: learn everything the board can tell you without destroying it. Every step has a limit set before the step,
and a measured value written down after it.

## Inputs to gather first

The schematic PDF, BoM, `hwkit` gate report if the board came from the toolkit (`docs/report.md`: what was and was
not checked, which pins were not re-read from a datasheet), test-point list, firmware state, available instruments
(current-limited supply, scope, e-load, thermal camera). Ask what is unknown; do not invent limits.

## Phases (full method, templates and wording → `references/bringup-plan.md`)

0. **Before power:** visual and microscope, rail-to-ground resistance on every rail (record, compare between
   boards), polarity of polarised parts, orientation marks, the "not re-read" pins from the design record.
1. **Rails only, current-limited:** set limit from the napkin budget (e.g. pilot 2: ~30 mA at 3.3 V plus the
   transceiver's 70 mA max dominant from 5 V), ramp, measure every rail at its test point, thermal check.
2. **MCU alive, outputs locked:** SWD connect, clock check, LEDs, bootloader path (DFU button, BOOT0 option bits).
3. **Interfaces one at a time:** USB enumerate, then CAN in listen-only first, then termination, then transmit.
   For power stages: staged actuation with caps on current, duty and time.

## Measurement log

One row per measurement: step, net/test point, expected (with source), measured, pass/fail, note. Keep it as a
Sheet or CSV beside the project; it becomes the evidence for the next revision.

## Output

- Bring-up checklist (markdown or doc), staged with limits.
- Measurement log template.
- **Rev N+1 findings list**: each with symptom, cause, fix, and which toolkit rule or block must change so the
  mistake cannot recur (feed it back to hwkit as a rule or a block docstring note).

## KiCad / Altium

Tool-agnostic. Test-point names come from the board (`hwkit` labels them with the net name on the declared side);
export the list with `kicad-cli pcb export pos` or Altium's test-point report.
## His notes: test

His own notes, copied from his EE logbook. Open the one that answers the question in hand.

| Note | Quick answer |
|---|---|
| `references/notes/esd-test-setup-notes.md` | Grounding a metallic housing can make ESD results worse, not better. Test both configurations before assuming. |

Debugging habits from his co-op work (`almanac/07_engineering_checks.md`): verify the measurement chain before
believing a reading; when a protection part fails to protect, compare the RC time constants of the protection
network and the part it protects.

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
