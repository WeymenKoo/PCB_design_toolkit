# Layout and routing

## Rules he stated
- `[stated]` Deliberate look: aligned parts, one common pitch for parallel traces (pairs excepted), evenly spaced
  vias, no needless loops. 0/45/90 degrees.
- `[stated]` 0402 minimum, rework-friendly spacing, single-sided assembly where possible, LEDs on every board,
  enclosure in mind, test points on the declared side labelled with the net name.
- `[stated]` Preview before routing; approve in stages: placement, critical nets, rest. DRC after every stage,
  counts reported honestly. Never call a board fab-ready.
- `[stated]` Mixed-signal references he chose: ThunderScope, LibreVNA. One GND net, solid ground next to every
  signal layer, power islands, ~85 % ground stitching, net classes by name pattern.

- `[stated 2026-12-10]` **Curved traces are welcome on a show side** (Glowstick V4 top, seen through a diffuser): "make it
  look nice, or even use curved traces. Remember, no acute angle, no sharp points". Every joint tangent or at most
  45 degrees; a 90 degree tee is allowed. One repeated pattern (same S-bend, same radii) reads as designed.
- `[stated 2026-12-10]` On Glowstick V4 he asked for the LED chain, the LED power and USB to be routed for him after
  doing part of the routing himself. The request is per board and per net group (see 03_dislikes: no script routing
  unless asked).

- `[stated 2026-12-10]` **Vias and track bends on a 0.25 mm grid**; neighbouring vias in line horizontally, vertically
  or at 45 degrees ("align the via to a 0.25mm grid", "make sure the traces and bends are all on the 0.25mm grid").
- `[stated 2026-12-10]` Crossings on a 4-layer board: borrow inner layer 2 for short hops ("we can maybe borrow layer 2");
  0R resistors as jumpers are his fallback. Keep the plane next to an impedance-controlled pair unbroken.
- `[stated 2026-12-10]` **Routing order comes from net priority**: identify the priority first, then route in that order
  ("Identify their priority first, that dictates the routing order"). A picture of the plan before copper is welcome.
- `[stated 2026-12-10]` **MCU GPIOs may be reassigned to suit the layout** ("For GPIO feel free to reassign"), within the
  chip's rules; he asked for the claim "I2C works on any pin" to be checked against the vendor's documents first.
- `[stated 2026-12-11]` **Every decoupling cap gets its own GND via at its GND pad.** Never share a via between a cap and
  its IC, or between two caps. Power flows into the cap pad first, then on to the device pin, so high-frequency noise
  shunts through the cap to its own via.
- `[stated 2026-12-10]` +3V3 as a pour on the bottom, done last, is his preferred idea; model the fill before relying on it
  (on Glowstick V4 the signal tracks cut it into about 70 pieces, so it was routed as tracks).

- `[stated 2026-12-10]` **Pad entry (overrides the grid)**: the only valid entries are square to a pad edge and on the pad's
  centre line, or at 45 degrees through one of its corners. A via or a test point is met on its centre. No bend, stub
  or kink inside a pad. The run into the pad may be off the grid. Reasons he gave: clean teardrops, and "mechanical
  dfma. Any acute or sharp corner is a place for thermal stress from currrent, and delaminations".
- `[stated 2026-12-10]` **Straight beats grid**: "avoid little kins like that, if a trace can be straight, striaghtened it".
  Two pads on one line get one straight track, centre to centre; place a part so its pad lines up with the pin it serves.
- `[stated 2026-12-10]` **Courtyards must not overlap** ("violates courtyard overlay"): check every part move
  (Glow_Stick `hardware/V4/tools/courtyard_check.py`; to be moved into `hwkit check-pcb`).
