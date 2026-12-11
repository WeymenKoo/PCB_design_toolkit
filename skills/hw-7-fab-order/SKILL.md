---
name: hw-7-fab-order
description: Use to turn a finished KiCad or Altium board into a fab and assembly order - Gerbers, drill, BoM and pick-and-place for JLCPCB, part numbers and stock, rotation check, checkout settings - or to plan a DigiKey order.
---

# Fabrication and ordering

The board is done when it is ordered correctly. Most expensive mistakes here are silent: a wrong part matched by
an auto-matcher, an IC rotated 90°, a stale Gerber. Every output is regenerated from the source in one step and
looked at before upload, by scripts wherever a script can do it.

## Who does what

His old guide did all of this by hand in dialogs. Now (he, 2026-12-03: "a lot of what was said there was done before
automation and AI"):

| Step | Done by |
|---|---|
| Gates, generating every output in one run, format conversion, cross-checks, part and stock verification, rendering the Gerbers and looking at them | Claude with scripts |
| Final look at the fab's placement preview, sign-off, payment | him |

Never call the board fab-ready yourself; he signs it off.

## Before generating anything

- DRC 0, schematic parity 0, ERC clean, zones refilled, revision the same on silkscreen, schematic and BoM
  (`hw-3-layout` gates).
- BoM consolidated (`hw-1-planning`): one part per value and function, JLCPCB **Basic** parts wherever one will do
  (Extended parts cost a feeder fee per part per order).
- **Part numbers live at the source**: an LCSC field on every symbol (from the block, or `almanac/06` for parts he
  has used). The BoM is generated from those fields; nothing is typed into an exported file. His rule still holds:
  the fab's automatic matching is unreliable, so every number is verified against the part page (value, package,
  voltage, tolerance) and stock is checked on the order day.
- If any part changed since the last full check: rerun the parameter check on every line, rebuild the BoM and redo
  datasheet acquisition and index first (`almanac/07`, "After any part change").

## Outputs, in one run

| Output | KiCad | Altium |
|---|---|---|
| Gerbers + drill | `kicad-cli pcb export gerbers`, `kicad-cli pcb export drill`, zipped | Outjob (Gerber X2 + NC drill) |
| Pick and place (CPL) | `kicad-cli pcb export pos --format csv --units mm`, then converted | Outjob assembly output |
| BoM | from schematic fields, with the LCSC column | Outjob BoM with the supplier-number parameter |
| Schematic PDF | `kicad-cli sch export pdf` | Outjob |

Script the run per project (one command or one Outjob) so a revision cannot ship with a stale file. hwkit has no
fab-output command yet; when one is written it goes in the almanac's `tools/`.

JLCPCB formats `[source: jlcpcb.com help articles, read 2026-12-03]`:
- CPL: Designator, Mid X, Mid Y, Layer (Top/Bottom), Rotation; millimetres; positive rotation counter-clockwise.
- BoM: Comment, Designator, Footprint, plus the LCSC part number. Designators must not differ only by letter case.
- csv, xls or xlsx for both.

## Automatic checks before upload

1. Every fitted designator in the BoM is in the CPL and the reverse; DNP parts are in neither.
2. Every BoM line has a verified LCSC number, in stock for the order quantity; Basic/Extended count and fee reported.
3. CPL converted to JLCPCB's columns; rotations corrected per footprint family where KiCad's or Altium's zero differs
   from JLCPCB's (keep the correction table with the script and extend it when a preview shows a wrong part).
4. Gerbers rendered to images, every layer looked at: outline closed, drill aligned, silkscreen revision right,
   no missing layer. Compare against the previous revision when there is one.
5. Board size against the 100 × 100 mm price step.

## Order settings (his defaults; decisions, not steps)

Lead-free HASL. 5 boards, 2 assembled unless he asks for more. Single-sided assembly unless space forces two sides
(two sides needs Standard PCBA). Other options at default: changes add cost. No stencil when JLCPCB assembles.
Duties-paid shipping. Parts with a special assembly fee: compare with DigiKey plus hand soldering and tell him.

Last manual step, his: in JLCPCB's placement preview, confirm the orientation of every IC, diode, LED, polarised
capacitor and connector. Give him the list of those designators so nothing is skipped.

## DigiKey

Only for a critical part with no JLCPCB equivalent, a large order that amortises shipping, or urgency
(`references/notes/supplier-selection-jlcpcb-vs-digikey.md`). Build the cart or list from the BoM; check out above
the free-shipping threshold. DigiKey is also where symbols, footprints and 3D models come from.

## His notes

| Note | Quick answer |
|---|---|
| `references/how-to-altium-aerodesign.md` | What still applies from his AeroDesign guide (principles and decisions; manual procedures removed) |
| `references/notes/altium-outjob-setup.md` | Configure an Outjob once, regenerate everything with F9 |
| `references/notes/supplier-selection-jlcpcb-vs-digikey.md` | JLCPCB Basic first; DigiKey only for critical, bulk or urgent |

## The almanac (read first, update last)

`github.com/WeymenKoo/PCB_design_toolkit` is the user's PCB almanac. Before work: `CLAUDE.md`, then
`almanac/00`-`03` (profile, likes, **dislikes**) and the file for this stage. Never produce anything listed in
`almanac/03_dislikes.md` without asking. When the user states a preference, rejects an output or finishes a board,
record it in the almanac as `CLAUDE.md` describes and merge by pull request.
