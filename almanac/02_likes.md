# Likes: what he asks for

## Process
- `[stated]` Stages in order, each with a checkpoint: requirements → napkin calcs → SPICE where useful → parts →
  power/thermal → BoM consolidation → schematic review → layout.
- `[stated]` Ask for requirements; do not invent them. If told to proceed, list assumptions in one block.
- `[stated]` Every number has a source: datasheet section, app note, standard.
- `[stated 2026-11-27]` Short multiple-choice questions on intent work well (target families, connectors, voltage).
- `[stated 2026-12-03]` One unified way of working across KiCad and Altium; the method is the same, the tool differs.
- `[stated 2026-12-03]` "See if there are open source projects like this online": look for open designs to compose
  from before drawing a board from scratch (MPD rev B: steppenprobe + candleLight FD, chosen over rev A's RP2040).

- `[stated 2026-12-12]` STIM Rev1 JLC order: "depop all connectors, they will be a digikey order, and the isolators
  too. No BoM the testpoints in the schematic." Fix at the source (schematic), not in the exported BoM. Test points stay
  out of the BoM and the CPL (KiCad 10: `in_pos_files no`), not DNP. Isolators part superseded by the next line.
- `[stated 2026-12-12]` Corrected the same day: fit at JLC every part JLC has in stock; DNP (DigiKey, hand-solder) only
  connectors and parts JLC can't supply (STIM: U19 ISO7740F at 0 stock, U1 RS3 DC-DC). Mark each DigiKey part in the
  schematic with a `Supplier` = DigiKey field, and record what was fitted vs. bought in the project README.
- `[stated 2026-12-12]` Before export: board centred in the drawing frame, drill/place and grid origin at the board's
  bottom-left corner (CPL coordinates all positive).
- `[stated 2026-12-12]` Keeps functional designator prefixes (RF, RSN/RSP, R20A/B) and accepts JLC's advisory "multiple
  types of parts" warning rather than renaming to plain R numbers.
## Schematic
- `[stated 2026-12-03]` Schematics drawn the way a professional engineer draws them, readable by the next engineer.
  "The schematic is drawn not exactly the way I did before" was the reason to restart the tooling.
- `[stated]` His Altium standard (REQ/REC/OPT, full table in `04_schematic_style.md`): 100 mil grid, three-way
  junctions only, left-to-right flow, VDD top and GND bottom, decoupling next to its pin, engineering notation,
  uppercase nets, `_P/_N` or `_H/_L` pairs, `CLK_<f>M`, `POK_<rail>`, rails as power ports, hierarchical sheets with
  local labels, numbered sheet names, annotation by sheet, net colours by function.
- `[stated 2026-12-04]` "No overlapping elements on the schematic page, everything straightened, center the design in
  the page. Titles and everything." Reference the Henkel Pi.MX8 and Nguyen Amulet schematics (04, Presentation).
- `[stated 2026-12-03]` Test-point side and labels, assembly sides and notation (units, active-low style, sheet
  numbering) are **per-project choices**, declared per project, not house rules.

## Layout and routing
- `[stated]` Routing must look **deliberate**: aligned parts, parallel traces at one common pitch (except
  differential pairs), vias evenly spaced from neighbouring nets, no needless loops.
- `[stated]` Smallest R/C 0402. Rework-friendly spacing. Single-sided assembly where possible.
- `[stated]` Test points (house default) on the bottom, labelled on bottom silkscreen with the net name.
- `[stated]` Debug, status and power LEDs on every board. Design with an enclosure in mind.
- `[stated 2026-11-27]` Parts of the same kind on shared columns (he marked up misaligned isolators on a preview).
- `[stated 2026-12-02]` Board size can be free when he says so; "around that big", and think of the end user.
- `[stated]` Mixed-signal practice he collected: one GND net, solid ground next to every signal layer, power
  islands, stitching vias, net classes by name pattern (see `05_layout_and_routing.md`).

## Documentation
- `[stated]` Markdown by default; PDF only when asked. Reference decks for design records he will reread.
- `[stated 2026-12-02]` A public repository must say clearly when work is AI-generated.
- `[stated 2026-12-11]` Project folder structure "should really follow" EPFL Xplore's amulet_controller
  (github.com/EPFLXplore/XRE_LeggedRobot_HW, `amulet_controller/`). Not every folder or that depth of documentation,
  but what exists must be organised that way. Applied to SoloMob (Glow_Stick PR 29):
  ```
  <project>/
  ├── <name>.kicad_pro/.kicad_sch/.kicad_pcb/.kicad_dru, sym-lib-table, fp-lib-table   # ${KIPRJMOD} paths only
  ├── README.md (specs table, status, how to open, directory tree, outputs, firmware link, licence) + LICENSE
  ├── Computations   # calcs, SPICE, studies
  ├── Docs           # pin map, tables for firmware
  ├── Images         # renders, placement pictures
  ├── Logos          # silkscreen artwork (when there is any)
  ├── Manufacturing/{Assembly,Fabrication}   # BOM, CPL, Gerbers zip: generated, committed for an ordered board
  ├── STEP           # assembled-board STEP (generated)
  ├── Schematic      # schematic PDF
  ├── Scripts        # export script and project tools
  └── lib/{lib_sym,lib_fp,3d_models}   # every symbol, footprint and model the board uses
  ```
- `[stated 2026-12-11]` Open-source projects must be self-contained: everything a person needs to open, maintain and
  manufacture the board is in the project folder. Hardware licence chosen for SoloMob: CERN-OHL-S-2.0.
- `[stated 2026-12-11]` This almanac is his private learn-along reference; the public project repo must not link to
  it or depend on it.

## From his own guide and logbook `[stated, How To Altium (AeroDesign) and EE logbook, read 2026-12-03]`

`[stated 2026-12-03]` "How To Altium is old. A lot of what was said there was done before automation and AI."
Only its principles and decisions are kept below; its manual procedures are not. A newer statement elsewhere in the
almanac wins over anything here.

Parts
- Requirements, constraints and goals are written down before parts are chosen; selection runs with schematic capture.
- Passive sizes: **0603 by default**, 0402 for compact boards and never smaller, 0805+ only for current, power or hand
  soldering. (A 1206 part fits a 1210 footprint.)
- **Avoid BGA and QFN** unless there is no alternative: they need a hot plate to rework and cannot be inspected.
- Op-amps with an industry-standard pinout, so a better part can be swapped in later.
- JLCPCB library first, **Basic parts** wherever possible; DigiKey only for critical, bulk or urgent parts.
- One part per value and function across the board (BoM consolidation); voltage-rating consolidation is fine
  (100 V everywhere if most caps are already 100 V).
- Specialty parts (pulse-withstanding, low TCR) are marked on the schematic, not only in the BoM. Decide per part
  whether to fix the MPN (exact behaviour) or specify the feature (second sources).
- Standard E-series values; every part exists and is purchasable.

Schematic
- Every net **named** with a net label (on its wire); napkin calculation behind every non-arbitrary value.
- Large-IO symbols arranged logically (inputs left, outputs right), not in datasheet pin order.
- Ground down, positive up; a crossing never mistakable for a connection; never four wires on one junction.
- Components placed on the sheet as they will sit on the board.
- Net colours by group (scheme in `04_schematic_style.md`); thicker wires for high current.
- Test points are symbols on the schematic. Signal ground used deliberately, distinct from power and chassis ground.
- Notes on the sheet: max voltage/current, napkin numbers, critical specs (ADC resolution, I2C address, tolerance),
  assembly notes. Split dense sheets by function. MCU top sheet: port on top of the net label for cross-sheet pins;
  power: rail to port, port to the top-sheet terminal.

Layout and outputs
- Trace width from IPC-2221 (10 °C rise default); check voltage drop and via current too.
- Fab outputs regenerated together in one automated run; Gerbers looked at before every upload.
- JLCPCB defaults: under 100 × 100 mm when possible, lead-free HASL, 2 assembled, single-sided preferred,
  duties-paid shipping. Orientation of every IC and diode confirmed in the fab's preview (the one manual check left).

Process
- Change log: one row per change, Open until implemented **and tested**, never deleted; reviewed against the schematic
  by two reviewers, signed and dated.
- Write the test plan before the board. Do an FMEA and a system test plan for anything flight- or safety-critical.
- Bring the people who will live with the hardware (other subteams) in early.
- `[stated 2026-12-09]` Test points are for development only: "tp is only for dev". They may end up under a battery or
  another part that is fitted later; do not spend board area keeping them reachable in the finished product.
- `[stated 2026-12-09]` No right-angle track bends: "make sure there is no 90 degree traces". Corners are 45 degree
  chamfers. A tee (a stub meeting the middle of a bus) and a track leaving a pad or via are junctions, not bends.
- `[stated 2026-12-09]` A six-pin USB protection part stands with its pin rows facing the connector and the module, so
  the data lines pass straight through it: "you can rotate it 90 degree CCW to have a more streamlined routing no?"
- `[stated 2026-12-09]` Fewer fasteners: "do we really need screw, the less screw the less cost. What if we make a
  snapfit enclosure that holds the pcb in place also?" Default to a snap-fit enclosure and no mounting holes on small
  consumer boards; keep the corners free for the clips and write down what the enclosure must react (plug, buttons).
- `[stated 2026-12-09]` Buttons "along same edge, centered, but far enough apart for a compliant enclosure to be
  designed to press them" (16 mm apart was used on the Glowstick).
- `[stated 2026-12-09]` The board edge is designed with the enclosure, not after it: "I dont think the board edge is
  thought through, think about the enclosure too ... maybe we can have notches". For a snap-fit product give the edge
  locating notches, recessed buttons and hook lands, and say what each is for.
- `[stated 2026-12-09]` A USB connector overhangs the board edge so the enclosure wall can hug its shell ("wouldnt it be
  better if we have the USB have over hang"), not a board tongue into the wall.
- `[stated 2026-12-09]` Look for his wearables: uniform white diffusing body, "friendly rounded look, like the pixmob,
  or baymax", curved top, ribbon straps that never cover a port. FDM PLA for prototypes, resin for production.
- `[stated 2026-12-11]` Wearable enclosure (SoloPix): two-part top/bottom sandwich around the board; buttons as compliant
  flexures in the wall, not separate parts; a rounded pebble with a domed top and an underside that follows the arm ("like
  the bean"); the strap passes under the body (PixMob-style tab and ribbon), no lugs sticking out; the board's sharp corners
  must stay clear of the shell (stress, cracking); a mic hole is a dimple that eases into the hole, not a plain punch.
- `[stated 2026-12-09]` Question the part count before placing it: "do we need that many LEDs ... find the optimal LED
  spacing and minimum LEDs". Answer with a model and stated assumptions, then a way to measure it.
- `[stated 2026-12-09]` "minimum size should be 0402": no 0201 parts on his boards.
- `[stated 2026-12-09]` A visible board face is kept clean: "I want the PCB to be as white as possible", "remove the
  fiducials" (put them on the panel rails), nothing printed on the face, support parts moved to the other side.
- `[stated 2026-12-09]` Challenge inherited part counts against a reference: "do we need that many decoupling caps?"
  (he pointed at the Adafruit 5x5 NeoPixel BFF). Read the part's datasheet for what it actually requires.
- `[stated 2026-12-09]` Prototype runs are for handing out: "6 units so i can hand it to at least 4 other people for
  feedback", inside a stated budget ("a strict $250 CAD"). Cost the order before the design is frozen.
- `[stated 2026-12-09]` One KiCad project per board: "remove duplicate files, whys there two kicad pro". Do not leave
  numbered board copies each with its own `.kicad_pro` / `.kicad_dru` in the project folder; with the project in git,
  work on the project's own board and let git hold the history. Scratch folders are removed, not left for him.

