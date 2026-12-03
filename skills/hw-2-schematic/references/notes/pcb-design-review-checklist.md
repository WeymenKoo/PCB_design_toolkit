<!-- From Weymen's EE logbook (Obsidian), `02 Procedures/PCB Design Review Checklist.md`. His own notes. -->
> [!tip] Quick answer
> Walk the change log against the schematic row by row. Confirm each change is present, correct, and tested. Sign and date.

## Who's in the room
The designer plus at least two reviewers. At Dometic the sign-off was by two named engineers, dated.

## Process
1. Open the change log spreadsheet for this revision alongside the schematic.
2. For each row, locate the change in the schematic.
3. Confirm the change is implemented.
4. Confirm the value is correct.
5. Confirm it has been **tested** — separate from confirming it exists.
6. Mark unimplemented changes **Open**, not Closed, so they carry to the next revision.
7. Sign and date.

## Checks in the same pass
- [ ] Resistor and capacitor values are standard E-series
- [ ] Every part exists and is currently purchasable
- [ ] BOM consolidation opportunities — if the board already uses many 100 V caps, can the 50 V ones become 100 V?
- [ ] Special-feature parts are annotated on the schematic, not only in the BOM
- [ ] Revision number matches between schematic and BOM
- [ ] Schematic compiles clean
- [ ] Design intent notes present for anything non-obvious

## Useful Altium trick
The schematic editor can highlight components and cross-probe them, which makes walking a change log much faster than hunting by reference designator.

## Questions worth asking about any specialty part
- Should this feature be denoted on the schematic?
- Is it easy to source? Specify the MPN, or specify the feature and allow equivalents?

## Related
- Change Log Discipline
- Pulse Withstanding Resistors — the review that generated most of this checklist
