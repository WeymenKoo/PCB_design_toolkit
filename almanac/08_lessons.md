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
- `[learned 2026-12-04]` hwkit: two neighbouring pins on one rail make a four-way point, and rails of different nets on
  neighbouring pins short (each steps sideways onto the next pin's stub). Tie them with a short bus (`strap` in
  `examples/one_port_debugger`) or give the middle-of-row connector ground its port on the pin.
- `[learned 2026-12-04]` hwkit places every unit of a multi-unit KiCad symbol at one spot (UMH3N shorted itself):
  draw such parts as one box symbol.
- `[learned 2026-12-04]` Gates that pass do not make a sheet readable: rev A passed parity and check-sch and was still
  rejected. An overlap audit by script (`look`) found ~30 collisions per sheet on the redraw; iterate to 0, then look
  at the PNG. Ground names are hidden (REC), or they collide everywhere.
- `[learned 2026-12-04]` Text placement that holds: two-pin parts drawn horizontally need about 4 grid rows between
  them; IC value short (MPN in its own field); a 3-pad jumper reads best vertical with labels on its outer pads.
- `[learned 2026-12-05]` One-port rev B review (external, checked): a target reference pin (STDC14 pin 3 T_VCC, an
  input) must not be the same net as a debugger power output unless firmware gates the output on a VTREF reading; no
  LED or load on a VTREF net. Count USB VBUS capacitance across all sheets (limit 10 uF, 50 uC inrush).
- `[learned 2026-12-05]` Check the firmware supports a feature before giving it a pin: stock debugprobe has
  `DAP_JTAG 0` and `SWO_UART 0`, so rev B's SWO line had no firmware behind it.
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
- `[learned 2026-12-04]` JLCPCB parts pages need JavaScript: read them in the built-in browser. DigiKey's bot check
  blocks the built-in browser too; a web search still finds DigiKey product pages.
- `[learned 2026-12-04]` A distributor's package name is not a footprint: JLC lists TRACO TEA 1-0505E as "SIP-4", its
  datasheet shows a SIP-7 body with 4 pins. Read the module's drawing before claiming footprint compatibility.
- `[learned]` Sandboxes run KiCad 7 headless; his machine runs KiCad 10. ERC and final DRC run on his machine.
- `[learned]` Vendor datasheet sites are often blocked from sandboxes; his built-in browser can fetch them.
- `[learned]` altium-monkey (AGPL) reads his Altium projects without Altium (Power Board Rev3: 129 parts, 279 nets);
  writes are unproven until Altium reopens the file.
- `[learned 2026-12-05]` A part family is not an orderable part: the base TPS22950 (50 mA minimum limit) is sold only
  in WCSP; the SOT-23 orderable is the C variant (0.5 A minimum). Check the package option addendum before picking a
  variant for its range.
- `[learned 2026-12-05]` Parity caught what `look` missed: a hand-drawn top-sheet wire ran through two label stubs and
  shorted CAN_USB_N, PWR_REQ and PWR_EN. Hand wires on the top sheet need parity, not just the overlap gate.
- `[learned 2026-12-05]` debugprobe's PROBE_IO_OEN drives OEn active low; an LVC1T45 DIR is active high. Rev B had the
  mismatch; the fork inverts the pin at the pad (gpio outover) and holds it low with a pull-down.
- `[learned 2026-12-05]` A placeholder MPN hides real errors: numbering every part found a slide switch on the wrong
  footprint (PCM12 for a JS102011SAQN), an 8 MHz crystal whose MPN was 5032 on a 3225 footprint, out-of-stock LEDs,
  and a transformer JLCPCB lists but never stocks. Number parts at schematic time, not at ordering.
- `[learned 2026-12-05]` A switched split termination needs a 2-pole switch: an SPDT in one leg left 60 ohm + 4.7 nF on
  CANH when "off" (one-port rev C). Break both legs, or switch a plain 120 ohm.
