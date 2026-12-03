<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Conveying Design Intent on Schematics.md`. His own notes. -->
> [!tip] Quick answer
> The schematic is a communication document. If a design decision only lives in your head or the BOM, it will be undone by the next person.

## The principle
A schematic that is electrically correct but silent about *why* is an incomplete deliverable. The PCB designer, the reviewer, and future-you all read it as the primary source of intent.

## Techniques
- **Notes on the sheet.** If a resistor must be pulse-withstanding, say so in a coloured schematic note. Don't rely on the BOM line.
- **Thick wires for high current.** Visual weight communicates current level at a glance — for ganged grounds and main power runs.
- **Colour-coded net groups.** Power in red, ground in black, signal groups by function. The colours carry into the PCB editor.
- **Test points appear on the schematic.** If it's a test point in the design, it's a symbol, not an afterthought.
- **Layout hints.** Note which components must be near which — decoupling, sense lines, thermal.
- **Logical component placement.** Arrange the schematic so it mirrors intended physical placement where possible; parts that should be close on the board should be close on the sheet.

## Signal ground vs ground
Use signal ground symbols deliberately. Ground is a bidirectional port; distinguishing signal, power, and chassis grounds in the schematic tells the layout engineer where the separations belong.

## Sheet structure
- Top sheet for MCU: if a pin crosses to another sheet, place a port on top of the net label
- Top sheet for power: voltages connect to a port, port connects to terminal at the top sheet, and no port is needed on the other sheets
- Splitting into multiple sheets by function beats cramming one dense sheet

## Related
- Schematic Capture Checklist

## Sources
- How To Altium
- Weymens Log
