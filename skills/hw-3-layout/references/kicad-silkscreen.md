<!-- Merged from the standalone skill "kicad-silkscreen" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad silkscreen

Part of the board hand-off after routing (`kicad-staged-routing`). Positions are computed by script and checked by KiCad DRC; nothing is nudged by eye.

Project tools (board `tools/` folder): `silkgeo.py` (board > placement model), `silk_conflicts.py`, `silk_place.py` (search > moves.json), `silkapply.py in out moves.json [face] [bold 0/1] [min size]` (writes fonts + positions), `font_stroke.py font.ttf size chars` (stroke width from the font file), `comp.py` (composite KiCad svg layers to PNG).

## The user's label style (learned from their DAC U8 and ADC1 U15)
- A row of identical parts (decoupling caps side by side) gets its labels in a parallel row outside the cluster, each label on its own part's axis, same rotation: vertical (90) for parts whose pads stack vertically.
- A row can also continue sideways: labels in line with the parts, to the right of the last one (C71 / C69 / C66).
- A stack of parts in a column gets one aligned column of labels on one side, justified towards the parts (TP43-47 right-aligned to the left of the pads; R48-R51 left-aligned to the right).
- One-off parts: label on the side with room, centred on the part's axis; a part below a cluster gets a horizontal label under it (C55, C70).
- IC reference at a package corner or along a long side, outside the pads.
- A twin cluster (same parts at the same offsets, e.g. a second ADC) copies the user's offsets from the original.
- Repeated channels: one solution, legal in every channel.
- Text never on a pad / mask opening, other silk or another label; avoid other parts' courtyards; >= 0.5 mm inside the edge.

## Procedure
1. Diff the live board against the last version Claude wrote; keep every label the user placed unless it now overlaps.
2. Model (`silkgeo.py`): every silk text with its real box. TrueType box: advance = 0.84 x size per character (font advance / em x KiCad's 1.4 outline compensation), height ~1.1 x size; resolve `${FIELD}` text from the footprint's properties; mask openings only for pads with a mask layer (thermal-via pads have none); silk graphics buffered by their stroke; courtyards.
3. Conflicts (`silk_conflicts.py`): hard = pad / silk / text / edge; soft = another part's courtyard. Move hard ones; move soft ones only if a clear spot exists.
4. Place (`silk_place.py`): twins first, then stacks / rows as a group, then singles (candidates on the four sides along the part axis, distance and slide penalties, alignment bonus with nearby labels).
5. Apply on a work copy, DRC with `--refill-zones --save-board`: silk_overlap and silk_over_copper must be 0. Export svg (`--mode-multi --page-size-mode 2`, board origin is the bbox corner) and look at every moved cluster.
6. Back up, write, CHANGELOG with the list of moved labels.

## Fonts
- Change every silk text including hidden fields, so a field turned on later matches.
- Check the stroke against the fab minimum (JLCPCB silk 0.15 mm) from the font file, not from KiCad's `text_thickness` check: in KiCad 10.0.6 that check flagged the same 199 texts for JetBrains Mono Bold, ExtraBold and a substituted font, at 0.8, 0.9 and 2.5 mm, so it does not measure the font.
- JetBrains Mono at 0.8 mm: Bold stems 0.141 mm (below 0.15), Bold at 0.9 mm 0.159 mm, ExtraBold at 0.8 mm 0.168 mm. Say this and let the user pick; do not change the size or the DRC severity on your own.
- A face that fontconfig cannot find is silently substituted (kicad-cli log: "Font ... not found; substituting"). Check the log.

## Never
- Move a label the user placed that has no conflict.
- Leave a label where it reads as belonging to a different part.
- Hide a designator to solve an overlap without asking.
