# Lessons for the toolkit

What the pilot showed about automating PCB design. Each item says what happened and what the
toolkit should do about it.

## Process

1. **Requirements first, from the owner.** The best design changes came from short multiple-choice
   questions (target families, connectors, pack voltage, DB9). Toolkit: a requirements questionnaire
   per project type, answers stored as a spec file.
2. **Staged approval works.** Owner wanted a placement preview before routing and caught misalignment
   by marking up a PNG. Toolkit: annotated preview render (domains, gaps, connector labels) at every
   stage; accept markup images as input.
3. **Report state honestly.** "Not fab-ready" with DRC counts kept trust when routing fell short.
4. **Firmware risk drives hardware.** Choosing two MCUs with existing open firmware beat one MCU with
   unwritten firmware. Toolkit: block library entries should carry "firmware available: yes/no/patch".

## Schematic

5. **Single source of truth works.** `gen/design.py` (parts + pin->net maps) generates schematic, PCB
   netlist and BoM. Verification: export KiCad's own netlist and diff with the database
   (`check_net.py`). Zero diffs every time after a 4-decimal coordinate fix.
6. **Pinouts from memory are wrong.** ISO1042 pin 11 was remembered as NC; it is VCC2. Toolkit: each
   block records which pins were checked against which PDF page.
7. **Global-label-per-pin schematics are correct but unreadable.** Owner accepted it for the pilot.
   Toolkit: a drafting pass (kicad-schematic-draft skill) is a separate stage.
8. **Symbol resolution by pin name then number**, with assertions for unassigned and unknown pins,
   caught every typo in `design.py` before KiCad saw it.

## Placement

9. **Anchors by rule, satellites by search.** Connectors, isolators, transformers and MCUs placed from
   explicit rules; passives by a ring search towards their nets with domain containment and courtyard
   inflation (0.25 mm for rework). Worked in ~1 minute for 220 parts.
10. **Alignment must be a cost term, not an afterthought.** Owner flagged misaligned ICs; fixed by
    shared column coordinates for anchors and a bonus for passives aligning with same-footprint
    neighbours.
11. **Check anchor overlaps explicitly** (U3/SW6 collided because anchors bypassed the collision map).
12. **Edge parts need edge-aware footprints.** PCM12 slide switches and JST-GH mounting pads ended
    0.2 mm from the edge: put edge clearance into the anchor rule.
13. Only one of three placement candidates finished; scoring several candidates is still untested.

## Routing

14. **Freerouting cannot meet an aesthetic brief.** No fixed pitch, no via alignment, and on this
    board it stalled at ~20 unrouted after 15 passes (25 min). Use it only as a fallback.
15. **Lattice routing gives the look the owner wants.** A* on a 0.1 mm grid with long runs pulled to a
    0.4 mm lattice, vias only on lattice nodes, 45-degree chamfers: parallel bundles came out at one pitch.
16. **Order matters more than the router.** r1 routed critical nets cleanly; r2 changed the order and
    two transformer secondaries then failed. Plane fan-out vias placed before signal escape blocked
    the RP2040 (QSPI, debug signals). Toolkit order: critical loops -> IC escape -> pairs -> signals
    -> plane fan-out -> stitching.
17. **Differential pairs need endpoint logic.** Centre-line-plus-offset routing works for the trunk;
    it failed when pad pairs were perpendicular to the escape direction or off-lattice (USB-C, RP2040,
    CAN at the transceivers). Needs explicit breakout templates per package.
18. **Rip-up-and-retry is required.** A single-pass router leaves ~15% unrouted on a dense board.
19. **Clearance by inflated occupancy maps is grid-quantised.** DRC found 0.03 mm where a pair met a
    pad. Every routed board must be checked by KiCad DRC, not by the router's own map.
