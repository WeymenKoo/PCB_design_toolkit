<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Decoupling Capacitor Selection.md`. His own notes. -->
> [!tip] Quick answer
> One capacitor per power pin, roughly 10 nF–1 µF, placed as close to the pin as physically possible. Add bulk electrolytic separately for load steps.

## Why it matters
A decoupling cap is a local energy reservoir. When an IC switches, it demands current faster than the upstream regulator can respond; without local charge the rail sags and the IC sees a supply glitch. The cap also gives high-frequency noise a short path to ground instead of letting it radiate around the board.

## Detail
Different capacitance values are effective over different frequency bands, so a spread is used:
- 10 nF–100 nF ceramic — high frequency, per power pin
- 1 µF–10 µF ceramic — mid band
- 100 µF electrolytic or polymer — bulk, absorbs load steps

## The layout part is the design part
Placement dominates value. Parasitic inductance in the trace and via between the cap and the pin is what limits effectiveness at high frequency. A 100 nF cap 10 mm away is worse than a 10 nF cap 1 mm away.

- Cap as close to the pin as the footprint allows
- Short, fat connection to the pin
- Via to the ground plane immediately at the cap pad, not routed around

## Rules of thumb
- Every power pin gets its own decoupling cap. Not every IC — every *pin*.
- Bulk goes near the point of load or the connector entry, not scattered.
- A common pairing is 100 µF electrolytic alongside 100 nF ceramic.

## Gotchas
- The ceramic here should be X7R-class; see Ceramic Capacitor Dielectric Codes for why the effective value is lower than printed.

## Sources
- Interview Prep Technical Notes
