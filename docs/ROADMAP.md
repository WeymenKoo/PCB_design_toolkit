# Roadmap: the KiCad toolkit (revised 2026-12-03)

## What went wrong in the first pass

The pilot board took over. Seven routing passes (r1 to r7) were spent tuning one board, and the scripts written for it
hardcode that board's parts, nets and isolation gaps. Little of it is reusable.

The schematic was the clearest failure. It was generated with one global label on every pin: electrically correct,
but nothing like the owner's sheets. Measured with `hwkit check-sch` (below):

| | Pilot (generated) | LibreVNA (drawn by a person) |
|---|---|---|
| Pins that reach their net only through a label | **96 %** | 11 % |
| Power rails drawn as labels instead of power ports | **274** | 0 |
| Decoupling cap to the pin it serves, median | **152 mm** | 37 mm |
| Required rules of the owner's standard failed | 4 | 4 (different ones) |

The skill that should have prevented this (`kicad-schematic-draft`) was never applied.

## Principles

1. **The toolkit is the product. The pilot is a test case.** Every piece of work lands as a reusable tool, rule or block
   with a test. Board-specific tuning without a reusable result is not done.
2. **The owner's standard is the spec.** `docs/STANDARD.md` turns the owner's Altium Standard, the Henkel/Nguyen benchmark
   and the ThunderScope placement patterns into machine-checkable rules. `hwkit check` enforces them. The checker comes
   first because every generator is judged by it.
3. **Blocks are drawn, not generated.** A block is a schematic sheet drawn to the standard once (by the owner, or by
   Claude and then reviewed), plus a hand-routed layout snippet, plus a small `block.yaml` (parameters, ports, part roles,
   pins checked against which datasheet page, firmware status). A project schematic is a hierarchy of block sheets and a
   top sheet that wires their ports. Nothing is ever drawn as label-per-pin again.
4. **Layout reuses the blocks.** Each block's layout snippet is placed as a rigid group; placement arranges blocks, not
   parts. Routing wraps the open-source router (KiCadRoutingTools) with the order learned on the pilot: IC fan-out,
   plane vias, signals, cleanup.
5. **Gates decide, not impressions.** A step counts only when its gate passes: ERC, schematic-to-board parity, DRC,
   fab checks DRC lacks (via-in-pad, edge pads), and the style score.
6. **The local model comes last** and only fills `board.yaml` from fixed menus.

## Scope and definition of done (owner, 2026-12-03)

The toolkit takes a project from requirements to **"ready to route"** without the owner:

1. **Schematic**, captured automatically and drawn for a professional engineer to read: blocks, wired circuits,
   power ports, decoupling next to its pin, left-to-right flow. Gate: `check-sch` 0 required failures and every
   style metric inside the range of the owner's own sheets.
2. **Rules**: stackup, net classes by name pattern, impedance-controlled classes with widths and gaps, fab floors,
   isolation where needed. Gate: impedance widths confirmed with the fab calculator and recorded in `hwkit.toml`.
3. **Placement** of the whole board, blocks as rigid groups, with each block's **local layout** done (decoupling,
   crystal, regulator loop, connector escape). Gate: `check-pcb` 0 required failures, owner approves the preview.

Target class: **4 layers, single-sided PCBA (JLCPCB), up to ~150 parts, USB 2.0 HS and slower** (CAN FD, SWD, UART,
I2C/SPI, simple bucks and LDOs). Anything beyond that (DDR, >1 GHz, RF matching, high-voltage isolation, 6+ layers)
is the owner's. Global routing of the remaining nets is optional output (autorouter as a draft), not the product.

The hard part is item 1. Automatic placement of arbitrary netlists into readable sheets is unsolved; the plan
does not try it. Readability comes from **blocks drawn once to the standard** and composed by `hwkit new`; the
generator only places blocks on sheets and draws the short inter-block wiring and ports. A circuit with no block
gets a block written first, reviewed once, then reused.

## One tool, two CAD backends (owner, 2026-12-03)

hwkit is one tool for KiCad and Altium. Nothing above the file format is written twice.

| Layer | What lives there | Tool-specific? |
|---|---|---|
| Spec | `hwkit.toml`, `board.yaml`, `block.yaml`, `docs/STANDARD.md`, fab and stackup presets, impedance | No |
| Model | `hwkit.model`: sheets, symbols, pins with connection points, wires, labels, ports, power ports; board footprints, pads, tracks, vias, zones, texts, rules | No |
| Engine | `check-sch`, `check-pcb`, `check-parity`, `rules`, `new`, `place`: all operate on the model | No |
| Backend | `hwkit.backends.kicad` (own S-expression reader/writer, `kicad-cli` for ERC/DRC/PDF) and `hwkit.backends.altium` (altium-monkey for SchDoc/PcbDoc/PrjPcb) | Yes |

Decisions:
- **Checks first, generation second, per backend.** Reading is trusted; writing is not until the real tool reopens the file.
- **A block is native per tool, bound by one `block.yaml`.** The owner's Altium sheets (TPS5450 buck, LM5146 buck, e-fuse)
  and KiCad sheets (FoC) are the block sources. A block may exist in one tool or both; where both exist,
  `check-parity` must prove the two sheets are the same circuit. No automatic KiCad-to-Altium drawing conversion:
  symbols and libraries differ, and converted sheets are what the owner rejected in the pilot.
