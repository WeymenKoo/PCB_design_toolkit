<!-- From Weymen's EE logbook (Obsidian), `02 Procedures/Schematic Capture Checklist.md`. His own notes. Altium menu paths removed 2026-12-03 (he: the manual steps are outdated). -->
> [!tip] Quick answer
> Run this before you call a schematic done. Net-label everything, sanity-check critical values, arrange for readability, and never leave 4 junctions on a node.

## Before layout, check every item

- [ ] **Net label on every net.** Makes routing and layout dramatically easier.
- [ ] **Napkin calculations done for critical components.** Every value that isn't arbitrary should have a number behind it somewhere.
- [ ] **Pins on high-IO symbols arranged logically.** Inputs left, outputs right. Not in datasheet pin order.
- [ ] **Ground faces down, positive potential faces up.**
- [ ] **Crossovers cannot be mistaken for connections** (hops in Altium; no dot and no four-way junction in KiCad).
- [ ] **No more than 3 junctions on any node.** With 4, Altium shows a connected junction dot even if one connection isn't actually made. This is a silent error and it will cost you a board spin.
- [ ] **Components placed to mirror intended PCB layout.** Parts that belong close together physically should be close together on the sheet.
- [ ] **Similar nets colour-coded.** Colours carry into the PCB editor; scheme in `almanac/04_schematic_style.md`.
- [ ] **Wire thickness indicates high current.**
- [ ] **Ports used correctly.** MCU sheet: port on top of net label for cross-sheet pins. Power: voltage to port, port to top-sheet terminal — no port needed on other sheets.
- [ ] **Test points present as symbols.**
- [ ] **Signal ground used deliberately**, distinct from other ground types.
- [ ] **Sheet isn't overloaded.** Too much on one sheet is a real defect; split by function.
- [ ] **Values are standard E-series** and the part actually exists on the supplier.
- [ ] **Revision number matches between schematic and BOM** in project options.
- [ ] **Compile is clean.**

## Related
- Conveying Design Intent on Schematics for the why behind several of these
- PCB Design Review Checklist for the formal review pass
