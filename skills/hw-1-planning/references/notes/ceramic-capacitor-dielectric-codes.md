<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Ceramic Capacitor Dielectric Codes.md`. His own notes. -->
> [!tip] Quick answer
> C0G/NP0 = stable and low value, use for timing and precision. X7R/X7S = high value per volume but drifts with voltage, temperature and age — decoupling and bulk only.

## Why it matters
Two capacitors with the same printed value can behave completely differently. Putting an X7R in an RC timing network or a filter corner gives you a circuit whose behaviour changes with applied DC bias. Class II dielectrics can lose a large fraction of their nominal capacitance at rated voltage.

## The code
The three characters encode low temperature limit, high temperature limit, and tolerance over that range.

| Code | Class | Character |
|---|---|---|
| C0G / NP0 | I | Near-zero temperature coefficient, very stable, low capacitance density, expensive per µF |
| X7R | II | −55 to +125 °C, ±15 % over range, high density, DC bias derating |
| X7S | II | Same temperature range as X7R, wider capacitance tolerance over it |
| Y5V / Z5U | II | Avoid in anything you care about |

## Rules of thumb
- Timing, oscillators, filter corners, references → C0G/NP0.
- Decoupling and bulk → X7R/X7S is fine and correct.
- Derate: for Class II, assume you get meaningfully less capacitance than nameplate at your actual DC bias. Check the manufacturer's bias curve, not just the datasheet headline.
- Voltage rating consolidation is a legitimate BOM move — if the board already uses a lot of 100 V parts, spec 100 V even where 50 V would do.

## Gotchas
- Class II capacitance also ages. A part measured on the bench today reads lower a year later.
- Larger case size for the same value usually means less bias derating.

## Seen in
- Checking BOM parts against Digikey descriptions during Project Z, Sept 2024
- BOM consolidation discussion in the GCU Rev6 power board review

## Sources
- Weymens Log
