<!-- From Weymen's EE logbook (Obsidian), `02 Procedures/Altium Outjob Setup.md`. His own notes. -->
> [!tip] Quick answer
> Configure an Outjob file once, then regenerate all outputs with F9 after every change instead of exporting by hand.

## Why
Manual export is where revision mistakes come from — you re-export Gerbers and forget the assembly drawing, and the fab gets a mismatched set. An Outjob makes the whole output set one keystroke.

## What to configure
- **Schematic documentation output** — PDF of the schematic set
- **Fabrication output** — Gerbers, NC drill, netlist
- **Assembly output** — pick and place, assembly drawings, BOM

Once set up, press F9 after any change to regenerate everything consistently.

## Verification
- Open the generated Gerbers in a viewer before sending. Every time.
- Check the revision number appears in the silkscreen and in the output filenames.

## To expand
- Container settings for output paths and per-revision folders
- Variant handling if the board has assembly variants

## Sources
- Altium getting-started guides on Outjob files, schematic documentation outputs, fabrication outputs, and assembly data outputs
