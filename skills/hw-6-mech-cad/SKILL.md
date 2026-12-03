---
name: hw-6-mech-cad
description: "Design 3D-printed mechanical parts/assemblies in build123d for a Bambu-class FDM printer: interfaces-first, print-orientation rules, and a deterministic printability + interference gate before hand-off."
---

# FDM mechanical CAD (build123d, 0.4 mm nozzle, PETG/PLA)

Full skill with scripts and references lives in the project: `Dyno_Benchtop/dyno/skills/fdm-mech-cad/`
(`scripts/dfm_check.py`, `scripts/snapshot.py`, `scripts/selftest.py`, `references/*.md`). Copy that folder into a
new project before starting; this card is the workflow and the hard rules.

## Workflow (steps 5 and 6 are never skipped)
1. **Interfaces before geometry.** Every dimension of a bought part (bearing, motor, rail, board, cell) gets a
   source: datasheet+page, drawing, measurement, or `UNVERIFIED_` + guess. Never from memory. All numbers in one
   `params.py`; a literal in any other module is a bug. Swappable hardware goes in dicts keyed by name.
2. **Print orientation decides the part.** Z-up before drawing: bores vertical, loads along layers, bed face flat,
   nothing in the bed face but shallow engraving. Model in print orientation; place with `Plane(...).location`.
3. **Write the part** as one function returning one `Part`, using the helper patterns (crush-rib seat, tapered
   nut pocket, teardrop hole, elephant-foot chamfer, lead-in, labels+fuse). **Write every bolted joint as a
   `joint(name, size, qty, web, target)` entry in the same module** (targets: `tnut`, `plate`, `('nut', t)`,
   `('pocket', a, b, max_tip)`); the BOM is the sum and the build fails when no standard length fits.
4. **Export** STL (tol 0.03) + STEP side by side. One valid solid per file.
5. **Gate**: `python scripts/dfm_check.py out/*.stl --json out/dfm_report.json`. Bodies==1, watertight, bed fit,
   flat ceilings > 10 mm, overhang > 45°, walls < 1.2, material around every hole, assembly interference. Exit 1 =
   don't hand off. Waive only with `--waive part:check:reason`, never by loosening a threshold. After editing the
   gate, run `scripts/selftest.py` (plants 5 faults; must print SELFTEST PASS).
6. **Snapshot and look** (`scripts/snapshot.py`). Numbers pass with a pocket on the wrong face; a picture doesn't.
7. **Fix the source, never the STL.** Re-run 4–6.
8. **Hand-off report**: process+material, each interface with source, what is UNVERIFIED, waivers and why, what
   the snapshot showed, print batches with gates, slicer settings line, torque into printed parts.

## What the gate cannot see — check by hand before hand-off
1. **Head access**: a straight key path from a free face for every screw (a hole can be fully inside a body and still pass).
2. **Nut insertion**: every captive pocket opens to a face.
3. **Bolt reach**: head web + stack vs nut position / slot depth. Rules that worked: T-nut bolt tip = part bottom + slot
   depth (6, measure it); M3 into a 10 mm plate with a 3.4 mm bed-entry pocket needs head web = L − plate + 0.5 (6.5 for M3x16).
4. **Shared hole lines**: two parts bolting to one plate along the same rail line.
5. **Self-tap pilots**: Ø − 0.4P in PETG (2.3 for M2.5, 2.8 for M3), never the steel drill chart.
6. **Torque through friction**: a grub in a printed thread holds nothing; D-flats, keys or steel clamps.
7. **Heat**: printed part touching a motor can → measured limit (PETG ~60 °C).
8. **Reference solids must have the real shape** (a D-shaft, not a cylinder) or the interference check lies.

## Hard rules
- Bridges ≤ 10 mm; overhangs ≤ 45°; horizontal-in-print holes get a teardrop roof.
- Screw-hole wall ≥ max(1.6 mm, 0.5·Ø); bolts in ears (`r_bore + 3 + r_hole`), never through a bore/ring wall;
  bore walls ≥ 3 mm; a counterbore counts as the hole, including its distance to the part's end faces.
- Press fits = crush ribs (seat OD+0.5, six 1.2 mm ribs 0.35 proud, 0.6 lead-in), never a nominal bore.
- Clearance holes = nominal + 0.15 + fit; slip bores +0.2; register boss = bore − 0.35.
- Captive nuts: hex AF +0.3 tapering to +0.1 (top entry), +0.5 → +0.2 (bed entry); flats toward thin walls.
- Elephant-foot chamfer 0.4 on every bed edge; 4 mm plate corner radii; cross-span holes slotted ±0.8 on one side
  of long plates (shrinkage).
- Walls ≥ 1.2 (3 lines); gussets ≥ 3; labels ≥ 5 mm font, 0.6 emboss on a free face, engrave mirrored 0.4 when both
  faces mate. Lead-in cones on a bed face must widen toward the bed (an inverted one is a 0.6 mm ceiling).
- Base plates bolted to 2020 with counterbored M5: 10 mm thick (8 leaves a 2.5 mm web under the head and the bolt bottoms in the slot).
- Fasteners: M5 SHCS + T-nut on 2020; M3 SHCS + captive nut printed-to-printed; inserts or nuts, never printed
  threads; set screws only on your own shafts, clamps on borrowed motors. Torque into PETG: M5 1.2 N·m, M3 0.5 N·m.
- Prefer no joint: a lever or arm that can be printed integral with its hub in the same plate is stiffer and removes a joint to get wrong.
- Assembly: reference solids for every bought part; every pair intersect-tested; zero overlap.

## Slicer line to hand over (Bambu Studio)
PETG · 0.2 mm · 3 walls (4 on clamps/uprights) · 20 % gyroid (30 % clamps) · 5 top/bottom · no supports · brim on
plates > 150 mm · elephant-foot comp 0.15 · XY hole comp 0 (design carries +0.15) · shrinkage 0.3 %.

## Provenance
Composite of K-Dense lab-hardware-cad (MIT), cad-khana claude-cad-skills (Apache-2.0), pthompson cad-skills (MIT-0),
wilsonwaters 3d-print-designer (MIT), each security-reviewed at a pinned commit; ideas only, no verbatim code.
Gate, helpers and numbers are original. Details in the project's `references/PROVENANCE.md`.