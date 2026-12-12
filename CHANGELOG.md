# Changelog

One line per update: date, what changed, why.

- 2026-12-12: STIM Rev1 order follow-up: fit in-stock parts, DigiKey Supplier field, board centred with bottom-left origin (02); in-stock isolators DNP rejected (03); JLC assembled-qty check (08).
- 2026-12-12: STIM Rev1 BoM fixes: DNP/test-point and designator preferences (02); JLC stock API, BoM-warning causes, PCB-only DNP risk, DN2540 limiter spread (08).
- 2026-12-11: Wearable enclosure preferences (02) and the rejected rectangular watch case (03), from the SoloPix mockup.
- 2026-12-11: Parts pass (06): full field list and the JLC value/package/rating match; hw-7 points to it before an order (re-add hw-7).
- 2026-12-11: Any part change reruns parameter checks, BoM build and datasheet collection (06 stated); hw-2 SKILL.md gate added (re-add the skill).
- 2026-12-11: Decoupling cap: own GND via, supply through the cap pad first (05 stated + review findings, 07); hw-3 SKILL.md stage 3 method updated (re-add the skill).
- 2026-12-11: USB-C 16-pin breakout without vias and "check earlier revisions before routing a connector" (05); lesson (08).
- 2026-12-11: Local-first workflow (01, CLAUDE.md step 5): edits happen in his local folder, every merge is pulled back; lesson (08).
- 2026-12-11: Project folder structure after EPFL amulet_controller, self-contained open-source rule, almanac is private (02); 3D model licences and model checks (08).
- 2026-12-10: SoloMob V5 rev B: rectangle V-cut outline with corner holes, milled connector edge, basic 1 mm designators (05).
- 2026-12-10: SoloMob V5 (simplified Glowstick): via size and tenting, zone clearance, ground vias first, floor-plan by current, mic next to the MCU (05).
- 2026-12-09: sync_check.py checks the footprint-to-symbol link (path); three lessons (08).
- 2026-12-09: Glowstick V4 schematic-board sync: three lessons (08); new `tools/hwkit/sync_check.py`.
- 2026-12-09: Glowstick V4 rev A9 (36 LEDs on rings, white board, budget): preferences (02), lessons (08), project (09).
- 2026-12-09: Glowstick V4 snap-fit edge, LED count study, enclosure concepts: preferences (02), lessons (08),
  project (09).
- 2026-12-09: Glowstick V4 rev A8: script routing rejected (03), snap-fit and button spacing (02), lessons (08),
  project (09).
- 2026-12-09: Glowstick V4 clean-up (one project, 3D bodies, bottom silkscreen): one-project preference (02),
  lessons (08), project (09).
- 2026-12-09: Glowstick V4 routing stage 2 (VLED feed, LED data in, USB): project (09), lessons (08), no right-angle
  bends and flow-through USB protection (02). hwkit: new `route.py` (45 degree grid router, pair offsets);
  `copper.py` gains `chamfer_corners()`, `sharp()` and a pair-gap clearance for `path()`.
- 2026-12-09: Glowstick V4 routing stage 1 (LED matrix) and the MCU question: project (09), lessons (08). hwkit
  `copper.py`: `blocker()` names what stops a track; outside-only approach, width fallback, shared-via fallback.
- 2026-12-09: Glowstick V4 placement r5 and rev A7 (larger cell over the module): project (09); test points are
  for development only (02).
- 2026-12-09: Glowstick V4 placement r4 and rev A6 (cell on the bottom of the board): project (09), lessons (08) on
  treating the cell position as a floorplan input.
- 2026-12-09: Glowstick V4 rev A5 (battery safety) and Ultra Librarian 3D models: project (09), his stackup and
  battery choices (06), lessons (08) on proving model orientation, footprint comparison, references, charger choice.
