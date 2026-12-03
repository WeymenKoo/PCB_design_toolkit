<!-- Distilled from Weymen's "How To Altium The AeroDesign Way" (UBC AeroDesign years). He said on 2026-12-03 that the
     guide is old and written before automation and AI: the principles and decisions are kept here, the manual
     click-by-click procedures are not. Where a newer statement in the almanac differs, the newer one wins. -->
# How To Altium (AeroDesign): what still applies

His own description of the guide: not a tutorial and not an industry standard, but points to consider so a board
reaches a certain quality. It assumes circuit design is already done.

## Component Selection

- Write down **requirements** (what the board must do: ratings, tolerances, thermal limits, active and in-stock
  parts), **constraints** (what cannot be changed: supplier, board size) and **goals** (nice to have: smaller, more
  precise) before choosing parts. Selection runs together with schematic capture.
- **Through-hole** when the part must be reworked, swapped, is likely to break, carries high power, or the design is
  experimental. **Surface mount** for everything else.
- Passive sizes: **0603 if undecided**; **0402** for compact boards and never smaller; **0805 and up** only for
  current, power or hand soldering. A 1206 part fits a 1210 footprint.
- **Avoid BGA and QFN** unless there is no choice: they need a hot plate or hot air to rework and cannot be inspected.
- Prefer op-amps in the industry-standard dual/quad pinouts so a better part can be dropped in later.
- **JLCPCB's parts library first**, because JLCPCB assembles the board. **Basic** parts whenever possible; each
  **Extended** part adds a feeder fee (about $3 in his guide).
- **DigiKey** only when the part is critical with no JLCPCB equivalent, when an order is already large enough to
  amortise shipping, or when it is urgent. DigiKey is also a source of symbols, footprints and 3D models.

## Schematic Capture

- The schematic is what people who want technical detail about the project read. Its goal is to communicate
  technical information as fast as possible.
- Work on a snap grid in mils (vendor symbols are drawn in mils).
- Split by **function** into blocks and sheets; too much on one sheet is a defect.
- Put on the sheet what the next person needs: maximum input/output voltage, maximum current or power, napkin
  calculations for critical parameters, critical device specs (ADC resolution, I2C address, resistor tolerance),
  thicker wires for high-current paths, special assembly notes (thermal isolation, connectors).
- Name every net. Napkin numbers behind critical component values.
- Symbols with many IOs: pins arranged logically, not in package order.
- Ground or negative potential faces down, positive faces up.
- Crossing wires must not be mistakable for connections.
- **Never more than three wires on a junction**: a fourth can look connected when it is not.
- Place components on the sheet as they will sit on the board.
- Colour-code similar nets (the colours carry into the PCB editor); wire thickness marks high current.

## PCB layout and routing

He had written headings only (design rules, stackups and planes, placement of analog/digital, decoupling, switching,
magnetic, RF and thermal parts, grounding, silkscreen, test points and mounting holes, copper pours, vias). The one
filled section: **trace width from IPC-2221** for current and temperature rise; controlled impedance is a separate
topic. His current layout rules are in `almanac/05_layout_and_routing.md`.

## Manufacturing and ordering: decisions and checks that still hold

- Outputs (Gerber X2, drill, pick-and-place, BoM, schematic PDF) are regenerated **together in one step** after any
  change, never exported one by one.
- **Consolidate the BoM**: parts with the same function become the same part number (not two different LDOs, not
  two 100 nF from different makers).
- **Do not trust automatic part matching** at the fab; it has given wrong parts. The part number is fixed at the
  source and verified.
- **Look at the Gerbers in a viewer before uploading**, every time.
- BoM designators must all exist in the pick-and-place file.
- **Check every ambiguous part's orientation** (ICs, diodes) in the fab's placement preview.
- Board **under 100 × 100 mm** when possible (price step). Prototype quantity 5 boards, **2 assembled** unless more
  are needed. **Lead-free HASL**. Other options left at default: changes add cost. Stencil only for self-assembly.
- **Single-sided assembly** unless space forces two sides (two sides needs JLCPCB's Standard PCBA).
- Parts with special assembly fees: compare against buying from DigiKey and hand soldering.
- Duties-paid shipping (less trouble than collecting from customs).
- DigiKey: check out above the free-shipping threshold ($100 in his guide); combine orders with others.

## Left out on purpose (manual or outdated)

Menu paths and keyboard shortcuts for placing labels, colouring nets and display settings; the step-by-step Gerber,
pick-and-place and BoM export dialogs; typing supplier part numbers into an exported BoM by hand; the screenshot
walkthrough of JLCPCB and DigiKey checkout pages; the KiCad import wizard and multi-board project steps; sheet
size, title block and margin advice (superseded by his later Altium standard, `almanac/04_schematic_style.md`);
the red/black net colours (superseded by the same standard). These are done by tools now, or by Claude from the
project files; see the skill's SKILL.md.
