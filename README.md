# PCB Design Toolkit

> **This is an AI-run project.**
> It is an experiment to see what Claude (Anthropic's AI model) can do on a real
> hardware-tooling project. The design decisions, code, templates and documentation
> in this repository are written by Claude. A human (Weymen Koo) sets the goals,
> reviews the results and does the final polish on boards, but does not write the
> tooling by hand.
>
> Treat everything here as experimental. Nothing in this repository has been
> validated for production use. Check any output (schematics, layouts, fabrication
> files) yourself before you build or order anything from it.

## What this is

A personal KiCad 10 toolkit that turns the owner's repeatable PCB work into checks, templates and blocks:

- `hwkit check`: checks a project against the owner's standard ([`docs/STANDARD.md`](docs/STANDARD.md))
- a KiCad project template (rules, net classes, stackups, title block, colour code)
- a library of blocks, each a schematic sheet drawn to the standard plus a hand-routed layout snippet
- commands to build a project from a short spec, place the blocks, route between them, and check every step
- later, a small local model that fills in the spec offline

Plan and milestones: [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Latest result: CAN FD to USB adapter, schematic to "ready to route" in one command

[`pilots/can_usb_adapter/`](pilots/can_usb_adapter/) is the first board built end to end by the toolkit
(`python3 -m hwkit build pilots/can_usb_adapter/board.py`). **Ready to route, not fab-ready.**
Schematic: [PDF](pilots/can_usb_adapter/docs/can_usb_adapter_schematic.pdf). Gates: [report](pilots/can_usb_adapter/docs/report.md).

| MCU sheet | CAN sheet |
|---|---|
| ![MCU sheet](pilots/can_usb_adapter/docs/sch-3.png) | ![CAN sheet](pilots/can_usb_adapter/docs/sch-4.png) |

![placement preview](pilots/can_usb_adapter/docs/layout_top.png)

| Gate | Result |
|---|---|
| Drawn netlist equals intended netlist (KiCad's own netlister) | 29 nets, 0 mismatches |
| Owner's standard, required rules | 0 failed |
| Pins that reach their net only through a label | 5 % (owner's sheets 1-27 %, pilot 1 was 96 %) |
| Footprints placed, courtyard overlaps, clearance errors | 58 of 58, 0, 0 |
| Local layout | 34 part-to-pin tracks, 14 decoupling ground vias |
| Routing, silkscreen, KiCad ERC, fab-confirmed impedance | Open |

## Claude skill set (milestone 1)

[`skills/`](skills/): `hw-planning`, `schematic-capture`, `pcb-layout`, `pcb-bringup`, `hw-documentation`.

## Status (2026-12-03)

The plan was revised: the first pass spent too long tuning one board and its generated schematic was nothing like
the owner's style. The toolkit now comes first and boards are test cases.

| Milestone | State |
|---|---|
| M0 plan, standard, schematic checker | **Done** |
| M1 full `check` (board, parity, fab) | `check-pcb`, netlist parity against KiCad, DRC wrapper done; schematic-vs-board parity next |
| M2 project template | `hwkit rules` done (net classes, DRC rules, impedance); title block and front sheet come from the drafter |
| M3 schematic drafter | **Working** (`hwkit/draft.py`): wired sheets, power ports, hierarchy; proven on pilot 2 |
| M4 block library, `hwkit new` | 4 blocks (USB-C device, 3.3 V LDO, STM32G0B1 core, CAN FD port); `hwkit build` runs a board file |
| M5 place and route | Placement with local layout **working** (`hwkit/place.py`); routing not started |
| U1-U3 unified model, Altium read side, parity | Next (feasibility proven on an owner Altium project) |
| M6 local model | Planned |

### Commands

```
python3 -m hwkit build pilots/can_usb_adapter/board.py     # schematic, rules, placement, every gate, report
python3 -m hwkit check-sch path/to/root.kicad_sch          # summary, exit code 1 if a required rule fails
python3 -m hwkit check-pcb path/to/board.kicad_pcb         # layout house style (test points, sizes, angles)
python3 -m hwkit profile a.kicad_pcb b.kicad_pcb           # metrics table to compare boards
python3 -m hwkit init my_project/ && python3 -m hwkit rules my_project/x.kicad_pro   # choices, net classes, DRC rules, impedance
python3 -m pytest -q tests                                 # tests
```

The checkers are pure Python and read any KiCad version's files. `build` needs KiCad's symbol and footprint
libraries, `kicad-cli` and the `pcbnew` Python module (KiCad 7 or newer).

### Pilot 1 (frozen as a regression case)

[`pilots/multiprotocol_debugger/`](pilots/multiprotocol_debugger/): an isolated USB debug tool with SWD/JTAG, USB-UART
and two CAN FD channels. Frozen at routing pass r7: 3 connections open, **not fab-ready**. It will be rebuilt from blocks
at milestones M4 and M5.

- [Schematic PDF (7 pages)](pilots/multiprotocol_debugger/docs/MPD_schematic.pdf): generated with one label per pin.
  `hwkit check-sch` flags it: 96 % of pins reach their net only through a label.
- Layout preview, r7 (126 x 54 mm; red top copper, blue bottom copper):

![PCB layout preview, routing pass r7](pilots/multiprotocol_debugger/docs/images/routing_r7.png)

Agents: start with [`CLAUDE.md`](CLAUDE.md).

## How to read the commit history

Commits made by Claude carry a `Co-Authored-By: Claude` line. Commits without it
were made by a human.
