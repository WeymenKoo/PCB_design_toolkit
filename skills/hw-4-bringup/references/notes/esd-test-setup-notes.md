<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/ESD Test Setup Notes.md`. His own notes. -->
> [!tip] Quick answer
> Grounding a metallic housing can make ESD results worse, not better. Test both configurations before assuming.

## The observation
During ESD testing across IMU, touchpad, HCU, GCU and PCU, the test result was worse when the metallic housing was grounded than when it was floating.

That's counterintuitive — grounding feels like the safe default. But a grounded housing gives the discharge current a defined path *through* the product to ground, and that path may run past sensitive circuitry. A floating housing lets the whole assembly rise in potential together, so less current flows through internal returns.

## Practical takeaway
Housing grounding is a design variable to be tested, not a foregone conclusion. Test both.

## To expand
- Contact vs air discharge
- Discharge points selection
- Pass criteria: does the unit need to survive, or survive and continue operating without reset?
- Relationship to Capacitive Grounding and AC Coupling

## Context
Part of a broader EMC campaign that also covered conducted emissions, radiated immunity, and EFT.

## Seen in
- Project Z Power and Control Units

## Sources
- Weymens Log
