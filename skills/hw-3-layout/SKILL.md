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
   track to the pin and its own ground via to the plane (never shared with the IC or another cap; supply enters the
   cap pad first, then the pin; almanac 05 "Layout review findings"); crystal at its pins; regulator loop tight. Test points on the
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
## His notes: layout

His own notes, copied from his EE logbook. Open the one that answers the question in hand.

| Note | Quick answer |
|---|---|
| `references/notes/ipc-2221-trace-width.md` | IPC-2221 sets trace width from current and allowable temperature rise. Use a calculator; check whether the trace is internal or external. |
| `references/notes/ferrite-bead-placement.md` | A ferrite bead is a frequency-dependent resistor, not an inductor. Position on the cable does matter — put it where the noise is being coupled off. |
| `references/notes/capacitive-grounding-and-ac-coupling.md` | A capacitor between two grounds shorts them together at high frequency while keeping them DC-isolated. |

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
