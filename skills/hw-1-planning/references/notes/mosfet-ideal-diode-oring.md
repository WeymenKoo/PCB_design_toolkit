<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/MOSFET Ideal Diode ORing.md`. His own notes. -->
> [!tip] Quick answer
> Replace an ORing Schottky with an N-channel MOSFET plus a controller. You lose the forward drop and the heatsink, you gain a control IC and some complexity.

## The problem
Redundant supplies need to reach a common load node without back-feeding each other. Schottky ORing diodes do this simply, but the forward drop costs you voltage headroom and dissipates real power as load current climbs — which then demands heatsinks or large thermal copper pours.

## How the MOSFET version works
1. The controller monitors voltage across the MOSFET's source and drain.
2. In forward operation it charges the gate, turning the FET on. Current flows through Rds(on), so the effective drop is tiny.
3. If reverse current is detected — one supply fails or sags — the controller rapidly discharges the gate to block reverse conduction.
4. Response is fast, on the order of tens of nanoseconds, which is what keeps the transient from propagating.

## Trade-off
| | Schottky ORing | MOSFET ideal diode |
|---|---|---|
| Drop | ~0.3–0.5 V, fixed | I × Rds(on), tiny |
| Loss at high current | Large, needs thermal design | Small |
| Complexity | One part | FET + controller + layout care |
| Cost | Low | Higher |
| Failure mode | Simple | Controller can misbehave |

At low currents the diode wins on simplicity. At high currents the FET wins decisively.

## Where it showed up
Dual battery input with reverse polarity protection and ideal-diode ORing on the AeroDesign power modules.

## Seen in
- Wiring Hub and Power Distribution System

## Sources
- Interview Prep Technical Notes
