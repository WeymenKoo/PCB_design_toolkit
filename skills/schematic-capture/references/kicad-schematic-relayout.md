<!-- Merged from the standalone skill "kicad-schematic-relayout" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad schematic re-layout (positions only, netlist proven unchanged)

Re-lays-out KiCad 8/9 `.kicad_sch` files with a Python script, then proves that every net has exactly the same members (ref:pin) as before. The user's final check is: Tools > Update PCB from Schematic lists no changes.

Never rename a net, never add, remove or re-value a part, never touch the `.kicad_pcb`. A layout that changes any net is a failed run: do not write it.

KiCad sibling of `altium-schematic-relayout`. Same philosophy, different file format. Do not use the Altium codec on KiCad files.

## Before starting
- `git status` must be clean, or back up originals to `_backup_<date>/`. Say which.
- KiCad must be closed while writing: it overwrites on save. Ask.
- If the `kicad` skill (kicad-happy) is installed, use its schematic analyzer for the audit and its netlist parsing for the diff. Say in one line whether it ran.
- Tools: `kicad-cli` (netlist, ERC, PDF/SVG export), Python 3, `sexpdata` or a round-trip-tested S-expression tokenizer, Pillow for previews.

## Procedure

1. **Baseline, all must pass before planning:**
   - `kicad-cli sch export netlist --format kicadsexpr -o baseline.net <root>.kicad_sch`
   - `kicad-cli sch erc --format json -o baseline_erc.json <root>.kicad_sch`
   - `kicad-cli sch export pdf -o before.pdf <root>.kicad_sch`; render to PNG and look at every page.
   - Codec round trip: parse and re-serialise each sheet unchanged, re-export the netlist, and it must equal the baseline by membership. If the tokenizer alters semantics, stop.