- `[learned 2026-12-05]` Hub "self-powered" means downstream power from a local supply, not "has its own regulator": a
  TUSB2036 fed from host VBUS through an isolator is bus-powered (BUSPWR low).
- `[learned 2026-12-05]` External (AI) reviews are inputs, not verdicts: of seven rev C claims, two were wrong. "Tie RTCK
  to GND" is target-side advice (on a probe it shorts a target's adaptive clock), and "TEA 1-0505E needs no minimum
  load" contradicts TRACO's "10 % of Iout max". Check each against the datasheet before changing the board.
- `[learned 2026-12-09]` `pcbnew.SaveBoard()` (KiCad 7.0.11) rewrites the `.kicad_pro` beside the board: design rules
  and text variables written before it were lost (Glowstick V4). Save the board first, write the project file after,
  then run `hwkit rules`, and read the rules back from the file as the last step.
- `[learned 2026-12-09]` Checking JLCPCB stock from a cloud session is expensive: about 12-15k tokens per part page in
  the browser, and the JLCPCB API was refused by the session's permissions. For a library of about 40 parts: read the
  ICs page by page, mark every symbol with how its number was checked (`JLC_Checked`: date, "part page seen" or
  "NOT CHECKED"), and hand him a CSV for JLCPCB's BoM tool to confirm the rest in one upload.
- `[learned 2026-12-09]` Read on jlcpcb.com that day: LIS2DH12TR (C110926) is pre-order with an 11-day lead, not
  stocked; ICM-42670-P (C3288646) and ESP32-C3-MINI-1-N4 (C2838502) are stocked, both Extended.
- `[learned 2026-12-09]` KiCad 7's 3D package has no model for HRO TYPE-C-31-M-12, XKB TS-1187A, WS2812B-2020 or JST
  S2B-PH-SM4-TB; the footprints point at files that do not exist. Check every `(model` path against the disk.
- `[learned 2026-12-09]` The parity gate caught a real error on Glowstick V4: KiCad's stock USBLC6-2SC6 symbol has
  separate pins 1 / 6 and 3 / 4, so a flow-through drawing split D+ and D- into two nets each. Project symbol with
  stacked pins fixed it (the 2026-12-03 rule, now with evidence). Check every stock symbol for two pins on one node.
- `[learned 2026-12-09]` Drafter: a two-pin part drawn `dir="up"` (turned 180 degrees) had its reference and value on
  its own body, because KiCad mirrors field justification at 180. Fixed in `hwkit/draft.py` (`_props`), checked by render.
- `[learned 2026-12-09]` Editing a symbol property with a regex must allow escaped quotes: KiCad's power symbols carry
  `\"VCC\"` in their description, a naive `"[^"]*"` corrupts the property, and the sheet then fails with only "Failed
  to load schematic file". Load every generated library and sheet with kicad-cli before anything else.
- `[learned 2026-12-09]` WS2812B-2020 datasheets differ by revision: V1.5 (the one attached to JLCPCB C965555) says
  3.7 to 5.3 V, 12 mA per colour, under 0.6 mA idle, VIH 0.65 VDD; "V6" says 3.3 V and 0.55 VDD. Read the datasheet
  on the JLCPCB part, not a search hit, before deciding a rail.
- `[learned 2026-12-09]` MCP73831 STAT is push-pull to VDD (5 V on USB), unlike the open-drain STAT of BQ25185 or
  MCP73832: into a 3.3 V GPIO it needs a Schottky (cathode at STAT) and a pull-up.
