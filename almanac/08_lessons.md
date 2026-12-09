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
