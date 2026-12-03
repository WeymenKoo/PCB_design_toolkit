<!-- Merged from the standalone skill "kicad-staged-routing" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad staged routing

The user routes the hot loops and templates by hand; Claude routes the rest in stages, one gate per stage. Load `mixed-signal-pcb-layout` (rules) and `hv-insulation` when nets are >50 V apart.

## Before stage 1
1. Copy the live board to a work folder with the .kicad_pro, .kicad_dru and all .kicad_sch (kicad-cli names its output folder after the board file, so keep the name STIM_Rev1.kicad_pcb style).
2. Diff the live board against the last version Claude wrote (segments, vias, footprint poses): list what the user routed or moved by hand. Never overwrite it. Where the user re-did one of Claude's routes, read how (see "Learn from the touch-up").
3. DRC with schematic parity and refilled zones. Group `unconnected_items` by net (collapse per-channel nets) and list them.
4. Write the stage plan (table: stage, nets, rule of thumb) to the project's Report folder.

## Stage order (mixed-signal)
0. Copy hand-routed templates to their twins (cells, channels): match parts by footprint and offset from the anchor, map nets by pad correspondence, copy segments, vias and zones (with fills) inside the source cell region.
1. Ground returns: a via at every ground pad, at the pad, same side as the part.
2. Local critical analog: references, REFCAP/REGCAP, regulator FB/NR, sense nodes. Shortest loops.
3. Power distribution: trunks per rail, decap at each load, widths from current.
4. Digital buses: inside the digital zone only.
5. Long analog: bused over solid ground, away from digital.
6. HV distribution under the HV rules.
7. Leftovers, stitching, mixed-signal audit.

## Each stage
- Build on the work copy by script (geometry computed, never typed by hand).
- DRC with parity and --refill-zones. The stage is not done until it adds zero shorts, clearance or parity errors, and its unconnected count dropped by the expected amount.
- Preview: render F.Cu/B.Cu/silk (kicad-cli svg, page-size-mode 2) composited to PNG, cropped to the stage area. Send it with a 3-line summary (what, DRC delta, anything the user must decide).
- Wait for approval. On approval: KiCad closed (no .lck), live file unchanged since it was copied, backup to `_backup_<date>/before_<stage>`, write, DRC on the live file, CHANGELOG entry.
- If the user edited the board between stages, re-diff and rebuild the stage on their version.

## Route style (from the user's touch-ups of Claude's routes)
Apply these before the preview. They are what the user changed every time.
- Fewest vias. A net that already has a via (header hop, lane entry) branches from that via; do not add a second via on the same lane for a second load. If a load can be reached on the layer the lane via already lands on, do that.
- Enter a pad straight along its axis. Put the 45 degree bend at least one pad length away; never run a diagonal into a pad. End pins of a row may be entered from the side.
- Fine-pitch ICs (TSSOP, QFN): escape inward under the package, between the pin rows, when the outside is occupied by decoupling or reference caps. Do not fan out around the caps.
- Layer change by one diagonal to the via, not row + chamfer + stub.
- Spacing: when there is room use about 1 mm between parallel new tracks and between a track and a foreign via, not the rule minimum. Anything under 1.25 x the rule goes in the summary as a weak spot.
- A via sits on a track vertex or end, on the 0.25 mm grid, not mid-segment.
- If a route only fits at the rule minimum, propose moving the small part in the way (0.25-0.5 mm; R, C, a ground via) instead of squeezing. The user did this themselves (R42, C149).
- Short stubs into IC pads take the signal width (0.2 mm), not the power width left over from an earlier net.
- Tracks straight, 45 degree corners, ends on pad / via centres.
- Parallel bus lanes on a 0.75 mm pitch (0.2 mm tracks), not 0.5 mm. The 45 degree turn into a lane is one long diagonal from the source; no short jog before it.
- Diagonal first, then straight into the pad: a track arriving at a pad turns once, at least ~1 mm out, and runs straight from there (ISO_CS_DAC, ISO_MISO at the isolator).

## New or changed part: check the neighbourhood first
A fan-out template from the old part does not transfer. Before scripting:
1. Dump pads, tracks and vias within 3 mm of the new part's pins on every layer.
2. Scan the template against that; if more than one net fails, redesign the escape per pin instead of tuning offsets.
3. After a schematic change, find stale copper: tracks whose net no longer matches the pad they land on (they show up as `shorting_items` and `solder_mask_bridge` in the baseline DRC), and pins whose net moved to another part. List them. Stale copper is proposed for removal and deleted only on a yes.

## Replicating a channel again (after the board is routed)
Order matters: remove the previous stitching vias > replicate > continuity repair > footprint fixes > refill zones > stitch (see `kicad-ground-stitching`).
- Replicate only nets that stay inside the channel band. Leave alone every per-channel net that leaves it: monitor / sense lines to the ADC, DAC command lines, enable buses. Copying them puts channel 1's long run into the other channels (seen: 23 crossings, 5 shorts).
- Run DRC on the user's board first and on the result; the replicate must add nothing. Also run an own same-layer crossing check on every routed layer: kicad-cli has missed crossings.
- Replication exposes overlapping duplicates (a track lying completely on another of the same net, layer, width) as `track_dangling`. Remove only those.

## Thermal pads
Thermal vias go into the footprint as through-hole pads with the exposed pad's number, on the gap lines between the paste windows, not as board vias. Link same-net pins into the exposed pad with signal-width (0.2 mm) tracks: a short straight stub out of the pin, then a 45 degree into the pad edge; adjacent same-net pins pair up into one V rather than separate straight bars. Put the pin's own ground via on the outside of the row it belongs to. Skip a pin where the link would break clearance to its neighbour and say so. Tell the user the library footprint is unchanged, so "update footprint from library" removes the vias.

## Working mechanics (remote shell with a time limit per call)
- A 40 MB board takes 20-30 s to parse. Parse once into a geometry pickle (pads, segments, vias); plan and gap-check against the pickle; open the board once to apply.
- One load per shell call when the limit is about 3 minutes. Read-only calls may be re-run after a timeout; writes may not.
- After any script save, run DRC with `--refill-zones --save-board` on the work copy so the file is normalised and zones are current, then copy that exact file to the live folder and `cmp` it.
- Scripts used go into the project `tools/` folder and the CHANGELOG entry names them in run order.
- A project lock (`.kicad_pro.lck`) with no board lock is acceptable for a board write; tell the user to reopen the board from disk.

## Learn from the touch-up
After each stage the user cleans up. At the next request, diff their save against what Claude wrote and, for every route of Claude's they changed, note the pattern (via removed, entry direction, part nudged, spacing widened). Apply it in the next stage and, when a pattern repeats, propose it as an edit to this skill.

## Never
- Route across the isolation barrier or a plane split.
- Delete or reshape copper the user drew. Exception: stale copper after a net change, and only after the user says yes.
- Skip the gate, or merge two stages without asking. If the user says to go ahead without a preview, still back up, DRC and write the CHANGELOG, and say in the report that no preview was sent.