- `[learned 2026-12-09]` LSM6DS3TR-C (C967633, Extended, 15,565 in stock, $0.98 at 30) and ICM-42670-P ($1.89) share
  LGA-14 pin positions for supply, I2C, CS, address, INT1 and INT2; they differ on pins 2 and 3 (ST: tie to GND or
  VDDIO; TDK: reserved, left open on Espressif's board). A 0R on pins 2 + 3 makes one footprint take either.
- `[learned 2026-12-09]` Cloud browser: `browser_navigate` returns the whole page, and a `browser_wait_for` after it in
  the same batch returns it again (about 40k tokens for one JLCPCB part). Navigate alone, and read stock from that result.
- `[learned 2026-12-09]` `hwkit/place.py` models one side only. For a board with most parts on the back, plan them in
  the bottom view (u = W - x) as if they were top parts, then set position (W - u, y), the planned rotation, and
  `Flip(pos, True)`; assert every pad lands where the plan put it (Glowstick V4 `tools/place_board.py`).
- `[learned 2026-12-09]` Place labelled test points before the loose passives: on a 38 x 44 mm back side three 8 mm
  labels found no room once the passives were down.
- `[learned 2026-12-09]` WS2812B-2020 at 4.0 mm pitch: an 0402 fits in the gap between rows (0.25 mm courtyard
  margin) but not between columns (courtyards overlap by 0.04 mm). Its data input is pad 3, on the right at 0 degrees.
- `[learned 2026-12-09]` `check-pcb` crashed on KiCad 7 boards written by pcbnew (`(at x y unlocked)` on footprint
  text). Fixed in `hwkit/sexpr.py`.
- `[learned 2026-12-09]` Installing easyeda2kicad to fetch a JLCPCB footprint was refused by the session's
  permissions: a part with no KiCad footprint stays his to fetch (`add_jlc_part.sh`) or needs a readable land pattern.
- `[rejected 2026-12-09]` Floorplan r1 went out with loose passives placed by connectivity only; his reply: "Tidy the
  small parts ... Tidy up everything". Rows and columns are part of the first placement, not a later stage:
  `Placer.rows()` now does it per schematic frame.
- `[learned 2026-12-09]` Enclosure mounting holes go on the centres of the corner fillets (his words: "concentric with
  the corner fillet", he clamps the enclosure with them). Ask what the holes are for before placing them.
- `[learned 2026-12-09]` KiCad's 0402 footprints carry silk 0.05 mm from their own pads; with a 0.15 mm silk-to-pad
  rule every one is flagged. Editing the placed footprints clears that but raises `lib_footprint_mismatch`; edit the
  project library copy instead (Glowstick `tools/tidy_library_silk.py`).
- `[learned 2026-12-09]` pcbnew Python objects go stale after `FOOTPRINT.Remove()` (later calls return bare
  SwigPyObject). One process per footprint, or change the layer and never remove.
- `[learned 2026-12-09]` A datasheet land-pattern figure that WebFetch cannot read can be read as a screenshot of the
  PDF in the cloud browser (VEML6040, Vishay doc 84276 Fig. 10). The Ultra Librarian footprint he then supplied matched
  it to 0.01 mm on three pads. The same page says the part is not for new designs: read the header.
- `[learned 2026-12-09]` Python regex replacements written inside a shell heredoc: use `<<'PYEOF'` and plain string
  methods; a doubled backslash corrupted a generated parts table once.
- `[learned 2026-12-09]` Reading JLCPCB stock cheaply: the built-in browser on his Mac, one batch of about seven parts
  (`navigate jlcpcb.com/partdetail/<C number>`, wait 2 s, one line of JavaScript matching `In Stock` in
  `document.body.innerText`). About 250 tokens per part; a 54-action batch ran out of time at 22. Search pages give
  stock per row the same way. Never print a part page's datasheet link: it is a signed URL of about 1500 characters.
- `[learned 2026-12-09]` Ultra Librarian needs no sign-in step when he is signed in, but every download sits behind a
  reCAPTCHA, which Claude does not tick. The detail page still helps: its footprint preview is an SVG whose pad
  rectangles carry `data-pin_number` and are in mils. For VEML3328 that preview is a smaller IPC pattern than the Vishay
  figure; the Vishay figure (and the file he supplied for VEML6040) is the one to use.
- `[learned 2026-12-09]` A datasheet figure can be read in the built-in browser too: open the PDF with
  `#page=N&navpanes=0&toolbar=0&view=FitH` (clicks inside the PDF viewer are refused) and zoom the screenshot.
- `[learned 2026-12-09]` The placer only treated capacitors on named rails as decoupling, so the mic's two capacitors
  (net MIC_VDD, behind a ferrite) landed 12 to 13 mm from the mic in an approved-looking placement. Any capacitor with
  one pin on GND belongs to the IC pin on its other net. Check the distance of every such capacitor after placement.
- `[learned 2026-12-09]` Two-sided board: a through via from one face lands among the other face's pads. Order that
  worked: place the top matrix and the fixed bottom parts, choose the via sites against both, make each site an
  obstacle, then place the remaining bottom parts. Also forbid vias under an LED body; DRC does not.
- `[learned 2026-12-09]` Addressable LED matrix: the supply and data-in pins of a WS2812-type part are on the same side,
  so the start corner of the serpentine decides which way the supply pins face. Start so that rows 2g and 2g+1 face
  each other: then one capacitor per column per gap reaches two supply pins with straight stubs, all cells identical.
- `[learned 2026-12-09]` Geometry checks at an exact clearance (via placed 0.2 mm from a pad, rule 0.2 mm) fail on
  floating point for some columns and not others. Compare against the rule minus a micron.
- `[learned 2026-12-09]` A stub may reach an IC pin only from outside the package: one-bend routes otherwise run under
  a SOT-23 between gate and source to reach the drain. On 0.5 mm pitch LGA pads use a 0.2 mm stub; 0.3 mm breaks a
  0.2 mm clearance to the neighbouring pad.
- `[learned 2026-12-09]` The other Claude session merged the project READMEs into one at the repository root and
  edited a hardware note. Before copying a file over, compare its modification time with the last write; patch files
  that someone else touched in place.
- `[learned 2026-12-09]` 3D model orientation can be proved without a renderer: put the footprint on a one-part board,
  `kicad-cli pcb export step`, and read the part's `ITEM_DEFINED_TRANSFORMATION` placement (which model axis maps to
  board Z and to board -Y). An Ultra Librarian model drawn Y-up needs `(rotate (xyz -90 0 0))`. Bounding boxes read from
  `CARTESIAN_POINT` lines include arc centres: use the well-populated coordinate values, not the extremes.
- `[learned 2026-12-09]` An Ultra Librarian footprint is not automatically the datasheet pattern: for VEML3328 its pads
  are half the length of Vishay's figure. Its switch model for B3U-3000P is the "-B" variant with bosses. Compare pads
  with the datasheet and the footprint in use before swapping anything; attach the model, keep the checked footprint.
- `[learned 2026-12-09]` Adding parts to a drafted schematic: give the new parts explicit new references. The drafter
  numbers in creation order, so an inserted FET silently became Q201 and renumbered the placed design.
- `[learned 2026-12-09]` A wearable's charger needs a thermistor input and a safety timer; the MCP73831 has neither.
  BQ21040 (SOT-23-6, both suppliers) has both, but TS open disables the timer and termination, so the NTC must be a
  fitted board part, not an optional lead. State what each protection layer does not cover.
- `[learned 2026-12-09]` JLCPCB's search returns nothing for descriptive multi-word queries ("PTC resettable fuse 1206
  6V 1.5A"); search a part-number family ("1206L110", "NCP15XH103") and read the attribute string of each row.
- `[learned 2026-12-09]` `pip install` can be refused in the cloud workspace. The clearance checks were written in
  plain Python (point, segment and rectangle distances) instead of shapely; that was enough.
- `[learned 2026-12-09]` Where the cell goes is a floorplan input, not a detail: it fixed the cell size (and so the
  capacity, the runtime and the charge current), pushed the charger and the charge LED out from under it, and decided
  where the thermistor and the pads sit. Ask for the cell position and size at the requirements stage, with the
  height of every part the cell will lie on.
- `[learned 2026-12-09]` A design note that names a capacity ("400 to 500 mAh") is not a check that such a cell fits.
  Compute the free rectangle between the tall parts before any value that depends on capacity is chosen.
- `[learned 2026-12-09]` Parts whose function needs them outside a zone (a charge LED that must be seen, a charger that
  heats) and parts tied to one pin (the charge-current resistor) need fixed positions; the row tidier puts them wherever
  a straight row fits, which was 10 mm from the charger and under the cell.
- `[learned 2026-12-09]` "Use a cheaper MCU" needs prices read that day before it is argued either way: with USB and
  I2S required and both suppliers, the ST parts cost as much as the ESP32 module at JLCPCB and one had 17 in stock.
  The saving that was real (bare chip, no antenna, no 2.4 mm can) was about $0.70 and a schematic revision; he judged
  it not worth it. Give the number and let him decide; do not assume the cheaper-sounding part is cheaper.
- `[learned 2026-12-09]` Two-sided board, routing order: route the regular top-side structure (LED matrix buses and data)
  before choosing the bottom parts' through vias. Done the other way round, four of 132 matrix pieces were blocked by
  vias that could have gone anywhere. The price: five bottom capacitors then share a neighbour's ground via.
- `[learned 2026-12-09]` When a routed piece fails its clearance check, log what blocked it (pad, track or via and its
  owner). "Not clear" alone cost a debugging round.
- `[learned 2026-12-09]` Route the USB pair right after the fixed parts, before the loose parts are placed, and register
  it as an obstacle for placement. Routed last, a 0.62 mm wide pair found no lane at all.
- `[learned 2026-12-09]` Reserve the lane of the next net before routing a long one: the USB pair cut the LED switch off
  from its feed vias and the feed went 72.6 mm round the board edge instead of 13.3 mm. One blocked rectangle fixed it.
- `[learned 2026-12-09]` Two lines that pass through a six-pin protection part enclose its middle pins (VBUS, GND)
  whatever the orientation. With no free layer for a hop, decide how the VBUS pin is reached before routing the pair,
  and say so; he suggested the rotation, the trapped pin was only seen after it was drawn.
- `[learned 2026-12-09]` A width fallback list must start with the asked width. `stub()` offered only the three house
  widths, so a 0.234 mm USB stub was silently drawn at 0.2 mm and failed the net-class rule in DRC.
- `[learned 2026-12-09]` A grid router is too cautious at 0.5 mm pitch connector pads and between the two tracks of a
  pair: draw those pieces explicitly and check the two pair tracks against each other at the pair gap, not the
  board clearance.
- `[learned 2026-12-09]` Check that 3D bodies and reference designators exist before calling a placement done. The
  Glowstick board had 66 parts with no body and every designator hidden since the first placement; he had to ask.
- `[learned 2026-12-09]` KiCad ships no body for the HRO TYPE-C-31-M-12 or the 2 mm WS2812B. A stand-in (GCT USB4105;
  the 5 mm LED scaled) is acceptable for a picture only when the parts list says it is a stand-in.
- `[learned 2026-12-09]` pcbnew 7 from Python: `BOX2I.Merge` corrupts memory (use plain numbers); a footprint text is
  drawn at its own angle plus the part's, so a level label needs the angle set to minus the part's orientation.
- `[learned 2026-12-09]` A project folder synced by a cloud drive can have its git directory on another machine. Push
  through the GitHub repository from a fresh clone, change only the folders that are yours, and tell him the other
  machine's working copy now differs from its own index.
- `[learned 2026-12-09]` Two routing stages, a router and their documents were written before asking whether he wanted
  the board routed for him at all; all of it was removed. The skill already said he routes his own boards. Ask at the
  end of placement, in one question, whether any routing is wanted.
- `[learned 2026-12-09]` Show the top-face picture and ask about the look (spread, symmetry, fasteners) at the
  floorplan stage; these were only raised after the board had been routed.
- `[learned 2026-12-09]` Check a connector's board-edge dimension on its own drawing at the floorplan stage. The HRO
  TYPE-C-31-M-12 wants the edge 5.79 mm from its posts; "shell front at the edge" left it 0.5 mm too far in, and he
  spotted it before I did.
- `[learned 2026-12-09]` For LEDs under a diffuser the cavity height sets the resolution (spot about 1.4 x gap in a
  first-order model), so decide the shell shape before the LED count; 64 LEDs were placed twice before this was asked.
- `[learned 2026-12-09]` He steers by reacting to pictures. Send the outline or face picture with a short list of
  consequences and one or two questions, rather than a long plan.
- `[learned 2026-12-09]` JLCPCB two-sided assembly forces the Standard service: about USD 112 of fixed fees (setup
  51.12, stencil 16.42, a loading fee per part type) before any board or part. Say this when a design first puts parts
  on both faces, not at ordering time.
- `[learned 2026-12-09]` Addressable LED choice against a direct cell rail: check the minimum supply and the idle
  current first (5050 WS2812B 3.7 V and 0.6 mA; 2020-V6 3.3 V). Two copies of the 2020-V6 sheet disagree on idle
  current (under 0.6 mA, and no more than 1 uA): quote the copy, and ask for a bench measurement.
- `[learned 2026-12-09]` A ring or radial LED layout needs a coordinate table for the firmware; deliver it with the
  placement (`led_map.csv`) and say the show code must change.
- `[learned 2026-12-09]` A board written by script must take its net names from KiCad's own netlist of the schematic
  (`kicad-cli sch export netlist`), not from the design's intended names. The wiring matched, yet 67 of 72 names differed
  (`/2 Power/USB_D_P`, `Net-(Q201-G)`) and 19 unused pins had no net, so Update PCB from Schematic would have rewritten
  the board. Check with `tools/hwkit/sync_check.py`, which also reads KiCad 10 boards that pcbnew 7 cannot load.
- `[learned 2026-12-09]` Rename nets only when writing the board: the placer's cost functions use the local net names,
  and placing with KiCad's names moved 21 parts and put 4 on the wrong side.
- `[learned 2026-12-09]` Before writing his board, check for KiCad lock files and compare it with the last delivered
  copy: he opens it in KiCad 10, which resaves it in the new format.
- `[learned 2026-12-09]` A footprint placed by script must carry its symbol's ID path (sheet UUIDs + symbol UUID, from
  the KiCad netlist), plus sheet name and sheet file. Without it, Update PCB from Schematic deletes every footprint and
  drops new ones in a pile: he asked "i dont want the components to all just be jumbled up again". `sync_check.py`
  now reports a missing link as a difference. Check it before calling a board in sync.
