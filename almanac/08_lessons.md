# Lessons from automating his work

Claude's lessons, with evidence. Not preferences. Full pilot logs are in branch `archive/toolkit-v0.1`.

## Process
- `[learned]` Fetch and read the repo and this almanac before designing; a second session once redid merged work.
- `[learned]` Every piece of work must leave something reusable; board-specific tuning without a reusable result
  is wasted (pilot 1, seven routing passes).
- `[learned]` Report state honestly with counts; "not fab-ready" kept trust when routing fell short.
- `[learned]` Diagnose before re-planning: read the tool's log, route a failing net alone, then decide.
- `[learned]` Keep-if-better: measure every experiment, keep only the best measured result.

## Schematic
- `[learned]` A single source of truth (parts + pin→net) and a parity check against KiCad's own netlister catch
  everything the drawing gets wrong. KiCad joins wires only at their ends: split at every pin and tee.
- `[learned]` Resolve symbol pins by number, then name, and assert on unassigned or unknown pins.
- `[learned 2026-12-03]` Library symbols can have off-grid pins (KiCad 7 74LVC1G332 at -12.698 mm) and De Morgan
  alternate units: wires never connect. Parity catches it; fix with a box symbol, and skip alternate body styles.
- `[learned 2026-12-03]` Auto-placed rail ports collide on dense parts (ISO6741 EN/IN rows, connector GND pins,
  SPDT throws) and short rails together. Parity found 6 such shorts; tie those pins with explicit wires.

## Layout
- `[learned]` Alignment must be part of placement, not a later fix.
- `[learned]` Auto-placing passives around a fine-pitch QFN does not give a routable cell; MCU cells need designed
  positions and escape (block layout snippets).
- `[learned]` Shorter wire length did not mean more routable; score placements by a trial route.
- `[learned]` Borrow the router (KiCadRoutingTools, MIT: 54 → 13 open in 2 minutes); write prep, rules and checks.
- `[learned]` An unconnected count without DRC is a lie (2 unconnected hid 58 shorts). One tool owns the board file
  between its steps; DRC after every hand-off.
- `[learned]` DRC-clean is not manufacturable: count via-in-pad, vias under parts, edge pads; check a tool's CLI
  defaults (they differed from its GUI).
- `[learned]` Search limits look like capacity; read the log before changing the design.

## Environment
- `[learned]` Sandboxes run KiCad 7 headless; his machine runs KiCad 10. ERC and final DRC run on his machine.
- `[learned]` Vendor datasheet sites are often blocked from sandboxes; his built-in browser can fetch them.
- `[learned]` altium-monkey (AGPL) reads his Altium projects without Altium (Power Board Rev3: 129 parts, 279 nets);
  writes are unproven until Altium reopens the file.
