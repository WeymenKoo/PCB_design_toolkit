---
name: hw-3-layout
description: Use to set up rules, place, route, stitch, silkscreen or audit a PCB in KiCad or Altium, including mixed-signal floorplans, impedance-controlled nets and staged approval with DRC after every stage.
---

# PCB layout

The user lays out advanced boards personally. The toolkit's job ends at **ready to route** for 4-layer
single-sided JLCPCB boards up to ~150 parts and USB 2.0 HS speeds: rules, placement, each block's local layout.
Routing is staged and approved; nothing is called fab-ready.

## Stages (each ends with a preview image, DRC counts and the user's approval)

1. **Rules.** Stackup, net classes by name pattern, impedance classes (outer layers only), fab floors (JLCPCB
   0.45/0.2 mm via, 0.09 mm track), isolation where needed. KiCad: `hwkit rules`. Mixed-signal stackup and
   grounding: `references/mixed-signal-pcb-layout.md`.
2. **Floorplan.** Only what a person decides: connectors on their edges (enclosure in mind), ICs, user controls,
   LEDs, holes. Everything else follows from connectivity.
3. **Placement with local layout.** Decoupling and other satellites at their host pin, shared pad facing it, a short
   track to the pin and a ground via to the plane; crystal at its pins; regulator loop tight. Test points on the
   declared side with net-name silkscreen. KiCad: `hwkit/place.py` via `hwkit build`; method and scoring:
   `references/kicad-autolayout.md`.
4. **Critical nets**, then the rest, in approved stages; template-copy hand-routed cells for repeated channels.
   → `references/kicad-staged-routing.md`.
5. **Ground stitching and return vias** without breaking DRC. → `references/kicad-ground-stitching.md`.
6. **Silkscreen** in the user's label style. → `references/kicad-silkscreen.md`.

## What "deliberate" means (the user's words, checked by `check-pcb`)

Aligned parts on a common grid; parallel traces at one pitch except diff pairs; 0/45/90° only (user's boards 100 %,
router output 95 % fails); few track widths (top three ≥ 90 % of segments); vias evenly spaced from neighbours; no
needless loops; one or two via sizes.

## Gates

| Gate | Tool | Limit |
|---|---|---|
| House and project rules | `python3 -m hwkit check-pcb board.kicad_pcb` | 0 REQ failures |
| KiCad DRC | `hwkit.place.drc()` (pcbnew API) or `kicad-cli pcb drc` (KiCad 8+) | 0 overlap/clearance/short/edge/width |
| Schematic parity | `kicad-cli pcb drc --schematic-parity` | 0 |
| Unconnected | DRC | reported as the routing stage's open count, never hidden |

Lessons from pilot 1 (seven routing passes): a pcbnew re-save between router steps hid 58 shorts behind "2
unconnected"; plane tools put 264 vias in SMD pads; a router iteration cap looked like a capacity limit. Gate on DRC
after every step, and fill zones only on a saved and reloaded board.

## KiCad

hwkit for rules, placement, checks; KiCadRoutingTools (MIT) for routing drafts; work on copies `*_auto_rN.kicad_pcb`;
never hand-type coordinates into `.kicad_pcb`; never overwrite the user's hand-edited board.

## Altium

Routing stays manual. altium-monkey reads PcbDoc (tracks, vias, pads, net classes, rules) for audits and can add
vias/tracks to a **copy** (stitching); the user reopens it in Altium and runs DRC before anything is believed.
Rules are delivered as a list to apply until rule writing is proven (roadmap U4).
## Old skill names

These five skills (plus hw-6-mech-cad) replace nineteen. If a reference file says "load skill X", open it here instead:
hw-design-flow, ltspice-package, hv-insulation → **hw-1-planning** · kicad-schematic-draft, kicad-schematic-relayout,
altium-schematic-relayout, altium-schematic-color-coding, schematic-review → **hw-2-schematic** ·
kicad-autolayout, kicad-staged-routing, mixed-signal-pcb-layout, kicad-ground-stitching, kicad-silkscreen →
**hw-3-layout** · bringup-plan → **hw-4-bringup** · reference-deck, pcb-layer-showcase, pcb-product-renders,
kicad-client-package → **hw-5-docs**. Each lives in that skill's `references/` under its old name.

## hwkit (the user's toolkit)

Repository: `github.com/WeymenKoo/PCB_design_toolkit` (AI-run; Claude maintains it). Clone it when the task touches
KiCad files. `python3 -m hwkit <command>`; read `CLAUDE.md` and `docs/ROADMAP.md` there first.

| Command | Does | Proven on |
|---|---|---|
| `build <board.py>` | blocks → schematic → rules → placement → every gate → `docs/report.md` | pilot 2 (CAN FD to USB) |
| `check-sch <root.kicad_sch>` | the user's schematic standard (`docs/STANDARD.md`) | 4 of the user's KiCad projects, LibreVNA |
| `check-pcb <board.kicad_pcb>` | layout house rules and per-project choices | user's FoC and heart boards |
| `rules <x.kicad_pro>` | net classes, colours, `.kicad_dru`, impedance table from `hwkit.toml` | pilot 2 |
| `init <folder>` | `hwkit.toml` with the user's defaults | |
| `profile <boards...>` | metrics table to compare boards | |

Per-project choices (test-point side and labels, assembly sides, value notation, active-low style, fab) live in
`hwkit.toml`; undeclared choices report INFO, never FAIL. Altium files are read through `altium-monkey`
(AGPL, optional; read is trusted, writes are not until Altium reopens the file).
