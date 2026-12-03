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

## Status (2026-12-03)

The plan was revised: the first pass spent too long tuning one board and its generated schematic was nothing like
the owner's style. The toolkit now comes first and the pilot board is a test case.

| Milestone | State |
|---|---|
| M0 plan, standard, schematic checker | **Done** |
| M1 full `check` (board, parity, fab) | In progress: `check-pcb` house-style rules done; DRC wrapper and parity next |
| U1-U3 unified model, Altium read side, parity | Next (feasibility proven on an owner Altium project) |
| M2 project template | In progress: `hwkit rules` (net classes, DRC rules, impedance) |
| M3 schematic drafter | Planned |
| M4 block library, `hwkit new` | Planned |
| M5 place and route | Planned |
| M6 local model | Planned |

### Try the checker

```
python3 -m hwkit check-sch path/to/root.kicad_sch          # summary, exit code 1 if a required rule fails
python3 -m hwkit check-pcb path/to/board.kicad_pcb         # layout house style (test points, sizes, angles)
python3 -m hwkit profile a.kicad_pcb b.kicad_pcb           # metrics table to compare boards
python3 -m hwkit init my_project/ && python3 -m hwkit rules my_project/x.kicad_pro   # choices, net classes, DRC rules, impedance
python3 -m hwkit check-sch path/to/root.kicad_sch --json   # machine-readable
python3 -m pytest -q tests                                 # tests
```

Pure Python, no KiCad install needed, reads any KiCad version's schematic files.

### Pilot board (frozen as a test case)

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
