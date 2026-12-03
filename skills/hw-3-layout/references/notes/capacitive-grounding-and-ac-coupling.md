<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Capacitive Grounding and AC Coupling.md`. His own notes. -->
> [!tip] Quick answer
> A capacitor between two grounds shorts them together at high frequency while keeping them DC-isolated.

## The idea
When two ground references must stay separate at DC — to avoid a ground loop, or because they're at different potentials — but you still need a low-impedance return for high-frequency noise, a capacitor between them does both. It presents high impedance at DC and low impedance as frequency rises, so RF sees a single ground and DC does not.

## Where you see it
- Chassis ground to signal ground on a shielded enclosure
- Shield termination on cable entries
- Isolated supply grounds where EMI still needs a return path

## Gotchas
- Value and package set the effective frequency band. Parasitic inductance in the cap and its mounting limits high-frequency performance, same as with Decoupling Capacitor Selection.
- Voltage rating must cover the worst-case potential difference between the two grounds, including transients.
- This interacts with ESD test results — whether a metallic housing is grounded changes ESD behaviour, sometimes for the worse. See ESD Test Setup Notes.

## Sources
- Weymens Log
