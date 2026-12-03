---
name: hw-7-fab-order
description: Use to turn a finished KiCad or Altium board into a fab and assembly order - Gerbers, drill, BoM and pick-and-place for JLCPCB, part numbers and stock, rotation check, checkout settings - or to plan a DigiKey order.
---

# Fabrication and ordering

The board is done when it is ordered correctly. Most expensive mistakes here are silent: a wrong part matched by
an auto-matcher, an IC rotated 90°, a stale Gerber. Every output is regenerated from the source in one step and
looked at before upload.

## Before generating anything

- DRC 0, schematic parity 0, ERC clean, zones refilled, revision number the same on silkscreen, schematic and BoM
  (`hw-3-layout` gates). Never call the board fab-ready yourself; the user signs it off.
- BoM consolidated (`hw-1-planning`): one part per value and function, JLCPCB **Basic** parts wherever one will do.
  Extended parts cost a feeder fee per part per order (his guide: about $3 each).
- Every line has a **manually entered** LCSC/JLCPCB part number, checked against the part page (footprint, value,
  voltage, tolerance). His rule: auto-matching is unreliable and has given wrong parts. Check stock on the order day.

## Outputs

| Output | KiCad | Altium |
|---|---|---|
| Gerbers + drill | `kicad-cli pcb export gerbers` + `kicad-cli pcb export drill`, zip | Outjob: Gerber X2 + NC drill, F9; zip the `.gbr` files as `GBR <project>.zip` |
| Pick and place (CPL) | `kicad-cli pcb export pos --format csv --units mm` | Outjob assembly output |
| BoM | from the schematic, with an LCSC column | Outjob BoM, LCSC numbers entered by hand |
| Schematic PDF | `kicad-cli sch export pdf` | Outjob schematic documentation |

JLCPCB formats `[source: jlcpcb.com help articles, read 2026-12-03]`:
- CPL: Designator, Mid X, Mid Y, Layer (Top/Bottom), Rotation; millimetres; positive rotation is counter-clockwise; csv/xls/xlsx.
- BoM: Comment (value/spec), Designator, Footprint, plus the LCSC part number; csv/xls/xlsx. Designators must not
  differ only by letter case (JLCPCB upper-cases them).
- KiCad's position-file headers and rotation conventions do not match JLCPCB's for every footprint: rename the columns
  and check rotations in JLCPCB's preview, part by part, for every IC, diode, LED, connector and polarised capacitor.

## Upload and checkout (his settings, `references/how-to-altium-aerodesign.md`)

1. Open the Gerbers in a viewer before upload, every time. Wrong file or a broken export is caught here or not at all.
2. Board under 100 × 100 mm if possible (price step). Prototype quantity 5.
3. Lead-free HASL unless there is a reason; leave other defaults (changes add cost). No stencil when JLCPCB assembles.
4. PCBA on, quantity 2 unless more are needed; **Standard** PCBA when parts are on both sides; prefer single-sided.
5. Upload BoM and CPL, process, fix any designator mismatch between the two files.
6. Check every line's part and quantity again, and **every polarised or ambiguous part's orientation** in the 3D preview.
7. Hand-solder or special-process parts: compare their assembly fee with DigiKey plus hand assembly.
8. Shipping: the duties-paid option (his choice: it arrives without a trip to a customs depot).

## DigiKey

Only for a critical part with no JLCPCB equivalent, a large order that amortises shipping, or urgency
(`references/notes/supplier-selection-jlcpcb-vs-digikey.md`). Use a list for a whole PCBA, a cart for a few parts;
check out above the free-shipping threshold ($100 in his guide). DigiKey is also where symbols, footprints and 3D
models come from.

## His notes

| Note | Quick answer |
|---|---|
| `references/how-to-altium-aerodesign.md` | His full AeroDesign guide: selection, schematic, layout headings, manufacturing, JLCPCB and DigiKey checkout, KiCad import, multi-board |
| `references/notes/altium-outjob-setup.md` | Configure an Outjob once, regenerate everything with F9 |
| `references/notes/supplier-selection-jlcpcb-vs-digikey.md` | JLCPCB Basic first; DigiKey only for critical, bulk or urgent |

## The almanac (read first, update last)

`github.com/WeymenKoo/PCB_design_toolkit` is the user's PCB almanac. Before work: `CLAUDE.md`, then
`almanac/00`-`03` (profile, likes, **dislikes**) and the file for this stage. Never produce anything listed in
`almanac/03_dislikes.md` without asking. When the user states a preference, rejects an output or finishes a board,
record it in the almanac as `CLAUDE.md` describes and merge by pull request.
