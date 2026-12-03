# Instructions for AI agents working in this repository

**Read `docs/ROADMAP.md` first.** The toolkit (`hwkit/`) is the product; the pilot board is a frozen test case.
Every change lands as a reusable tool, rule or block with a test. No board-specific tuning without a reusable result.
Schematic output must pass `python3 -m hwkit check-sch` with 0 required failures; never generate label-per-pin sheets.

This repository is an AI-run experiment (see README.md). Claude writes the tooling; the owner,
Weymen Koo, sets goals, reviews and does final board polish. Read this file first, then the
pilot's context files before touching anything.

## Where the context lives

- `docs/ROADMAP.md` - plan and milestones. `docs/STANDARD.md` - the owner's schematic rules in checkable form.
- `hwkit/` - the toolkit. `tests/` - its tests (`python3 -m pytest -q tests`).
- `pilots/can_usb_adapter/` - pilot 2, the board built end to end by `python3 -m hwkit build`. Its README holds
  assumptions, sources and open items. Blocks live in `hwkit/blocks/`; a block states its sources in its docstring.
- `pilots/multiprotocol_debugger/` - pilot 1, frozen at r7 as a regression case.
  - `README.md` - what it is, status, how to regenerate everything.
  - `docs/03_session_log.md` - what happened, in order, including the owner's instructions.
  - `docs/02_decisions.md` - every design decision and why. Do not reverse one silently.
  - `docs/04_status_and_open_items.md` - what is done, what is broken, what is next.
  - `docs/05_toolkit_lessons.md` - what worked and failed in the automation. Read before writing tooling.
  - `docs/06_environment.md` - tool versions, sandbox limits and workarounds.

## Authority (owner, 2026-12-02)

- Claude makes all design decisions for this project and records them in the decision log.
- Ask the owner only about things that affect their account, local files or machines.
- No questions between the high-level requirements and the final product. Deliverables on the repo README: schematic PDF and PCB layout preview.
- Other agent sessions also push here: fetch before every push, work on a branch, merge by pull request.

## Owner preferences (stated by the owner)

- Be critical and constructive. Be very concise on technical work; conversational otherwise.
- Fab: JLCPCB PCBA. Smallest R/C size 0402. Rework-friendly spacing. Single-sided assembly where possible.
- Wants a layout preview before any routing, and staged approval (placement, critical nets, rest).
- Routing must look deliberate: aligned parts, parallel traces at one common pitch (except
  differential pairs), vias evenly spaced from neighbouring nets, no needless loops.
- Test-point side/labels, assembly sides and schematic notation are per-project choices, declared in the
  project's `hwkit.toml` (house default: bottom, labelled with the net name, single-sided).
- Debug, status and power LEDs on every board. Design with an enclosure in mind.
- Schematic readability is not required if the circuit is functionally what the datasheets say.
  (A human-readable drafting stage is a toolkit goal, not a pilot blocker.)
- Goal is capability, not imitation: open tools that do what PCAN/IXXAT/Segger do are fine;
  matching their software is not a goal.

## House engineering rules (from the owner's hw-design-flow and hv-insulation skills)

- Ask for requirements, do not invent them. State assumptions in one block if told to proceed.
- Stages in order: napkin calcs, SPICE (where useful), parts search, power/thermal, BoM consolidation,
  schematic review, layout. Each ends with a checkpoint.
- Every number gets a source (datasheet section, app note, standard). Read pinouts from the PDF,
  never from memory: on this pilot memory got ISO1042 pin 11 wrong.
- Failure-mode checks: clamp sets the ceiling, gate charge vs driver, OCP that cannot trip,
  shared boot/debug pins (BOOT0 shared with CAN RX cost the owner a revision), analog supply
  isolation, hardware E-stop.
- Isolation spacing comes from IEC 60664-1 via the calculator in
  `pilots/multiprotocol_debugger/tools/iec60664_calc.py`, cross-checked with IPC-2221B, times 1.2 for fab tolerance.

## Working rules

- Never hand-write coordinates into `.kicad_pcb`. Geometry comes from scripts so it is reproducible.
- Work on copies (`*_auto_rN.kicad_pcb`); never overwrite the owner's hand-edited board.
- Every layout stage ends with DRC; report counts honestly. Never call a board fab-ready.
- Vendor datasheet PDFs are not committed (public repo). Fetch them using `docs/datasheets.md`.
