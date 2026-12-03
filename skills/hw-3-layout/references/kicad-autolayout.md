<!-- Merged from the standalone skill "kicad-autolayout" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad autolayout

Goal: ERC-clean schematic -> DRC-clean routed board, with the human owning critical decisions.
Split of work: the LLM decides intent and rules, scripts own geometry, DRC is the judge.

## Hard rules
- Never hand-write coordinates into .kicad_pcb text. All geometry comes from a script (pcbnew SWIG or kipy/IPC) that computes it from rules, so it is reproducible and re-runnable.
- Work on a copy: `<name>_auto_rN.kicad_pcb`. Never overwrite the user's board.
- Every stage ends with DRC. A stage is not done until its own violations are zero.
- Ask before changing the schematic, stackup, board outline or any footprint.
- Defer to other skills: hv-insulation (any nets >50 V apart), hw-design-flow (current, thermal, part ratings), schematic-review (if ERC is not clean), bringup-plan (after fab).

## Stage 0: Environment
- `kicad-cli version`. Find KiCad's bundled Python (macOS: `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`). Check whether the IPC API is enabled (Preferences > Plugins) and kipy is importable.
- Check `java -version` and freerouting.jar. Install from the Freerouting GitHub release if missing.
- If a `kicad_check` MCP tool exists, use it for ERC/DRC. Otherwise: `kicad-cli pcb drc --format json --severity-all --schematic-parity -o drc.json board.kicad_pcb`.

## Stage 1: Constraint sheet (this decides quality more than the router)
Build `constraints.yaml` from schematic + datasheets + user. Confirm it with the user once.
- fab: house (JLC/PCBWay), min trace/space, via drill/annular, layer count, copper weight
- stackup, and which layers are planes
- per net: class (signal / power / HV / diffpair / sensitive analog / high di/dt), current, voltage, width from IPC-2152 (compute it, never guess), clearance (from hv-insulation if >50 V), impedance target
- placement: fixed parts (connectors, mounting holes, switches, LEDs at mech positions), keepouts, side
- critical structures, listed explicitly: each hot loop (input cap - switch - diode/FET), each decoupler->pin pair, diff pairs, kelvin sense, crystal, feedback nodes, isolation barriers

Write it into the board: net classes in .kicad_pro, custom rules in .kicad_dru, e.g.
```
(version 1)
(rule "HV clearance"
  (condition "A.NetClass == 'HV' && B.NetClass != 'HV'")
  (constraint clearance (min 2.5mm)))
```

## Stage 2: Placement (generate candidates, score, choose)
Do not produce one layout. Produce several and score them.
1. Place fixed parts from constraints.
2. Cluster by schematic sheet / IC. Each IC is an anchor with its satellites (decouplers, pull-ups, crystal, feedback divider).
3. Satellite rules: decap <=2 mm from its power pin, same side, smallest value closest. Crystal <=5 mm, no vias under. Feedback divider at the FB pin, away from the switch node. Hot loop area minimized, all loop parts on one side.
4. Script 3-5 legal cluster arrangements (no courtyard overlap): e.g. signal-flow order, power along one edge, connectors on edges.
5. Score each: ratsnest HPWL, ratsnest crossing count, hot-loop area, decap distances, keepout and courtyard violations. Show the table, pick the best, or ask if two are close.
6. Render (`kicad-cli pcb render` or `pcb export svg`) and actually look at it before routing.
If the board has a power stage, show the user the placement before routing. Placement is where autonomous layouts fail.

## Stage 3: Route in tiers
Tier A, scripted: pours/zones and GND stitching, hot loops, high-current nets at computed width, diff pairs (width/gap from an impedance calc for this stackup), kelvin sense, short critical analog. Lock them (`SetLocked(True)`) so the autorouter can't touch them.
Tier B, Freerouting for everything else:
```
pcbnew.ExportSpecctraDSN(board, 'board.dsn')
java -jar freerouting.jar -de board.dsn -do board.ses -mp 50
pcbnew.ImportSpecctraSES(board, 'board.ses')
```
Net classes must be set before export. Freerouting only sees net-class width/clearance from the DSN.
Tier C: refill zones (`pcbnew.ZONE_FILLER(board).Fill(board.Zones())`), save, DRC.

## Stage 4: Verify loop
Up to 5 iterations: DRC JSON -> group by type -> fix by script (nudge, reroute a net, widen) -> rerun. Log counts per iteration. If the count hasn't dropped in 2 iterations, stop and report instead of thrashing.
Also compute and report:
- unrouted nets (must be 0), via count, total trace length
- each hot loop area, each decap distance, each power path's width vs required
- diff pair length mismatch
- GND pour islands / fragments
Render each copper layer to PNG and look at it. DRC cannot see bad layout: necked pours, stubs, acid traps, return paths cut by plane splits.

## Stage 5: Hand-off
Deliver: `_auto_rN` board, constraints.yaml, candidate comparison table, renders, DRC report, and a "human must review" list: every hot loop, every HV boundary, every plane-split crossing, thermal areas, anything the score flagged.
Never call the board fab-ready. Say it is DRC-clean and list what was not checked (SI/PI sim, thermal, EMC).

## Known traps
- Freerouting ignores custom .kicad_dru rules. Always rerun DRC after SES import.
- Refill zones after routing, before DRC.
- pcbnew SWIG is being replaced by the IPC API (kipy). Prefer kipy when the KiCad GUI is running; use SWIG for headless batch while the installed version still ships it. Check the version first.
- Footprints without courtyards make overlap scoring wrong. Flag them.
- pcbnew units are nanometres: use `pcbnew.FromMM()` / `ToMM()`.
