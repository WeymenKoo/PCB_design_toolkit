# Schematic standard, machine-checkable form

Source: the owner's *Altium Standard Draft* (updated 6 July 2026), the Henkel/Nguyen benchmark and the ThunderScope
placement patterns (claude.ai project "EE skills"). Adapted to KiCad. Levels follow the owner's legend:
**REQ** = must, **REC** = should, **OPT** = may.

`hwkit check-sch <root.kicad_sch>` checks the rules marked with an id. Rules without an id are not automated yet.

## Grid and wiring

| Id | Level | Rule | Measured as |
|---|---|---|---|
| `grid-100` | REQ | Everything on the 100 mil (2.54 mm) grid | share of wire ends, symbol anchors, labels and pins on grid, at least 99 % |
| `off-grid` | REQ | Nothing off KiCad's 50 mil grid (otherwise connections can silently fail) | count, must be 0 |
| `junction-3way` | REQ | Only three-way junctions | points with 4 or more distinct directions (stacked pins of one symbol count once) |
| `no-diagonals` | REQ | No diagonal wires | count |
| `wired-not-labelled` | REC | Pins are wired to their circuit; labels carry signals between groups, not one per pin | share of pins whose net on the sheet has no other pin and is reached only through a label. Provisional limit 35 % (human reference: LibreVNA 11 %) |
| `decap-adjacent` | REC | Decoupling drawn next to the power pin it serves, mirroring the PCB | distance from cap to nearest IC pin on the same rail; flag over 25 mm (provisional) |
| | REC | Signal flows left to right; power top to bottom; VDD at the top of a symbol, GND at the bottom | not automated |
| | REC | Series parts horizontal and inline, shunt parts vertical; feedback returns to the left | not automated (ThunderScope pattern) |

## Power and ground

| Id | Level | Rule | Measured as |
|---|---|---|---|
| `rails-as-ports` | REQ | Rails use power ports, not labels (rails from an IC's own regulator stay local to the sheet) | global labels whose name looks like a rail |
| `gnd-down` | REC | Ground symbols point down | rotated ground symbols |
| | REC | GND port names hidden; different grounds use different symbols | not automated |

## Names and values

| Id | Level | Rule | Measured as |
|---|---|---|---|
| `net-uppercase` | REQ | Net and port names uppercase | labels with lowercase letters (bus braces ignored) |
| `diff-suffix` | REQ | Differential nets end `_P`/`_N` or `_H`/`_L` | names ending DP, DM, + or - |
| `leading-decimal` | REQ | Never a leading decimal (`.1u`); prefer engineering notation (`100n`) | values starting with `.` |
| `value-units` | REC | Units omitted (`100n`, `4.7k`) | values ending in F, H, ohm |
| | REQ | Clocks `CLK_<freq>M`; power good `POK_<rail>`; active low `_B` (REC) | not automated |
| | REQ | No critical node unlabelled (switch node, clock in/out) | not automated |

## Hierarchy and annotation

| Id | Level | Rule | Measured as |
|---|---|---|---|
| `global-labels` | REC | Hierarchical design with local labels and sheet ports; few global labels | count, limit 5 per sheet (provisional) |
| `sheet-prefix` | REC | Sheet names start with a number (`2 power`, `3-1 mcu power`) | sheet names |
| `annotation-by-sheet` | REC | References numbered by sheet: 2xx on sheet 2 | share of a sheet's references in one hundreds block |
| | REC | One functional block per sheet; MCU GPIO grouped by peripheral | not automated |

## Presentation (from the benchmark, not yet automated)

- A3 landscape by default; big centred sheet title; one body font and size.
- Colour carries meaning, with a legend: power orange/red, ground grey/brown, analog/RF purple, clock yellow,
  digital green/blue/cyan (owner's net colour scheme).
- Notes beside the circuit they explain: design equations with real values, layout notes, warnings.
