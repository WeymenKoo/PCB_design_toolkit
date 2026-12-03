# Schematic standard, machine-checkable form

Source: the owner's *Altium Standard Draft* (updated 6 July 2026), the Henkel/Nguyen benchmark and the ThunderScope
placement patterns (claude.ai project "EE skills"). Adapted to KiCad. Levels follow the owner's legend:
**REQ** = must, **REC** = should, **OPT** = may.

`hwkit check-sch <root.kicad_sch>` checks the rules marked with an id. Rules without an id are not automated yet.

## Grid and wiring

| Id | Level | Rule | Measured as |
|---|---|---|---|
| `grid-100` | OPT | Everything on the 100 mil (2.54 mm) grid. Required in the Altium standard; informational in KiCad, where the owner works on 50 mil | share of points on grid, at least 99 % |
| `off-grid` | REQ | Nothing off KiCad's 50 mil grid (otherwise connections can silently fail) | count, must be 0 |
| `junction-3way` | REQ | Only three-way junctions | points with 4 or more distinct directions (stacked pins of one symbol count once) |
| `no-diagonals` | REQ | No diagonal wires | count |
| `wired-not-labelled` | REC | Pins are wired to their circuit; labels carry signals between groups, not one per pin | share of pins whose net on the sheet has no other pin and is reached only through a label. Limit 30 % |
| `decap-adjacent` | REC | Decoupling drawn next to the power pin it serves, mirroring the PCB | distance from cap to nearest IC pin on the same rail; median at most 60 mm, caps over 100 mm listed |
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

## Calibration (2026-12-03)

Thresholds were set so the owner's own KiCad sheets pass and the generated pilot fails. No owner files are stored in
this repository; only these numbers.

| Project | Author | Label-only pins | Decap median | Wires per part |
|---|---|---|---|---|
| FoC motor controller | owner | 27 % | 49 mm | 4.15 |
| Sound-reactive lights | owner | 1 % | 29 mm | 4.42 |
| PCB heart | owner | 7 % | 29 mm | 3.81 |
| LibreVNA | reference (jankae) | 12 % | 37 mm | 3.71 |
| Multiprotocol debugger pilot | generated | **96 %** | **152 mm** | 2.94 |
| DC load rev E | unclear, likely generated: not used | 24 % | 167 mm | 3.10 |

The owner's sheets also show where practice differs from the written standard: active-low names use an `n` prefix
(`nRST`, `DRV_nFAULT`) rather than `_B`, values often carry units (`100nF`), and sheet names have no number prefix.
The checker reports these as written in the standard; the owner decides whether the standard or the practice changes.

## Project choices (`hwkit.toml`)

Owner, 2026-12-03: test-point side and labels, single- vs double-sided assembly and notation (units in values,
numbered sheet names, active-low style) are design choices of each project, not house rules. A project declares
them in `hwkit.toml` next to its `.kicad_pro` (`python3 -m hwkit init <folder>` writes one with the house
defaults). Declared choices are checked; undeclared ones are reported as INFO with the measured value and never
fail. Fab (`jlcpcb`, `pcbway-2oz`) and smallest passive are also set there.

| Key | Values | Rule ids |
|---|---|---|
| `[layout] testpoints` | bottom, top, any | `tp-side` |
| `[layout] testpoint_labels` | true, false | `tp-labelled` |
| `[layout] assembly` | single, double | `assembly` |
| `[layout] fab` | jlcpcb, pcbway-2oz | `via-fab`, `track-fab` |
| `[layout] min_passive` | 0201, 0402, 0603 ... | `min-passive` |
| `[schematic] value_units` | true (100nF), false (100n) | `value-units` |
| `[schematic] sheet_numbers` | true, false | `sheet-prefix` |
| `[schematic] active_low` | "_B", "n" | `active-low` |

## Layout rules (`python3 -m hwkit check-pcb`)

From the owner's stated layout preferences (CLAUDE.md). House style only: electrical DRC stays with KiCad.

| Rule id | Level | Rule | Measured as |
|---|---|---|---|
| `min-passive` | REQ | Smallest R/C/L size 0402 | passive footprint size from the footprint name |
| `tp-side` | choice | Test points on the declared side | TP footprints on B.Cu / F.Cu |
| `tp-labelled` | choice | Test points labelled with the net name | a silk text on the TP's side equal to the net name within 5 mm |
| `via-fab` | REQ | Vias at or above JLCPCB no-surcharge 0.45/0.2 mm | every via |
| `track-fab` | REQ | Tracks at or above 0.09 mm (JLCPCB 1 oz) | every segment |
| `leds` | REC | Power and status/debug LEDs on every board | LED footprints, at least 2 |
| `assembly` | choice | Assembly sides as declared | parts on B.Cu other than test points |
| `via-set` | REC | One or two via sizes | distinct size/drill pairs |
| `width-set` | REC | Few track widths, one per class | top 3 widths carry at least 90 % of segments |
| `angles` | REC | Routing at 0/45/90 degrees only | share of segments, at least 99 % |

### Layout calibration (2026-12-03)

`python3 -m hwkit profile` on the owner's two routed KiCad boards and the generated pilot. The sound-reactive
board is placed but not routed and is left out. No owner files are stored here; only these numbers.

| metric | FoC Motor Controller.kicad_pcb | PCB_Heart.kicad_pcb | MPD_auto_r7.kicad_pcb |
|---|---|---|---|
| layers | 6 | 4 | 4 |
| size_mm | (70.0, 70.0) | (59.6, 52.9) | (126.0, 54.0) |
| parts | 212 | 64 | 220 |
| smallest_passive | 0402 | 0402 | 0402 |
| passive_sizes | {'0402': 54, '0805': 29, '0603': 21, '1210': 12, '2512': 3} | {'0603': 12, '0805': 6, '0402': 4} | {'0402': 92, '0603': 12, '0805': 10} |
| handsolder_share | 0.32 | 1.0 | 0.0 |
| bottom_parts | 33 | 9 | 0 |
| testpoints | 38 | 12 | 34 |
| testpoints_bottom | 0 | 10 | 34 |
| testpoints_labelled | 0 | 0 | 34 |
| via_sizes | {'0.55/0.25': 344} | {'0.6/0.3': 86} | {'0.45/0.2': 489} |
| signal_width | 0.2 | 0.2 | 0.15 |
| top3_width_share | 0.96 | 0.97 | 0.98 |
| angle_45_90_share | 1.0 | 1.0 | 0.953 |


Read-out:
- Track widths and angles separate human from generated routing: the owner is at 100 % 45/90 with 96-97 % of
  segments on three widths. The pilot's router leaves 4.7 % any-angle stubs, mostly on GND and supply nets.
- Test-point side, labels and assembly sides differ between the owner's boards by design; they are project
  choices (see above), not house rules. The FoC sheets mix active-low styles (5 `n` prefix, 11 `_B`).
- Via sizes differ per fab (0.55/0.25 and 0.6/0.3 on the owner's PCBWay-era boards, 0.45/0.2 JLCPCB on the
  pilot). `via-fab` uses the JLCPCB floor; larger vias pass.