- `[learned 2026-12-09]` `pcbnew.SaveBoard` also rewrites the project's `.kicad_pro`: never deliver the `.kicad_pro` from a
  script run; his copy is the authoritative one.
- `[learned 2026-12-09]` In a device shell, `grep -c` that counts 0 exits 1 and stops an `&&` chain silently; plain grep
  does not read `\t`. Verify file edits with a separate command.


- `[learned 2026-12-10]` Renaming nets in the schematic after tracks exist: rename the board's pads, tracks, vias and zones in
  the same step (Glow_Stick `tools/sync_check.py fix`), or KiCad's update leaves the old names on the copper.
- `[learned 2026-12-10]` A coupled pair at 0.15 mm gap inside a 0.2 mm net class needs its own rule
  (`A.NetClass == 'USB_90' && B.NetClass == 'USB_90'`, clearance 0.14 mm) or every coupled millimetre is a DRC error.
  `hwkit rules` does not write it yet.
- `[learned 2026-12-10]` Clearance between two nets is the larger of their two class clearances: a 0.2 mm signal track
  beside a ground lug needs the Ground class value, not the signal's. Give a routing brief the per-class numbers.
- `[learned 2026-12-10]` A track may pass between two module pads 0.4 mm apart by necking to 0.1 mm (0.15 mm each side);
  check the fab floor (JLCPCB multilayer 0.09 mm) and keep the neck short.