- **Altium has no headless mode.** hwkit's own checks and parity run anywhere; Altium ERC/DRC and output jobs run only
  on the owner's Windows machine with Altium open. Every Altium milestone therefore ends with an owner-side open-and-check.
- **altium-monkey is AGPL-3.0**, hwkit core is not tied to it: the Altium backend is an optional install, imported
  only when an Altium file is given. Pin its version (date-versioned, near-daily releases).

Feasibility (2026-12-03, altium-monkey 2026.11.26, Linux, no Altium): the owner's Power Board Rev3 project loads and
compiles to 129 components and 279 nets; a sheet exposes pin connection points, wire vertices, power ports and net
labels (everything `check-sch` needs); the PcbDoc exposes 2434 tracks, 612 vias, 20 net classes and 46 rules.

| # | Deliverable | Accepted when |
|---|---|---|
| U1 | `hwkit.model` + KiCad backend refactor (no behaviour change) | All existing tests pass unchanged through the model |
| U2 | Altium backend, read side: `check-sch`, `check-pcb`, `profile` on `.PrjPcb` | Runs on all 9 of the owner's Altium project folders; thresholds recalibrated on them (Altium is most of the owner's work) |
| U3 | `check-parity` on the shared netlist shape, within a project and across tools | 0 false mismatches on Power Board Rev3 and FoC |
| U4 | `hwkit rules --tool altium`: net classes, width/gap/clearance rules, stackup | Owner opens the copy in Altium: rules present, DRC runs |
| U5 | Block library harvested from the owner's sheets in both tools; `hwkit new --tool kicad|altium` | Same `board.yaml` gives a KiCad project and an Altium project with identical netlists |
| U6 | Placement with local layout in both backends | KiCad: automated gate. Altium: owner opens the copy, components and local routes present |

U1-U3 come before M3. M4 and M5 become U5 and U6.

## Progress (2026-12-03, pilot 2)

`hwkit build` takes `pilots/can_usb_adapter/board.py` from blocks to a checked KiCad project: drafter (M3), four
blocks (M4), placement with local layout (first half of M5). Still to do before "ready to route" is met in full:
KiCad ERC in the loop (needs KiCad 8+), schematic-vs-board parity, block layout snippets instead of rule-placed
satellites, placement on a common grid, silkscreen. Routing stays out of scope except as an optional draft.

## Milestone 1 skill set (2026-12-03)

[`skills/`](../skills/): five consolidated Claude skills (planning, schematic capture, PCB layout, bring-up,
documentation), each with KiCad and Altium sections and the hwkit commands and gates. They replace nineteen
separate skills, which live on unchanged as reference files. The open item from 2026-12-02 (consolidate into
five) is closed.

## Milestones (each has an acceptance test)

| # | Deliverable | Accepted when |
|---|---|---|
| M0 | This plan; `docs/STANDARD.md`; `hwkit check-sch` with tests | Flags the pilot as machine-drawn; no false four-way junctions on LibreVNA; tests pass. **Done in this PR.** |
| M1 | (in progress: `check-pcb` house-style rules and `profile` done 2026-12-03) `hwkit check` complete: `check-pcb` (DRC with project rules, via-in-pad, edge pads, router-log failure reasons), `check-parity` (schematic vs board netlist), one report | Finds every known defect on pilot r4/r7 without hand inspection |
| M2 | (in progress: `hwkit rules` writes net classes, colours, .kicad_dru and impedance table from hwkit.toml, 2026-12-03) KiCad 10 project template: A3 title block and front sheet, numbered sheets, net classes by name pattern, net colours by function, JLCPCB rule sets and stackups | A new project from the template passes `check` with 0 required failures |
| M3 | `hwkit draft`: draws a block from a netlist using the textbook templates (decoupling rungs, divider, LDO, buck, pull-ups, MCU core); calibrated on the owner's own sheets | Its sheets score at least as well as the owner's sheets on every metric; owner accepts 3 drafted blocks |
| M4 | Block library (first 8: USB-C device, LDO, buck, STM32 core, RP2040 core, CAN FD port, Cortex debug header, status LEDs) and `hwkit new` from `board.yaml` | Pilot schematic rebuilt from blocks: netlist identical to `design.py`, 0 required failures, label-only pins under 20 % |
| M5 | `hwkit place` (blocks as rigid groups) and `hwkit route` (generic wrapper, config instead of hardcoded nets) | Pilot: 0 unconnected, 0 DRC errors, 0 via-in-pad, same result on two runs |
| M6 | Local model fills `board.yaml` (Ollama, JSON schema, one decision per call) | 18 of 20 test specs give a valid, correct block list |

## What happens to the pilot

Frozen at r7 as a regression case (`pilots/multiprotocol_debugger/`). It is rebuilt at M4 and M5 from blocks, through the
toolkit, not by more board-specific scripts. Generic pieces written for it move into `hwkit` as they are needed:
`drc7.py`, `uncon.py`, `kicad_pcb_scan.py`, the router pipeline and parametric geometry.

## Inputs still needed from the owner

- Done: the owner's KiCad projects calibrated the checker (2026-12-03, docs/STANDARD.md).
- Impedance widths: one run of the JLCPCB impedance calculator per class (account-side, owner).