2. **Audit (report it):** sheets, paper size, parts per sheet, diagonal wire segments, junctions with 4+ wire ends, off-grid points, label kinds and counts, fonts and sizes in use, overlapping text.
3. **Multichannel check:** are channels copy-pasted, or one hierarchical sheet instantiated N times? Converting copy-paste to a repeated sheet is the biggest readability win, but it changes references and the PCB link. Propose it, never do it without an explicit yes.
4. **Plan:** describe each sheet as blocks (connector/input, per-channel chain, power, MCU/control, protection, test points) with a text sketch of placement. Show it and wait for approval unless the user already said to go ahead.
5. **Build** to a temp copy: move symbols (with their property text), regenerate wires and labels, keep every `no_connect` on the same pin.
6. **Verify the temp copy** (see Verification).
7. **Preview:** export PDF, render, look, fix overlaps and crowding, re-verify. Send the preview before writing unless told to go ahead.
8. **Write**, re-run the netlist diff on the written files, commit with a clear message.
9. **Hand back:** before/after style numbers; the user runs ERC and Update PCB from Schematic (must list nothing; if anything appears, don't apply, restore from git); anything that couldn't be made clean and why.

## Layout rules (benchmark: Nguyen's Amulet controller and KiCad template, Henkel's Pi.MX8)

- **Grid:** 50 mil (1.27 mm). Every wire vertex, pin end, label and junction on grid.
- **Hard zeros:** 0 diagonal wire segments, 0 junctions with 4 or more wire ends (both references: 0 of several hundred).
- **Flow:** signals left to right, power top to bottom. Block inputs left, outputs right.
- **Blocks:** each functional block in a rectangle frame (1 mm line, no fill) with a caption about 2.5 mm. Blocks on a sheet share column edges. Sheet title about 6 mm, centred at the top.
- **Channels:** every channel instance uses identical internal geometry: same relative part positions, same label columns, same stub lengths. They must read as copies.
- **Labels:** in columns, so that at least 90 % share an X with two or more others. One common stub length per side. Prefer local labels inside a sheet, and hierarchical labels only at sheet boundaries.
- **Labels sit on the wire, justified away from the part** (same rule as the Altium skill):
  - Signal from the left: anchor at the stub's outer (left) end, angle 0, `justify left`. The text sits on the wire and reads towards the pin.
  - Signal to the right: anchor at the stub's outer (right) end, angle 180, `justify right`.
  - Vertical stubs: angle 90 or 270, anchored at the outer end.
  - A left-side label that is right-justified and ends at the wire end, hanging off the wire, is wrong. Fix it even when nothing else on the sheet moves.
  - Stub length per side = longest label on that side + 1.27 mm, rounded up to grid, so no label runs past its wire or into the pin number.
- **Power:** horizontal rails with decoupling caps as vertical rungs to a GND rail, next to the pin they serve. Power symbols point up, GND points down. Adjacent pins on the same supply share one symbol.
- **Typography:** one font (Arial) at 1.27 mm for labels, references and values. Only headings change size, in a ladder of about 1 : 2 : 5.
- **Text:** references and values never overlap wires, pins or other text. Hide the value only where it duplicates the symbol name.
- **Paper:** A4 for sparse sheets, A3 for dense. Density is not a goal; consistency is.
- **Annotations:** design and layout notes as text boxes with a border colour per note type, with a legend on the cover sheet (see the colour-coding conventions in the project notes).

## Verification (all required)

- **Netlist diff by membership:** export the temp copy's netlist and compare `{net: set(ref:pin)}` with the baseline. Ignore net order and auto-generated names that differ only because of path, but report any auto-named net whose members changed. Required: 0 differences.
- **ERC:** no new errors or warnings compared with `baseline_erc.json` (compare by rule and location-independent description).
- **Style gate** (by script on the output): diagonal segments = 0, 4-way junctions = 0, off-grid points = 0, label column alignment ≥ 90 %, text bounding-box overlaps = 0, labels off their wire or justified towards the wrong side = 0. Report the numbers before and after.
- **Structure:** every `uuid` still unique, every symbol keeps its `uuid` and its `instances` reference, file opens with `kicad-cli` without warnings.

## .kicad_sch format notes

- S-expression text. Units are mm, origin top-left, **Y increases downwards**.
- `(symbol (lib_id ..) (at x y angle) (mirror x|y) (uuid ..) (property "Reference" .. (at x y angle)) .. (pin "1" (uuid ..)) (instances (project .. (path "/<sheet uuids>" (reference "R12") (unit 1)))))`. Property `at` positions are **absolute**, not relative: moving a symbol means moving its properties by the same offset.
- Pin end positions come from `lib_symbols`: the library pin `at` is in symbol space with **Y up**, so negate Y, then apply the instance rotation and mirror, then add the symbol `at`. Get this transform wrong and nothing will connect.
- `(wire (pts (xy x1 y1) (xy x2 y2)))`. Write new wires as two-point segments.
- **Connection semantics:** a wire end, pin end or label anchor landing anywhere on another wire segment connects to it, junction dot or not. Moving geometry can create connections by accident. That is why the netlist diff is mandatory.
- Labels: `(label "NAME" (at x y angle) (effects (font (size 1.27 1.27)) (justify left|right)))`. `global_label` and `hierarchical_label` have a `shape`. The anchor is the connection point. Angle 0 with justify left puts the text to the right of the anchor, and angle 180 with justify right puts it to the left; the text is drawn just above the wire. To check that a label sits on its wire, its text box (about 0.75 x size per character) must lie within the wire segment that passes through its anchor. Hierarchical sheets: `(sheet (at ..) (size ..) (pin "NAME" input (at ..)))`.
- Multi-instance sheets: one file, several `sheet` entries pointing to it, with per-instance references under `instances`. Editing the file moves every instance at once, which is what makes channels identical.
- `(junction (at x y))`, `(no_connect (at x y))`, `(text_box ..)`, `(rectangle (start ..) (end ..) (stroke ..) (fill ..))`.
- Keep unknown nodes and their order. Give every new object a fresh `uuid`.

## Pitfalls

- Moving a symbol without its properties leaves references and values floating where the part used to be.
- Mirrored or rotated symbols: test the pin transform on one part against the netlist before running it over the sheet.
- Wires that pass over a pin end connect to it. Route new wires so they never cross pin ends they should not touch.
- Power symbols are symbols with `#PWR` references: they move like parts and also define nets by name. Never delete one without regenerating an equivalent.
- Auto-generated net names (`Net-(R5-Pad1)`) can change when references move between sheets. Compare by membership, not by name.
- KiCad reformats the file on its next save. A noisy git diff afterwards is not a change.
- Report honestly: the offline diff proves connectivity in the exported netlist. Update PCB in KiCad is still the user's to run.
