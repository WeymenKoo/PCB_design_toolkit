<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Change Log Discipline.md`. His own notes. -->
> [!tip] Quick answer
> Every change is a row. Open until implemented and verified, then Closed — never delete a change that wasn't implemented.

## The practice
Between revisions, changes are tracked in a single spreadsheet, one row each, cross-referenced against the schematic during review.

**Status matters.** If a change hasn't been implemented, mark it **Open**, not Closed. Closing an unimplemented change erases it — nobody can go back and pick it up. Open items survive to the next revision.

## Review workflow
The change log is read against the schematic during a formal review:
1. Reviewer cross-references each change-log row to the actual schematic
2. Verify the change is present and the value is correct
3. Agree the change is done *and* that it's been tested — those are two separate confirmations
4. Sign off, by name and date

Signing and dating is what makes it an engineering record rather than a to-do list.

## Also checked during that pass
- Resistor and capacitor values are standard E-series values
- The part actually exists and is purchasable
- Revision number matches between schematic and BOM in project options
- Schematic compiles clean

## Why this is worth copying
It scales. The same discipline works on a student team as at a company, and it's the thing that makes a design review productive rather than a meeting where people squint at a schematic.

## Related
- PCB Design Review Checklist

## Sources
- Weymens Log