- 2026-12-09: Glowstick V4 rev A4 and placement r3 (stock read, LED and connector swaps, VEML3328, decoupling local
  layout): project (09), lessons (08), stock threshold rule (06). hwkit: new `copper.py`, clearance-checked stubs and
  ground vias for both faces (from Glowstick `tools/local_layout.py`); not yet called by `Placer.local_layout`.
- 2026-12-09: Glowstick V4 placement r2 after his review: project (09), lessons (08). hwkit: `Placer.rows()` places each
  schematic frame's loose passives as one row or column (`place.py`).
- 2026-12-09: Glowstick V4 floorplan r1 (two-sided): project (09), lessons (08). hwkit fix: `check-pcb` no longer
  crashes on `(at x y unlocked)` (`sexpr.py`).
- 2026-12-09: Glowstick V4 schematic rev A1 drawn with the drafter: project (09), lessons (08). hwkit fix: text of a
  part turned 180 degrees no longer lands on its body (`draft.py`).
- 2026-12-09: Glowstick V4 wristband project template: project (09); lessons (08) on pcbnew rewriting the project
  file, the cost of JLCPCB stock checks, parts read that day, missing KiCad 3D models.
- 2026-12-05: One-port debugger schematic rev D (fixes from a checked external rev C review: DPDT termination,
  bus-powered hub, pin 19 jumper, TEA preload, USB budget); lessons (08); project (09).
- 2026-12-05: [stated] every part carries Manufacturer, MPN and JLCPCB/LCSC numbers (06); hwkit gate and JLCPCB BoM
  (`bom_jlcpcb.csv`) in `hwkit build`; one-port debugger fully numbered (181 parts); lesson (08).
- 2026-12-05: One-port debugger schematic rev C (ARM 20-pin SEGGER, power-out interlock, TPS2553 100 mA budget,
  JTAG/SWO pins, VBUS < 10 uF); lessons (08); project (09).
- 2026-12-05: Lessons (08) from checking an external review of the one-port rev B schematic: VTREF vs power out,
  VBUS capacitance, firmware feature check before pin assignment.
- 2026-12-04: .gitignore for regenerated hwkit example outputs (hardware/, PNGs, BoM, report); the PDF stays tracked.
- 2026-12-04: One-port debugger schematic rev B redraw (frames, notes, centring, `look` overlap gate in `hwkit build`);
  [rejected] rev A (03), [stated] no-overlap / centred / titles (02, 04), lessons (08), project (09).
- 2026-12-04: One-port debugger schematic draft (`tools/examples/one_port_debugger`); [stated] both-sites sourcing
  rule (06); two [rejected] entries (03); hwkit and environment lessons (08); project entry (09).
- 2026-12-03: MPD rev B schematic (composed from steppenprobe + candleLight FD) as `tools/examples/mpd_rev_b`; hwkit:
  power ports for any rail, alternate body styles skipped, connector-pin label islands; almanac 02/08/09 entries.
- 2026-12-03: He: How To Altium is old, written before automation and AI. Stored guide reduced to principles and
  decisions; dropped menu paths, export dialogs, hand-typed BoM part numbers, checkout walkthroughs, KiCad import
  and multi-board steps, sheet-size/title-block advice and red/black net colours. hw-7 rewritten around automated
  outputs and checks; Altium menu paths removed from the schematic checklist note; rule added to CLAUDE.md.

- 2026-12-03: His EE logbook notes (44) and "How To Altium The AeroDesign Way" added to the skills as references;
  rules distilled into almanac 02, 03, 06, 07, 09; new `10_library.md`; new skills hw-7-fab-order and hw-8-harness.
  Excluded: a company-internal ordering process, colleagues' names, copyrighted PDFs (listed in the library only).
- 2026-12-03: Repository turned into an almanac (owner). Knowledge moved into `almanac/` from the toolkit's
  standard, the pilots' decision logs and lessons, and measurements of the owner's own boards. Toolkit kept under
  `tools/`; pilots and plans archived in branch `archive/toolkit-v0.1`. Skills stored in `skills/`.
