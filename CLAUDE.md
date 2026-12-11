# Instructions for Claude: Weymen's PCB almanac

This repository is a reference, not a product. It records how Weymen Koo designs PCBs, and it holds the Claude
skills that apply that knowledge. Every PCB project reads it first and writes back to it last.

## Before PCB work (any project, any tool)

1. Read `almanac/00_how_to_use.md`, then `01_profile.md`, `02_likes.md`, `03_dislikes.md`.
2. Read the almanac file for the stage you are in (schematic `04`, layout `05`, parts and fab `06`, checks `07`,
   books `10`).
3. Use the matching skill from `skills/`: hw-1 planning, hw-2 schematic, hw-3 layout, hw-4 bring-up, hw-5 docs,
   hw-6 mechanical, hw-7 fab and ordering, hw-8 connectors and harnesses. If the skills are installed in Claude, the
   installed copy should be the same text; if they differ, this repository wins.
4. Anything in `03_dislikes.md` is never produced again without asking him first.
5. Local-first: his local KiCad folder is the working copy. Before editing a design file, get his latest saves onto
   GitHub; after every merge, pull it into his local folder and confirm local HEAD equals `main`
   (`almanac/01_profile.md`, "Local-first workflow").
6. His older notes predate automation: apply their principles, not their manual procedures. Do by script what a
   script can do; leave him only the decisions and the final checks.

## Learning: what to record during a project

Record, with the date, in the almanac file it belongs to:
- **He states a preference or a rule** → `[stated]` in `02_likes.md` (or the stage file). His words, short.
- **He rejects or corrects an output** → `[rejected]` in `03_dislikes.md`: what was produced, what he said, what he
  wants instead. A correction that reverses an older entry: keep the old line, mark it `superseded by <date>`.
- **He finishes a board of his own** (his routing, his schematic) → measure it and add a `[measured]` row:
  `python3 -m hwkit profile <board.kicad_pcb>` and `python3 -m hwkit check-sch <root.kicad_sch>` from `tools/`.
  Altium: read with altium-monkey and record the same numbers. Store numbers only, never his files.
- **A part works on a built board** → add it to `06_parts_fab_stackup.md` with its LCSC number.
- **Something failed or worked in the process** → `[learned]` in `08_lessons.md`, with evidence.
- **Every project** → one entry in `09_projects.md`: what it was, what it taught, where its files live.
- **He writes a new note in his logbook** that a skill should use → copy it into that skill's `references/notes/`
  and add a line to the skill's notes table.

Do not record: guesses about what he likes, your suggestions he did not adopt, anything from one board applied as a
house rule (that is a project choice), secrets, company-internal processes, colleagues' names, his private files or
copyrighted PDFs (public repo).

## Writing back

1. `git fetch`, branch from `main` (`update/<project>-<date>`), edit, one line in `CHANGELOG.md`.
2. Keep entries short; merge duplicates instead of adding near-copies. Stated beats measured beats learned.
3. If a skill's method changed (not just a fact), edit `skills/<skill>/SKILL.md` and say so in the changelog; he
   re-adds the skill in Claude himself.
4. Open a pull request and merge it (other sessions push here too). Never force-push `main`.

## Layout of the repository

- `almanac/`: the knowledge. `skills/`: the eight Claude skills, with his notes under `references/notes/`.
  `tools/`: optional helpers (hwkit: checkers that measure his style, the schematic drafter, rules and placement;
  run from `tools/` with `python3 -m hwkit`).
- Branch `archive/toolkit-v0.1`: the earlier toolkit project with both pilots' full files and logs.
