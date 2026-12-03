<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Pulse Withstanding Resistors.md`. His own notes. -->
> [!tip] Quick answer
> Laser-trimmed resistors that survive short high-energy pulses. Use them where inrush dumps energy into a small package — soft-start on a hot-swap, for example.

## Why it matters
A normal thick-film chip resistor can contain manufacturing defects that create local hotspots. Under a short, high-power pulse the energy concentrates at that defect and the part fails, even though the average dissipation is well within rating. Pulse-withstanding parts are laser-trimmed to a uniform element and specified against a pulse energy curve rather than only steady-state power.

## Where it came up
On the GCU power board, a pulse-withstanding 0402 was justified over a larger 3216 in the soft-start circuit of the hot-swap. The older P2.9 board's ordinary 0402 had never failed in the field — so the change was peace of mind rather than a fix for an observed problem. Worth being honest about that distinction in a change log.

## Review-level questions this raised
These are good questions to ask of *any* specialty part, not just this one:
- **Can we denote the feature on the schematic?** A yellow schematic note is cheap and stops the next person substituting a generic part. Design intent that lives only in the BOM gets lost.
- **Is it easy to source?** Do we specify a manufacturer part number, or specify the *feature* and let purchasing find equivalents? Specifying the feature keeps second-sourcing possible; specifying the MPN keeps the exact behaviour.

That second question is the real reusable lesson: naming a part locks in behaviour and locks out alternatives.

## Gotchas
- Pulse rating is specified against a waveform. Your pulse must be compared to *their* waveform, not just to a joule number.

## Seen in
- GCU Rev6 power board review with two senior engineers

## Sources
- Weymens Log