- `[stated 2026-12-10]` **Parallel tracks about equally spaced** ("Make sure all traces are about equally spaced").
- `[stated 2026-12-10]` **Ground on a signal layer by pour, not by stubs**: ground vias at valid, grid-aligned positions,
  transfer vias beside signal layer changes, and a ground pour on that layer joins vias and pads ("use a bottom layer
  ground pour to connect all the vias to the pads"). Place the vias after the signal routing is clean.
- `[measured 2026-12-10, his touch-up of Glowstick V4]` He kept the router's topology and redrew the geometry: battery
  tracks widened to 0.8 mm as single diagonals, two rows of four ground vias at the battery ground pad, his own ground
  vias tight against the pad they serve. Many of his hand-edited points were off the 0.25 mm grid; he then asked for a sweep onto
  the grid.
- `[stated 2026-12-10]` **His routing grid is 0.25 mm**, for tracks and vias. Off-grid points in his own edits are a side
  effect of straightening lines in KiCad, not a second grid: snap them back, do not copy them.

- `[stated 2026-12-10]` **Ground vias carry current, so each ground pad and each capacitor gets its own via**; a pad that
  returns the whole supply current (battery ground) gets several. Place a first set, then redo them once the tracks are
  locked in. (This refines the pour rule above: the pour joins pad and via, the via count follows the current.)
- `[stated 2026-12-10]` **Plane pull-back on a low-voltage board: 0.3 mm is enough** (layer-2 ground zone clearance to the
  tracks routed in that layer on Glowstick V4; the template default was 0.5 mm).
- `[stated 2026-12-10]` **The board edge may locate the board in its enclosure: keep tracks 0.5 to 1 mm away from it.**
  Battery connections are the exception (slack for the cell leads). Glowstick V4: rule at 0.5 mm in `.kicad_dru`.
- `[stated 2026-12-10]` Test points are "the least of our worry": move them freely to make room for parts and tracks.

- `[stated 2026-12-10]` **Vias 0.3 mm drill / 0.6 mm pad, tented.** Zones keep 0.3 mm from other nets' tracks, vias and
  pads; copper keeps 0.5 mm from the board edge. Sized for 1 A per via.
- `[stated 2026-12-10]` **Order after placement: ground vias first**, for the top-side parts (LEDs) and the bottom parts,
  before any routing. Glowstick/SoloMob V5: radial LED pattern, every LED's ground via pointing the same way in its own frame.
- `[stated 2026-12-10]` Floor-plan by current: power distribution first, with room to spare when the part count allows
  ("we have space now ... use them generously"). Project choice on SoloMob V5: layer 2 free for signals, layer 3 solid ground.
- `[stated 2026-12-10]` Put a digital microphone next to the MCU pins it uses, on a side without a button.

- `[stated 2026-12-10]` **Manufacturable outline: a plain rectangle for V-cut panels**, no notches or fillets ("mass produced
  consumer parts are just rectangle Vcut"). Fixtures are corner holes (3.4 mm, for nylon screws or printed pegs), not edge
  features; the enclosure adapts with ribs. A connector that must stand proud of the edge gets that one edge milled
  (SoloMob V5: USB-C 1.3 mm proud). Board size is set by the cell, not by the enclosure.
- `[stated 2026-12-10]` Silkscreen, when asked for "the most basic": plain 1 mm designators only.

- `[stated 2026-12-10]` **Big rule: every trace is drawn as one continuous chain.** Track ends meet exactly at shared points
  (another track end, a via centre, a pad centre); a branch starts at a vertex of the track it joins; nothing is joined
  only because copper overlaps. No joint sharper than 90 degrees. Reason: "it makes debugging and editing pcb
  difficult, I cant just U and select the whole trace". Check after every scripted edit
  (Glow_Stick `hardware/V4/tools/continuity_check.py`; to be moved into `hwkit check-pcb`).

## How his own boards measure `[measured 2026-12-03, tools/hwkit profile]`

| metric | FoC Motor Controller.kicad_pcb | PCB_Heart.kicad_pcb | MPD_auto_r7.kicad_pcb |
|---|---|---|---|
| layers | 6 | 4 | 4 |
| size_mm | (70.0, 70.0) | (59.6, 52.9) | (126.0, 54.0) |
| parts | 212 | 64 | 220 |
| smallest_passive | 0402 | 0402 | 0402 |
| passive_sizes | {'0402': 54, '0805': 29, '0603': 21, '1210': 12, '2512': 3} | {'0603': 12, '0805': 6, '0402': 4} | {'0402': 92, '0603': 12, '0805': 10} |
| handsolder_share | 0.32 | 1.0 | 0.0 |
| bottom_parts | 33 | 9 | 0 |
| testpoints | 38 | 12 | 34 |
| testpoints_bottom | 0 | 10 | 34 |
| testpoints_labelled | 0 | 0 | 34 |
| via_sizes | {'0.55/0.25': 344} | {'0.6/0.3': 86} | {'0.45/0.2': 489} |
| signal_width | 0.2 | 0.2 | 0.15 |
| top3_width_share | 0.96 | 0.97 | 0.98 |
| angle_45_90_share | 1.0 | 1.0 | 0.953 |

(Third column is pilot 1, generated, for contrast.)

Read-out:
- His routing is **100 % on 0/45/90** with **96-97 % of segments on three widths**; signal 0.2 mm, power 0.3-1.0 mm.
  Router output (95 % on 45/90) is the visible "machine" tell.
- One via size per board (0.55/0.25 on PCBWay boards, 0.6/0.3 on the heart).
- His boards do put parts on the bottom (FoC 33, heart 9) and test points on top (FoC) without net labels: these
  are project choices, see `03_dislikes.md`.

## Layout checks `[tools/hwkit check-pcb]`

| Id | Level | Rule |
|---|---|---|
| `min-passive` | REQ | Passives 0402 or larger |
| `via-fab`, `track-fab` | REQ | At or above the fab floor (JLCPCB 0.45/0.2 via, 0.09 track) |
| `tp-side`, `tp-labelled`, `assembly` | project choice | As declared in `hwkit.toml` |
| `leds` | REC | At least power + status |
| `via-set` | REC | One or two via sizes |
| `width-set` | REC | Top three widths ≥ 90 % of segments |
| `angles` | REC | ≥ 99 % of segments on 0/45/90 |

## Placement and routing order that worked `[learned 2026-12-03]`
- Placement: connectors on edges and ICs from a floorplan a person decides; decoupling, crystal network and series
  terminations next to their pin; pull-ups, LED resistors and test points at the far end of the net.
- Routing: IC fan-out stubs → plane vias → signals → cleanup. Reserve fine-pitch exits before anything else.
- Choose the routing grid from the finest pad pitch. Fill zones only on a saved, reloaded board.

## Before routing any connector `[learned 2026-12-11]`
- **Look at earlier revisions first.** `git log --oneline -- <board>` and open how the same connector was routed
  before (Glow_Stick: A10 at `e3d7e4c`, single-layer USB-C at `957161d`). Match it unless there is a stated reason not to.
- **USB-C 16-pin breakout (HRO TYPE-C-31-M-12 and similar), no vias.** The data pins interleave: B6 D+, A7 D-, A6 D+,
  B7 D-. Join one pair on the board side of the pad row (D+: A6 to B6). Loop the other pair under the connector body,
  just past the pad ends (D-: A7 down, across, up into B7). Both pairs then stay on one layer. A layer hop at the
  connector is a review finding, not a fix.

## Layout review findings (check every board; each hit is a finding, not a style note)
- A decoupling cap without its own GND via at its GND pad, or a via shared with its IC or another cap.
- Supply reaching the device pin before the cap pad (the track must go source → cap pad → pin).
- A layer hop at a connector that an earlier revision routed on one layer (USB-C: see "Before routing any connector").
