<!-- Merged from the standalone skill "kicad-schematic-draft" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad schematic draft

Connectivity comes from a netlist. Drawing comes from the rules below. Never route wires pin-to-pin across a sheet: a human sheet has almost no long wires, so there is nothing to autoroute.

Scope: new sheets. To tidy an existing .kicad_sch use kicad-schematic-relayout. To check a design use schematic-review.

Goal: cognitive effectiveness (Moody, Physics of Notations): how fast, easily and accurately a reader gets the design intent. Experts recognise circuits by familiar shapes, so a textbook block drawn the textbook way is worth more than any tidy grid. Theory and sources: project note `Schematic communication theory`.

Evidence for this pipeline (AMSchem, arXiv 2611.12333): direct LLM geometry was 32.5 % valid. A coordinate-free plan, deterministic validators with connectivity-preserving repair, then cropped visual review reached 85 %. Few-shot examples did not help. Pure graph layout stayed correct but rated 1.2/5 for readability.

## Hard rules (zero tolerance, measured in step 5)
- 0 diagonal wires. 0 four-way junctions (offset one branch to make two T's).
- Every wire end, pin and label on the 1.27 mm (50 mil) grid.
- No wire through a symbol body or over text. No overlapping labels.
- One body font size (1.27 mm) for refs, values, labels, in the KiCad default font (no `face`). Ladder 1 : 2 : 4: body 1.27, block caption 2.5, sheet title 5-6 bold, centred at top, drawn by the worksheet from `${TITLE}`.
- Geometry is written by a script that reads pin positions from the symbol library. Never type coordinates by hand. Trap: .kicad_sym is Y-up, .kicad_sch is Y-down; rotate and mirror pins before placing wires.

## 1. Get the netlist
From SKiDL/atopile code, a KiCad netlist, or a PDF. Altium PDFs carry hidden pin tokens (PIU3017 = U3 pin 17, NLBUCK0BST = net BUCK_BST) in the text layer; `pdftotext -raw` lists each net as a run of pin tokens followed by its NL name. Use that, not the picture. Report any net you could not resolve; do not guess.

## 2. Classify every net (this decides what gets a wire)
| Class | Test | Drawn as |
|---|---|---|
| Ground | GND/PGND/AGND | A ground symbol at each pin, pointing down. Never a ground bus looping round the sheet |
| Rail | power net, >3 pins | One horizontal rail per block, thick, with a power symbol or port at its end |
| Local | 2-4 pins, all in one block | Short orthogonal wires |
| Power path | carries load current (Vin, SW, Vout, sense) | Wired explicitly, thick, left to right, drawn as the textbook topology |
| Everything else | leaves the block, or >4 pins | Stub of fixed length (5.08 mm) plus net label. No wire |

## 2b. Write the plan before any coordinate
Match the netlist against a block library first (subgraph match by part role: divider, decoupling bank, LDO, buck half bridge, compensation, diff pair, current mirror, RC filter, pull-up bank, ESD channel). Each block has one fixed drawing instruction (step 3).
Then write a coordinate-free plan and show it in a few lines:
- blocks and which sheet section they go in, in signal order left to right
- relative placement between blocks (left of / above), port sides
- per block: orientation, symmetry axis if any, which nets are wires vs labels
- separate paths: forward signal, bias, feedback; feedback drawn explicitly, returning left
Check the plan before geometry: every part belongs to exactly one block, no block has more than ~7 chunks, every off-block net has a label. Fix the plan, not the coordinates.

## 3. Place by template, not by search
Reference sheets: ThunderScope Rev5.3 (EEVengers, KiCad 9), pages ACQ/FE regulators, FPGA regulators, clock generator, FE channel. Copy its patterns below.

### Orientation rule
- **Series parts horizontal, shunt parts vertical.** A part in the signal or power path (series R, coupling C, inductor, shunt resistor, 0R / 49R9 termination) sits inline on the horizontal wire. A part to ground or to a rail (decoupler, bias R, pull-down, divider) hangs vertically.
- Signal enters from the left, output leaves to the right, all on one horizontal line through the IC's main in and out pins. Keep the main path straight: no jogs unless a part forces one.
- Feedback returns to the left. The divider sits right of the IC, at the output; the tap wire goes back left to FB. A long op-amp feedback path is a net label (e.g. DC_FB) at the inverting input on the left, not a wire looping over the amplifier.

### Regulator block (LDO, buck, any converter)
Left to right on one Y, at the IN pin height:
`power symbol (+VIN) -> [shunt 0R01 inline] -> test point -> input caps as rungs -> IN`, then `OUT/SW -> [inductor inline] -> output caps as rungs -> test point -> [shunt inline] -> PWR_FLAG -> power symbol (+VOUT)`.
- Every rung ends in its own GND symbol. No ground bus.
- EN: pull-up is a horizontal series R from the VIN rail into EN; pull-down is vertical from the EN line to GND. Control from elsewhere arrives as a label from the left on the EN line, with a test point.
- FB divider: vertical, top resistor's top on the output rail, bottom resistor to GND, tap wired left to FB. Feed-forward cap drawn vertical and left of the top resistor. Paralleled resistors for odd values drawn side by side.
- SS/NR, RT, ILIM caps and resistors: vertical below their pin, each with its own GND.
- Under the IC, write the design equation with the real values and the result: `Vout = 0.6 * (R1/R2 + 1) = 0.6 * (3.197/4.7 + 1) = 1.008 V`. Add soft-start, efficiency, measured current.
- Unused pins: no-connect X at the pin.

### Decoupling
- Tie all same-rail power pins of an IC with one short vertical bar at the pin ends, then one stub to the rail.
- Caps in a row of vertical rungs along a horizontal rail, one cap per power pin, on the side of the IC where those pins are (left pins -> caps left, right pins -> caps right), extending away from the IC. Same pitch, same orientation, values in a column.
- Bulk cap at the far end, smallest values nearest the pins.

### Pull-ups, pull-downs, series resistors on digital pins
- Series resistor (33R-1k on clock, reset, config straps): horizontal, inline on the pin stub, label beyond it.
- Pull-up: vertical above the line, power symbol on top. Pull-down: vertical below, GND symbol under.
- Banks of straps or pull-ups: same pitch, stacked, one power symbol each or one short shared rail.
- Strap or address settings: a small table beside the IC (pin, state, meaning), not prose.

### Op-amp / analog signal chain
- In from the left on the non-inverting input; inverting input and its feedback from the left too, via label if the loop is long.
- Supply pins vertical with the power symbol directly on the pin (+5V up, -5V down). No supply wires.
- Bias resistors to ground and AC-coupling caps follow the series/shunt rule.
- Set the impedance or bandwidth intent in a note beside the part ("max current for 35.7k R_Bias: 24 mA").

### Other
- Dividers (UVLO, sense): vertical, tap on the same Y as the pin it feeds.
- Test point on every regulator output, every enable and every PG line. PWR_FLAG on every regulator output so ERC is clean without hacks.
- Section boxes (dashed) with a caption top-left, several sections per sheet. A4 for small sheets is fine when the block is small.
- RC to ground on a config pin (RT, SS, ILIM, ITIMER): parts in a row to the side, each with its own ground symbol.
- Compensation network: beside the FB/COMP pins, drawn in its textbook shape.
- Half bridge: high FET above low FET, SW node between, inductor to the right, output caps as rungs.
- Repeated channels (connectors, ESD, sensors): draw one, copy it on a fixed pitch.
- Multi-unit ICs: power unit separate from the IO unit, with all its decouplers.
- Unused pins: no-connect flag, never a dangling stub.

## 4. Labels and sheet furniture
- All stubs on one side of a block are the same length, so labels form a column (target: >=90 % of labels share an X with two others).
- **Labels sit on their wire, justified away from the part** (same rule as the Altium skill):
  - Signal enters from the left (stub runs left from the pin): anchor at the stub's outer (left) end, `(at x y 0)` with `(justify left)`. The text runs right along the top of the wire towards the pin.
  - Signal leaves to the right: anchor at the stub's outer (right) end, `(at x y 180)` with `(justify right)`. The text runs left along the wire towards the pin.
  - Vertical stubs work the same way: angle 90 or 270, anchored at the outer end.
  - Never right-justify a left-side label so it ends at the wire end and hangs off it, and never leave a label floating beyond the stub.
  - Make the stub on each side at least as long as that side's longest label plus 1.27 mm, so every label sits fully over its wire and clear of the pin number. All stubs on that side then use this length.
- Hierarchical labels / ports at the sheet's left and right edges only, same size.
- Caption each block; no bounding boxes or rectangles around blocks. A3. Aim for 20-40 parts a sheet; merge sheets that hold fewer than about 10. Centre the whole drawing on the page, clear of the heading and title block.
- Wire colours only from net-class colours in `.kicad_pro`, same family same colour on every sheet and across isolation barriers.
- Notes sit beside the thing they explain, as DESIGN / LAYOUT / MISC text boxes in minimal fragments, with a red dotted box and leader for a single-component note. Follow the Design notes section of kicad-schematic-relayout exactly.
- Values carry ratings where it matters (`4u7 50V X7R`).

## 5. Verify before showing anything
1. `kicad-cli sch export netlist`, then compare to the source netlist pin by pin. Any difference is a failure, not a warning. A repair is accepted only if parity still holds afterwards.
2. `kicad-cli sch erc` (JSON where the installed version supports it). Fix by script, rerun, max 5 loops.
3. Score from the file: diagonals, 4-way junctions, off-grid points, label column share, labels not sitting on their own wire (justification wrong for the side, or text box past the wire end; must be 0), wire count per part (a human sheet is usually under ~2), longest wire, wire bends, wires crossing other wires, wires through any symbol body (must be 0).
4. Visual review by risk region, not the whole sheet at once: `kicad-cli sch export svg` -> PNG, then crop and inspect (a) each matched block, (b) every area a repair touched, (c) the neighbourhood of every net with >5 pins. Each crop: does it look like the textbook block? Overlaps, crowding? Fix by bounded edits and rerun steps 1-3. Visual review costs about half the tokens of the whole job: do it fully for power stages, analog front ends and dense MCU pins; one whole-sheet look is enough for boilerplate (connectors, ESD banks).
5. Communication checklist (0/1 each, rework below 8/10):
   1. Input findable in 2 s (left edge, labelled)
   2. Every standard block in textbook shape; symmetric blocks mirror-symmetric
   3. Series horizontal, shunt vertical, feedback separate and returning left
   4. Power vs signal tell-apart without reading text (colour + width)
   5. Ground types differ by symbol, not only text
   6. <= ~7 chunks per sheet, one function per block
   7. Every value that sets behaviour has its equation or reason beside it
   8. <= 6 colours, <= 3 wire widths, legend present
   9. Cross-sheet nets traceable (ports with references, same names everywhere)
   10. Audience notes present (layout notes, test points, strap tables)
6. Rate the sheet on the MOS scale (judging visual quality only): 1 severe crowding/overlap, 2 obvious clutter, 3 readable but improvable, 4 clear and orderly, 5 balanced, clean, easy. Show nothing below 4 without saying why.
7. Report the score table, checklist score, MOS, and what was not checked.

## Known habits to avoid (seen in the user's own sheets)
- Thick rail and ground buses that run round the perimeter of a block to reach every part.
- Many parallel pins fanned to one bus with individual thick wires (efuse IN/OUT pins): join them with one short vertical bar at the pin ends.
- One small IC alone in the middle of an A3 sheet.
- Net names floating on wires at random X positions.
- Shunt parts drawn horizontally or series parts drawn vertically, which hides the signal path.
- Feedback wires looping over the IC body to reach the FB pin.