- `[learned 2026-12-10]` KiCad 10 boards cannot be opened by pcbnew 7: tracks were added as text and checked with a
  geometry script (Glow_Stick `tools/copper_check.py`). That is not a DRC; say so and ask for KiCad's DRC.
- `[learned 2026-12-10]` ESP32-C3 pin rules that decide a pin map: deep-sleep wake only on GPIO0 to 5; ADC1 on GPIO0 to 4;
  GPIO2 must read 1 at reset for flash boot, GPIO8 matters only with GPIO9 = 0; I2C and I2S go to any pin through the
  GPIO matrix. Put SCL, not SDA, on a strapping pin: a hung slave can hold SDA low through a reset.
- `[learned 2026-12-10]` Before promising that a pin swap will shorten routing, run a trial router on both maps. On
  Glowstick V4 the swap cut signal track on layer 2 only from about 140 mm to about 106 mm, because the one strapping pin
  on the module's right column still forces two hops.
- `[learned 2026-12-10]` A pull-up boxed in by its own bus cannot be given +3V3 later: place pull-ups where both the bus
  and the supply reach them (beside the MCU pins), and ground a regulator corner before its power tracks close it off.
- `[learned 2026-12-10]` USB-C CC resistors placed 0.8 mm above the connector's pad row trap the two VBUS pads between
  ground pads and CC tracks; leave 2 mm.
