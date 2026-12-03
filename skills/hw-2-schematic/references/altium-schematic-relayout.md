<!-- Merged from the standalone skill "altium-schematic-relayout" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Altium schematic re-layout (positions only, connectivity proven unchanged)

Re-lays-out an Altium `.SchDoc` by rewriting the file offline in Python, then proving that every component pin and harness entry keeps exactly the same net, port, harness, power and No-ERC attachments. The user's check afterwards is: Design > Update PCB Document lists nothing.

Never rename a net, never change a part, never touch the PcbDoc. A layout change that alters any net is a failed run: do not write it.

## Tooling

The engine lives in the user's library folder (first built for the UBC AeroDesign FC SoM):
`...\Flight Controller SoM Lib\Tools\Schematic Style\generator\relayout\`

| File | Role |
|---|---|
| `schio.py` | Order- and case-preserving record codec, plus a minimal CFB (OLE) writer. `SchFile(path)`, `.save(path)`. |
| `extract.py` | `Sheet`: top-level objects, children, pins, harness connectors, signal harnesses. |
| `model.py`, `nets.py` | Geometric connectivity: wires joined where a vertex touches, then merged by equal net label, power and port names. |
| `engine.py` | Layout rules (constants at the top), `Prim` primitives, `bbox`, block builders, `apply()` which rewrites the records. |
| `sheets.py`, `run.py` | Block specs and runner for a single-connector sheet (J4, J5). |
| `mcu.py` | Runner for a multi-part IC sheet (three U1 parts, 24 harness connectors, RC filters, test points, notes). |
| `render2.py` | Approximate PNG render of a SchDoc for previews. |
| `..\pcbnets.py` | Reads the PcbDoc and writes `pads.json`: (designator, pad, net) for every pad. |

If that folder is not connected, ask for it. If it is gone, rebuild from the format notes below. Needs `olefile` and Pillow (`pip install --break-system-packages olefile pillow`). Stage files into the workspace and run there; do not run the engine on the user's machine.

## Procedure

1. **Stage** the target SchDoc(s), the PcbDoc, and the `.PrjPcb`. Note each file's `mtimeMs`.
2. **Baseline, all three must pass before any planning:**
   - Codec round trip: `write_stream(sf.fh) == sf.raw['FileHeader']` and the same for `Additional`. Byte-identical or stop.
   - Run `pcbnets.py` on the PcbDoc. The sheet's netlist must reproduce the PCB net of every component pin on the sheet (unconnected in both counts as a match). If not, the connectivity model is wrong for this sheet: fix the model first.
   - Inventory top-level record types. Every object must be either moved, regenerated or deliberately kept. Any unexpected type: stop and look.
3. **Describe the sheet as blocks** (see `sheets.py`, `mcu.py` GROUPS): the connector or IC, then single ports, buses, harnesses, RC units, test points, notes. Derive members from the netlist, not by hand: bus members from bus entries, harness entry nets from the entry's wire, port nets from the port's wire.
4. **Build, apply, save to a temp file.** `apply()` deletes old wires, net labels, junctions, buses, bus entries, No-ERC markers and power ports, moves parts, ports, harness connectors, directives and notes, and appends regenerated objects, frames and headings.
5. **Verify the temp file:**
   - Re-extract the netlist and compare with the baseline per pin and per harness entry: same set of pins in the net, same ports, harness entries, power names, label names, No-ERC flag. Required result: 0 differences.
   - Every net label on a component-pin net equals the PCB net name.
   - Structure: header `Weight` equals record count, every `OwnerIndex` points to an earlier record that still exists, no duplicate `UniqueID`, file opens with `olefile`.
   - Arrangement fits the usable area (assert in the runner).
   - Style gate, measured on the output: 0 diagonal wire segments, 0 junctions with 4 or more wire ends (both reference designs score 0 of ~1 000), ≥ 90 % of net labels share an X with at least two others, ≥ 99 % of vertices on the 100 mil grid. Report the four numbers in the hand-back.
6. **Render a preview** with `render2.py`, look at it, fix overlaps, and send it to the user before writing unless they already said to go ahead.
7. **Write:**
   - Confirm Altium (or at least the project) is closed. Altium saves on close and overwrites silently if open.
   - Copy the original to a dated backup folder in the library first.
   - Commit with `expectedMtimeMs` from the stage. If rejected, the user changed the file: re-stage, rebuild, re-verify. Never force.
   - Re-stage the written file, `cmp` it against the verified temp file, and run the netlist comparison once more against the backup.
8. **Hand back** with the checks the user must do in Altium: Validate PCB Project, Design > Update PCB Document must list nothing (if anything is listed, do not execute, restore the backup), then run the style script on the sheet, save, commit.

## Layout rules (constants in `engine.py`, all in mil)

- Grid: every coordinate a multiple of 100 (50 at most). Row pitch 100.
- **Ports:** all the same width (1400), height 100, centred text. Remove `AutoSize` and `Alignment` from the record; auto-size is why port lengths differ.
- **Harness connectors:** all 600 wide, height = (entries + 1) x 100, entries on a 100 pitch with equal top and bottom margin, primary connection at the exact centre, signal harness 400 long to the port. Normalise left-facing connectors to right-facing.
- **Net labels:** labels to the left of something are left-justified in one column at the stub's outer end. Labels on the right of a connector or IC are right-justified (`Justification=2`) in one column. Label columns are shared across all parts of a multi-part IC.
- **Connector or IC pins:** every signal pin gets a stub of one common length per side with its label. GND pins run to one rail per side placed outside the label column, so no signal stub crosses GND. Adjacent pins on the same supply share one power port.
- **Single ports** connect by net label in their own block, 200 pitch so ports do not touch. Do not hang ports directly on connector pins.
- **Buses:** member labels in one column, bus entries, vertical bus, bus label, port at the common port column.
- **Pull-ups** sit left of the label column, staggered (600 pitch) so their lines do not cross. RC units move as a rigid part group with regenerated wires.
- **No-ERC** markers are kept exactly where they were logically: on the same pin or harness entry. Never add or drop one.
- **Typography:** one body font and size for net labels, designators, values and ports. Headings follow a 1 : 2 : 4 ladder: block heading 18 pt bold, sheet title 36 pt bold centred at the top of the usable area. Add font-table entries rather than reusing whatever FontID happens to match.
- **Power rails:** draw horizontally with decoupling caps as vertical rungs between the rail and a GND rail. Power-rail wires get `LineWidth=2`; signal wires stay 1.
- **Blocks:** each in a frame (padding 120, 350 heading band, Arial 18 bold navy heading; was 12, measured references use 14–18). Columns read top to bottom then left to right. Blocks in a column share one label column and one port column. Frames are stretched so every column has the same height, and the whole arrangement is centred in the usable area (inside the border, above the title block and key, below the banner). Result: one clean rectangle.
- Column assignment: exhaustive search for small sheets, balanced partition by block height for large ones. Check heading text fits its frame.
- When it does not fit: narrow column gaps first, then use per-side label widths, then a bigger sheet. Do not shrink port or connector sizes on one sheet only.

## Reference designs (style benchmark)

Measured from source, details in the project note "Schematic style benchmark (Henkel, Nguyen)":
- Lukas Henkel, Pi.MX8 Module r0.3 (Altium SoM, github.com/OV-Tech-GmbH/Pi.MX8). This is the primary reference for SoM-class sheets: A3, 100 mil grid, TNR 8 body, Trebuchet 36/18 headings, ports 100 tall with voltage-domain border colours and a legend on every sheet, pin-mux function text beside MCU net labels.
- Vincent Nguyen, Amulet controller (KiCad). Reference for block framing, note-type colours and power-ladder drawing.
When in doubt about a layout choice, match Henkel. Density is not a rule: about 37 parts per A3 sheet is fine if alignment holds.

## SchDoc format notes (what the codec relies on)

- OLE compound file with streams `FileHeader`, `Additional`, `Storage`. Keep the root CLSID. The writer has no mini-stream, so every stream must be at least 4096 bytes.
- Record framing: 2-byte little-endian length, one zero byte, one type byte (0 = text), then `|KEY=value|...` in Latin-1 with a trailing NUL. Preserve key order, key case and empty fields (`||` occurs in pin records).
- Record 0 of each stream is a header whose `Weight` is the number of records after it. Record 1 of `FileHeader` is the sheet.
- `OwnerIndex` is the owner's index counting the sheet record as 0. Deleting records means remapping every `OwnerIndex`.
- Coordinates are in units of 10 mil, with an optional `_Frac` key in 1/100000 unit. Y is up, origin bottom-left.
- Record types: 1 component, 2 pin, 4 text label, 14 rectangle, 17 power port, 18 port, 22 No ERC, 25 net label, 26 bus, 27 wire, 29 junction, 34 designator, 37 bus entry, 39 template, 41 parameter, 43 directive, 209 note. In `Additional`: 215 harness connector, 216 harness entry, 217 harness type, 218 signal harness. Entries and type follow their connector.
- Wires and buses: `LocationCount` then `X1,Y1,X2,Y2...`. Write new wires as two-point segments.
- A port connects at both ends: `Location` and `Location + Width`.
- Harness connector: `Location` is top-left, `XSize`, `YSize`, `PrimaryConnectionPosition` (distance from top), entries at `DistanceFromTop` (units of 100 mil). `HarnessConnectorSide=1` means entries on the left and harness leaving on the right. Without it the connector is mirrored: entries on the right carry `Side=1` and the type record has `IsMirrored=T` and `Justification=2`. To normalise, set `HarnessConnectorSide=1` and delete those three keys.
- Net label `Justification`: absent = left, 2 = right. Power port `Orientation`: 0 right, 1 up, 2 left, 3 down.
- `SheetStyle`: 1 = A3 (15500 x 11100), 2 = A2 (22300 x 15700). The template graphics are embedded under record 39. Changing size does not move them: let the user apply the right `.SchDot` in Altium.
- Fonts are a table on the sheet record (`FontIdCount`, `SizeN`, `BoldN`, `FontNameN`). Add an entry to use a new font.
- New records: clone an existing record of the same type, drop `IndexInSheet`, give a fresh 8-letter `UniqueID`.

## Pitfalls already hit

- Multi-part components share a designator: key instances by designator and part, or two parts collapse into one and most pins go unchecked.
- A preview tool that ignores the `Additional` stream makes harness ports look unconnected. They are not.
- Net names differ from port names in case (`nRST` vs `NRST`). Labels always take the PCB net name.
- Altium rewrites the `.PrjPcb` and sheets on close. Always re-stage right before writing and use the mtime guard.
- The pre-edit file may hold the user's only copy of recent hand edits. Back it up and say so.
- A DelphiScript that moves objects inside Altium was tried first and dropped: fragile across Altium builds and cannot be verified before it runs. Prefer the offline rewrite.
- Rigidly moved parts keep their designator and value text offsets, which can then overlap neighbours. Adjust the child text records before building.
- Report honestly: the offline check proves connectivity in the model, the Update PCB check in Altium is still the user's to run, and fonts in renders are approximate.
