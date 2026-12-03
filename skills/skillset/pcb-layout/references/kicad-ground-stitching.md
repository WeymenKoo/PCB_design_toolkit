<!-- Merged from the standalone skill "kicad-ground-stitching" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad ground stitching

Last step of `kicad-staged-routing` (stage 7), and re-run after any routing change. Transfer vias come first: a signal that changes reference plane needs a ground via next to its own via. Stitching fills what is left.

Project tools (in the board's `tools/` folder): `geo.py` (board > geo.pkl), `stitch.py DT DS PULL EDGE` (> stitch.json), `gapcheck.py` (exact check), `stitch_apply.py in out stitch.json`, `unstitch.py in out old_stitch.json`. If they are missing, rebuild them from the method below.

## Requirements (ask once, then keep)
- PULL: clearance from a new via to any other-net copper. This user: 0.5 mm.
- EDGE: copper to board edge. This user: 1.0 mm.
- HV on outer layers: rule + 20 % (1.2 mm here); inner layers PULL.
- DT: a transfer via within 2 mm of the signal via, else 3 mm. DS: stitching target 7.5 mm.

## Method
1. Rasterise at 0.05 mm, per copper layer, everything that is not ground: tracks, vias, pads of any net, zone fills of other nets, the isolation barrier, mounting-hole and footprint keepouts, courtyards (clipped to the board), the board edge (border pixels count as outside). Two classes: HV and the rest.
2. Distance transform per layer and class. B(x,y) = minimum over all layers of (distance - required clearance). A through via of radius r is legal where B - r >= 0.1 mm. A local maximum of B is equidistant from foreign copper across layers.
3. The via must land inside its own ground plane on both plane layers: never in a plane void (pump void), never in the barrier. Each ground net only on its own side.
4. Order:
   a. Ground test points (they are large vias): 1.7 mm pads on the 0.25 mm grid, chosen to minimise the worst distance from a signal test point to a ground test point.
   b. Transfer vias: list every via whose two connected layers have different reference planes; greedy set cover, most demands per via first, then the most centred site.
   c. Stitching: farthest-point fill until no legal plane point is further than DS from a ground via.
5. Repeated channels: fold the channels on top of each other (pitch offset) and solve once, so the sites are identical in every channel.
6. Verify with exact geometry (not the raster, which is off by up to 0.08 mm): minimum gap to any other-net track / via / pad and to the edge. Then DRC with parity and refilled zones: zero new errors.

## Redo on a board that was stitched before
1. Remove the previous run's vias by position and net from its saved json (`unstitch.py`). Vias the user deleted or moved stay as the user left them.
2. Do replication and footprint changes first, refill zones, then run the search.
3. To re-place ground test points, mark them as parked in geo.pkl (position off-board, their pads and courtyards dropped from the obstacles). This overrides positions the user set by hand: say so in the report, or leave those out if the user only asked for vias.
4. Save the new json in `tools/` with the date; it is the removal list for the next redo.

## Run it where numpy / scipy exist
The search needs numpy, scipy and Pillow. If the board's machine lacks them, copy the board and .kicad_pro to a machine that has them, run geo + stitch + gapcheck there (about 20 s), bring only stitch.json back and apply it on the board's machine.

## Report
- Counts: transfer (signal / power), stitching per ground net, test point positions.
- Exact minimum gap to other copper and to the edge; plane coverage before and after (median, 95 %, worst distance to a ground via).
- The signal vias with no legal site within 3 mm, with coordinates. These need the user to move copper; do not squeeze a via in.
- New silk warnings from moved test points.

## Never
- Place a via that needs a clearance below PULL, in a plane void, or across the barrier.
- Count solder mask or a zone fill as ground continuity: check that DRC reports 0 unconnected and no isolated copper after the refill.