- `[learned 2026-12-10]` Test points placed before routing got in the way three times. Route first, then put each test
  point on its net's copper.
- `[learned 2026-12-10]` Grid router notes (Glow_Stick `hardware/V4/tools/grid_router`): test the middle of every step on
  a half grid, not the two side cells; use the real class clearances (0.15 mm signal to signal) or 0.5 mm pitch LGA pads
  cannot be escaped; a track may end on any grid point inside a pad only if the whole track end stays inside the pad or
  keeps full clearance; move failed nets to the front and repeat.
- `[learned 2026-12-10]` Sweeping a hand-routed board onto a grid: route each net again along the owner's own path (high
  cost away from it, vias cheap only where he had one) instead of snapping vertices, which breaks the 45 degree
  segments. Commit his hand-routed board first. A 0.25 mm grid holds 0.2 mm tracks at 0.5 mm pitch only, so bundles
  drawn at 0.4 mm pitch widen.
- `[learned 2026-12-10]` Router rules that remove hand clean-up: start and end on pad centres, no diagonal step across a
  pad edge, square turns only inside the pad's own copper, branches leave a straight track at a right angle.
- `[learned 2026-12-10]` Before writing to a board the owner is editing, compare its checksum and look for KiCad's lock
  files; if he reports edits but the file is unchanged, say so before comparing anything.