20. **The board file must carry net classes and rules** before DRC means anything (r1 was judged against
    KiCad's 0.2 mm defaults).
21. **Isolation by rule areas + per-domain net classes** gave zero barrier violations on the first try.

24. **Measure connectivity in the loop.** `gen/uncon.py` gives KiCad's ratsnest count headless in seconds; r1/r2 only learned their real state from DRC on the owner's Mac.
25. **Via size is a routability lever.** Going from 0.6/0.3 to the fab's smallest no-surcharge via (0.45/0.2) plus a fan-out fallback (join to same-net copper that already reaches the plane) cut plane fan-out failures from 33 to 9 at the same routing order.
26. **Promoting failed nets between runs does not converge** (54 -> 64). The promoted nets take the space others needed. Real rip-up needs removable occupancy, which the current maps cannot do (conflicts collapse to one value).
27. **More spacing is not more capacity.** Wider part spacing in a full region left parts unplaced and routed worse (74). When two different routers stall in the same area, change the floorplan.
28. **Check the repo before designing.** A second agent session had already merged this pilot; a from-scratch brief was written and discarded. Toolkit: agents fetch and read the decision log first, always.

29. **Diagnose before re-planning.** A "route these nets alone" test (`gen/diag_alone.py`, one minute) separates congestion from
    geometry. It would have saved two placement experiments (variants d and e) run on a wrong diagnosis. Toolkit: run it automatically on every failed net and report "fails alone" vs "fails in order".
30. **Shorter wire length did not mean more routable.** Variant e cut HPWL 14% and routed worse. Placement candidates must be scored by a trial route, not by wire length.
31. **Keep-if-better works as a gate.** Each experiment was measured with `uncon.py` and discarded when it lost; the main branch only ever holds the best measured board.

32. **Borrow the router.** An existing open rip-up router (KiCadRoutingTools) took the same placement from 54 to 13 open
    connections in 2 minutes; three sessions of work on the home-made router got from 70 to 54. Toolkit: `route` wraps an external router; own code does prep, rules, planes and checks.
33. **An unconnected count without DRC is a lie.** One run showed "2 unconnected" and had 58 shorts. Toolkit gate: a result counts only if DRC shorts and clearance are zero. `gen/drc7.py` runs KiCad 7's DRC headless in seconds.
34. **Tool hand-offs lose data silently.** The external router ignored tracks in a board re-saved by pcbnew 7 and routed over them. Rule: one tool owns the board file between its own steps; other content (zones) is injected as text (`gen/krt_addzones.py`). Toolkit: after every hand-off, DRC before the next step.
35. **Pin the fab floor.** Left alone, the router escalated to 0.25/0.15 mm vias and 0.1 mm clearance. A floor file from the fab's capability page stops that.
36. **Keep-outs are centre-line rules in some tools.** Grow them by half the widest track plus clearance or the isolation rule fails by fractions of a millimetre.
37. **DRC rules are version-sensitive.** The isolation rule written for KiCad 10 produced hundreds of false hits in KiCad 7 until it required both items to have a net. Toolkit: test custom rules on a known-clean and a known-bad board in each KiCad version used.

38. **DRC-clean is not manufacturable.** r4 passed DRC with 264 vias inside SMD pads. Toolkit: add fab-process checks DRC lacks (via-in-pad count, vias under parts, edge pads) to the gate, and look at a close-up render of the densest area before reporting.
39. **Check a borrowed tool's defaults.** The plane tool's CLI default allows via-in-pad; its GUI default does not. Toolkit: every external-tool option that affects manufacturability is set explicitly in the wrapper.
40. **Sweeps need repeatability first.** The same configuration scored 8 and 12. Without fixed seeds a sweep measures noise. Toolkit: deterministic runs, or score each configuration over several runs.
41. **Auto-placing passives around a QFN does not give a routable cell.** Width, halo and order sweeps all stalled at the RP2040. This is the case for the block library: MCU cells with designed part positions and escape, placed as one unit. Global placement then only arranges blocks.
42. **Parametric geometry pays off immediately.** `geom.py` (one width parameter) made "try a wider board" a one-variable change across placement, prep and finishing.

43. **Read the tool's log before forming a theory.** Four placement experiments were run on guesses. The router's log had the causes in plain words: "No route found after 200000 iterations" and "preexisting_blockers". Toolkit: the wrapper parses the router log and reports failure reasons per net, by category, after every run.
44. **Limits look like capacity.** A search-iteration cap produced the same symptom as a full board. Toolkit: report when any net ends on a budget limit and raise the limit before changing the design.
45. **Not every part on an IC's net belongs at the IC.** Pull-ups, LED resistors and test points placed at the net's far end ("far" rule) freed escape room; must-be-close parts are decoupling, crystal network and series terminations. Toolkit: part roles (close / anywhere / far) are a field in the block definition.

46. **Reserve pin exits before anything else lands near a fine-pitch IC.** Fan-out stubs first, then plane vias, then signals: 7 -> 3 open with no placement change. Toolkit routing order: IC fan-out -> plane vias -> signals -> cleanup.
47. **Rip-up can trade, not solve.** Forcing the last three nets through with aggressive rip-up left seven open. Toolkit: a cleanup pass is kept only if the total goes down (already the gate), and the report says which nets were traded.
48. **Grid and pad pitch must agree.** A 0.1 mm routing grid cannot give every pin of a 0.4 mm-pitch QFN with off-grid pad centres its own exit. Toolkit: choose the grid from the finest pad pitch on the board, or snap fine-pitch parts so pad centres land on the grid.

## Environment

22. Vendor datasheet sites are blocked from sandboxes; the owner's built-in browser can fetch them.
    See `06_environment.md`.
23. Version gap: headless KiCad 7 (apt, pcbnew SWIG) for generation, owner's KiCad 10.0.6 for ERC/DRC
    via the `kicad_check` tool. Works, but warnings about library versions are noise.
