# Skills

Each skill holds the method in `SKILL.md`, the older skills it replaced under `references/`, and Weymen's own notes
from his EE logbook under `references/notes/`.

| Skill | Covers | Replaces (kept inside as `references/`) |
|---|---|---|
| `hw-1-planning` | requirements, napkin calcs, SPICE, parts, thermal, BoM, standards, isolation, stackup | hw-design-flow, ltspice-package, hv-insulation |
| `hw-2-schematic` | drawing, redrawing, tidying, colour-coding, review, netlist and standard gates | kicad-schematic-draft, kicad-schematic-relayout, altium-schematic-relayout, altium-schematic-color-coding, schematic-review |
| `hw-3-layout` | rules, floorplan, placement, staged routing, stitching, silkscreen | kicad-autolayout, kicad-staged-routing, mixed-signal-pcb-layout, kicad-ground-stitching, kicad-silkscreen |
| `hw-4-bringup` | pre-power checks, staged tests with limits, log, findings | bringup-plan |
| `hw-5-docs` | design records, README results, showcases, renders, client packages | reference-deck, pcb-layer-showcase, pcb-product-renders, kicad-client-package |
| `hw-6-mech-cad` | 3D-printed parts and enclosures in build123d | fdm-mech-cad |
| `hw-7-fab-order` | Gerbers, BoM, pick-and-place, JLCPCB and DigiKey ordering | new: his How To Altium guide, Outjob and supplier notes |
| `hw-8-harness` | board connectors, harnesses, crimping, CAN pigtails | new: his connector procedures |

Install a skill: `zip -r hw-3-layout.skill hw-3-layout`, then add it in Claude. When a SKILL.md changes here, re-add it.