- `[learned 2026-12-10]` I moved two pull-ups beside a module without checking courtyards and put them inside the module's
  courtyard. A clearance check is not a courtyard check: run both after every part move.
- `[learned 2026-12-10]` Two 0402 parts cannot sit on adjacent pins of a 0.8 mm pitch module without their courtyards
  overlapping (0.94 mm each): one of the two tracks then needs an offset. Decide which before routing.
- `[learned 2026-12-10]` Pad-entry repair after grid routing: move the first run onto the pad's centre line and slide its
  far vertex along the next segment, so no bend is added; refuse the move when a clearance would break. Short
  pad-to-pad links between pads that are not in line cannot be repaired this way: align the parts instead.
- `[learned 2026-12-10]` I offered "move R301 and C303 down" as a way to align two pull-ups and it could not have worked:
  the limit was the two pull-ups' own courtyards against a 0.8 mm pin pitch. Check an option with the courtyard tool
  before offering it. What worked: stagger the two parts along the tracks, each on its own pin's line.
- `[learned 2026-12-10]` Model the board outline exactly. Mine had the button notches 0.3 mm too deep, which reported
  tracks 0.4 mm from the edge that were really 0.7 mm away.
- `[learned 2026-12-11]` 3D model licences before an open-source release: KiCad's library and Espressif's KiCad library
  are CC-BY-SA 4.0 with the design exception (commit them, keep attribution). UltraLibrarian's terms give no right to
  republish and forbid automated downloading; SnapMagic's CC-BY-SA covers symbols and footprints, not 3D models. When
  KiCad has no model, an envelope made from the datasheet (build123d) is redistributable and good enough for fit.
