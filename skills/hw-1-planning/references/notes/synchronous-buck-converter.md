<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Synchronous Buck Converter.md`. His own notes. -->
> [!tip] Quick answer
> Replace the freewheeling diode with a second FET to kill the diode drop. Switching frequency is the central trade: low fsw is efficient but needs bigger L and C.

## Why synchronous
A plain buck loses roughly 0.7 V across the freewheeling diode every time it conducts. At high output current that's a large fraction of total loss. Replacing it with a low-side FET drops the loss to I²·Rds(on).

## Loss split
- S1 (high side) — switching loss
- S2 (low side) — conduction loss, negligible switching loss
- Deadtime is mandatory to stop both conducting at once

See MOSFET Power Losses.

## Switching frequency selection
The core trade-off:

| Lower fsw | Higher fsw |
|---|---|
| Less switching loss, better efficiency | More switching loss |
| Needs larger L and larger Cout to meet ripple | Smaller passives, smaller board |
| Slower transient response for a given L | Better transient response |

Ripple and load-transient requirements set the floor on L and Cout for a given frequency. On controllers like the ISL8117A, fsw is set by a resistor from the RT pin to ground.

## Continuous vs discontinuous conduction
- **CCM** — inductor current never reaches zero in a cycle. Normal operating mode.
- **DCM** — at light load the inductor fully discharges before the cycle ends. The governing equations change, and the output capacitor discharges each cycle, raising switching losses. Worth knowing which mode you're designing for at minimum load.

## Practical
The AeroDesign power module steps 16.4 V down to 5 V using an ISL8117A, sized for high current on a 2-layer stackup.

## Seen in
- Wiring Hub and Power Distribution System

## Sources
- ISL8117A
