---
name: hw-5-docs
description: Use to document or present a hardware design: design records and reference decks, schematic PDFs and README results, layout and layer showcases, photoreal renders, and client or reviewer packages. KiCad and Altium.
---

# Hardware documentation and presentation

Documentation is for future-you and for a reader without the CAD tool. Every claim cites its source; every result
says what was checked and what was not.

## Pick the output

| Need | Output | Method |
|---|---|---|
| Design record, decisions, literature notes, checklists, test records | reference deck (.pptx) or doc | `references/reference-deck.md` |
| Repo results | README with schematic PDF, layout preview, gate table | `hwkit build` writes the board folder's `docs/` (PDF, sheet PNGs, `layout_top.png`, `layout_bottom.png`, `report.md`, `bom.csv`) |
| Layout showcase from Gerbers | per-layer cards, composite, exploded stack | `references/pcb-layer-showcase.md` |
| Product images | Blender renders from STEP + Gerbers | `references/pcb-product-renders.md` |
| Send to a client or reviewer | zip that opens with every symbol, footprint, 3D model | `references/kicad-client-package.md` |

## Rules for any hardware document

1. **State the status honestly.** "Ready to route", "placed", "routed, DRC 0" — never "fab-ready" unless the user
   has signed it off.
2. **Gate table, not adjectives.** Each claim is a measured number with the tool that measured it.
3. **Sources split in two:** read this session (with section/table) and carried over or library-only ("not
   re-read"). The second list is the bring-up checklist's first page.
4. **Assumptions in one block** at the top, each one the user can overturn.
5. **What the toolkit learned:** every board's record ends with the rules or blocks it changed.
6. Look at every image before publishing (render the PDF pages; open the PNGs).

## KiCad

`kicad-cli sch export pdf`, `kicad-cli pcb export svg` → `rsvg-convert` (hwkit `preview.py`), STEP via
`kicad-cli pcb export step`. Client package checks run on KiCad 8+.

## Altium

Schematic PDF and Gerbers from the user's OutJob (Windows, Altium open). Showcases and renders work from the exported
Gerbers and STEP on any machine. altium-monkey can render SVG from SchDoc/PcbDoc for quick previews (font fallback
may overlap text; check before publishing).
## His notes: records and reviews

His own notes, copied from his EE logbook. Open the one that answers the question in hand.

| Note | Quick answer |
|---|---|
| `references/notes/change-log-discipline.md` | Every change is a row. Open until implemented and verified, then Closed — never delete a change that wasn't implemented. |
| `references/notes/weekly-project-meeting-structure.md` | Split meetings by time horizon, not by topic. Track everything on one sheet with a fixed status vocabulary. |

Design review against a change log: `../hw-2-schematic/references/notes/pcb-design-review-checklist.md`.

## Old skill names

These skills (hw-1 to hw-8) replace nineteen older ones. If a reference file says "load skill X", open it here instead:
hw-design-flow, ltspice-package, hv-insulation → **hw-1-planning** · kicad-schematic-draft, kicad-schematic-relayout,
altium-schematic-relayout, altium-schematic-color-coding, schematic-review → **hw-2-schematic** ·
kicad-autolayout, kicad-staged-routing, mixed-signal-pcb-layout, kicad-ground-stitching, kicad-silkscreen →
**hw-3-layout** · bringup-plan → **hw-4-bringup** · reference-deck, pcb-layer-showcase, pcb-product-renders,
kicad-client-package → **hw-5-docs**. Each lives in that skill's `references/` under its old name.

## The almanac (read first, update last)

`github.com/WeymenKoo/PCB_design_toolkit` is the user's PCB almanac. Before work: `CLAUDE.md`, then
`almanac/00`-`03` (profile, likes, **dislikes**) and the file for this stage. Never produce anything listed in
`almanac/03_dislikes.md` without asking. When the user states a preference, rejects an output or finishes a board,
record it in the almanac as `CLAUDE.md` describes and merge by pull request.

## hwkit (optional helpers in the almanac's `tools/`)

Run from `tools/` with `python3 -m hwkit <command>`.

| Command | Does |
|---|---|
| `check-sch <root.kicad_sch>` | schematic against the user's standard (`almanac/04`) |
| `check-pcb <board.kicad_pcb>` | layout house rules and per-project choices (`almanac/05`) |
| `profile <boards...>` | measure a finished board for the almanac |
| `rules <x.kicad_pro>` | net classes, colours, `.kicad_dru`, impedance table from `hwkit.toml` |
| `init <folder>` | `hwkit.toml` with the user's defaults |
| `build <board.py>` | blocks → schematic → rules → placement → gates (example: `examples/can_usb_adapter/`) |

Per-project choices (test-point side and labels, assembly sides, notation, fab) live in the project's `hwkit.toml`;
undeclared choices report INFO, never FAIL. Altium files are read through `altium-monkey` (AGPL, optional; reads are
trusted, writes are not until Altium reopens the file).