- `[learned 2026-12-11]` Check that each footprint's 3D model is the same part: SoloMob had a WS2812B-5050 model scaled
  to 0.4 on the 2020 LEDs and a GCT USB4105 model on the HRO USB-C. Compare the model's file name to the footprint name.
- `[learned 2026-12-11]` A board file carries its own copy of every footprint, model lines included. Changing a model
  or a library nickname in the library does nothing to the board: change the board's copies too (or Update Footprints
  from Library in KiCad), then check every `${KIPRJMOD}` path resolves.
- `[learned 2026-12-11]` Several threads merged board and repo changes on GitHub while his local folder never received
  them, and he kept editing a stale copy. GitHub-only work is invisible to him: end every merge with a pull into his
  local folder and a check that local HEAD equals `main` (workflow in `01_profile.md`).
- `[learned 2026-12-11]` USB-C D+ routed with a layer hop through 2 vias on SoloMob; he had to point out that A10 needed
  none. Cause: D+ and D- interleave on the 16-pin connector (B6 D+, A7 D-, A6 D+, B7 D-) and I joined both pairs on the
  same side of the pad row. Fix: D+ joined on the board side, D- looped under the body past the pad ends (Glow_Stick
  `e3d7e4c` A10, `957161d`). He was frustrated by a repeated mistake: the check now lives in `05_layout_and_routing.md`
  ("Before routing any connector"), not in session memory, so every session reads it.
- `[learned 2026-12-12]` JLCPCB stock for a whole BoM in one call: in the built-in browser on jlcpcb.com, POST
  `/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2` with `{keyword:"C17557",currentPage:1,
  pageSize:5,searchSource:"search"}` from page JavaScript; returns MPN, package, `stockCount`, Basic/Extended. 53 parts
  in one script, a few k tokens, versus ~12k tokens per part page. Searching an MPN stem (`AQY41`) lists the clones too.
- `[learned 2026-12-12]` JLC BoM-tool warnings on a Fabrication-Toolkit BoM (STIM Rev1): the toolkit merges lines on
  Value + Footprint + LCSC. "Multiple lines matched to the same part" = same LCSC with different Values (functional
  text in Value, e.g. "PWR red 0805"): put function in Description, keep Value generic. "There may be multiple types of
  parts" appeared on exactly the lines that mixed designator prefixes (R+RF, RSN+RSP, R20A+R20B); advisory only.
- `[learned 2026-12-12]` On STIM Rev1 the unfitted channels 3-4 are DNP only on the PCB footprints (one shared
  channel sheet, no KiCad variant). "Update PCB from Schematic" with attribute sync would refit them. Use a KiCad 10
  variant or per-sheet copies when channels differ in fit.
- `[learned 2026-12-12]` Depletion-FET current limiter (two DN2540, AN-D66 style) with a fixed sense resistor: the
  limit scales with |Vgs(off)|, -1.5 to -3.5 V on the datasheet, so 220 R gives 6.3-15 mA (ngspice, vendor model). Size
  R so the low-Vgs(off) corner still clears the full-scale current, then trim per board on the bench.

- `[learned 2026-12-12]` JLC assembly checkout (STIM Rev1): the matched-BoM header showed assembled quantity 5 while
  the part quantities were for 2 boards. Set the assembled quantity to the number of boards you want built before paying.
