# Claude skill set: milestone 1 (2026-12-03)

Five skills that replace the owner's nineteen hardware skills. Each skill holds the method in `SKILL.md` and the
old skills, unchanged, under `references/`. All five point at hwkit for the steps it automates.

| Skill | Covers | Replaces |
|---|---|---|
| `hw-1-planning` | requirements, napkin calcs, SPICE, parts, thermal, BoM, standards, isolation, stackup and impedance | hw-design-flow, ltspice-package, hv-insulation |
| `hw-2-schematic` | drawing from blocks, redrawing, tidying, colour-coding, review, netlist parity and standard gates | kicad-schematic-draft, kicad-schematic-relayout, altium-schematic-relayout, altium-schematic-color-coding, schematic-review |
| `hw-3-layout` | rules, floorplan, placement with local layout, staged routing, stitching, silkscreen, gates | kicad-autolayout, kicad-staged-routing, mixed-signal-pcb-layout, kicad-ground-stitching, kicad-silkscreen |
| `hw-4-bringup` | pre-power checks, staged tests with limits, measurement log, Rev N+1 findings | bringup-plan |
| `hw-5-docs` | design records and decks, README results, layer showcases, renders, client packages | reference-deck, pcb-layer-showcase, pcb-product-renders, kicad-client-package |

The owner's `fdm-mech-cad` is renamed `hw-6-mech-cad` (not kept in this repo; it is not PCB work).

Install: zip a folder (`zip -r hw-3-layout.skill hw-3-layout`) and add it in Claude's skill settings. Remove the
replaced skills afterwards, or both will compete for the same requests.
