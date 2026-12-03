# PCB almanac

> **AI-maintained.** Claude (Anthropic's AI model) writes and updates this repository; Weymen Koo sets the rules,
> reviews and keeps the final say. Nothing here is validated for production; check outputs before ordering.

How Weymen Koo designs printed circuit boards: what he asks for, what he rejects, how his own boards measure, the
parts and fabs he uses, his notes and books, and what each project taught. Claude reads it before every PCB project
and updates it after, so the next project starts from everything the last one learned.

| | |
|---|---|
| [`almanac/`](almanac/) | The knowledge. Start with [`00_how_to_use.md`](almanac/00_how_to_use.md) |
| [`skills/`](skills/) | Eight Claude skills: hw-1 planning, hw-2 schematic, hw-3 layout, hw-4 bring-up, hw-5 docs, hw-6 mechanical, hw-7 fab and ordering, hw-8 harnesses. His logbook notes live inside them |
| [`tools/`](tools/) | Optional helpers (hwkit): style checkers, schematic drafter, rules, placement |
| [`CLAUDE.md`](CLAUDE.md) | How Claude reads and updates the almanac |
| [`CHANGELOG.md`](CHANGELOG.md) | Every update, one line each |

## Use it in a project

Put this in the instructions of any project that involves a PCB:

```
For any PCB, schematic, layout, ordering or harness work: first read
github.com/WeymenKoo/PCB_design_toolkit (CLAUDE.md, then almanac/00-03 and the file for the current stage)
and follow it. Use the hw-1 to hw-8 skills. Never repeat anything in almanac/03_dislikes.md without asking me.
At the end of the work, and whenever I state a preference, reject an output or finish a board,
update the almanac as CLAUDE.md describes and merge it by pull request.
```

## Tools (optional)

```
cd tools
python3 -m hwkit check-sch path/to/root.kicad_sch     # schematic against almanac/04
python3 -m hwkit check-pcb path/to/board.kicad_pcb    # layout against almanac/05 and the project's hwkit.toml
python3 -m hwkit profile a.kicad_pcb b.kicad_pcb      # measure a finished board for the almanac
python3 -m hwkit build examples/can_usb_adapter/board.py   # blocks to a checked KiCad project
python3 -m pytest -q tests
```

The checkers are pure Python. `build` needs KiCad 7+ (libraries, `kicad-cli`, `pcbnew`). The earlier toolkit
project, both pilot boards and their logs are in branch `archive/toolkit-v0.1`.
