# Projects

One entry per board. Add a new entry at the end of every project (see `CLAUDE.md`).

### FoC motor controller (KiCad, his) `[measured 2026-12-03]`
6 layers, 70 × 70 mm, 212 parts, DRV8323 gate driver, CAN FD. 100 % 0/45/90 routing, vias 0.55/0.25, 38 test points
on top without labels, 33 parts on the bottom. Schematic 27 % label-only pins, decoupling median 49 mm, 8 diagonal
wires (the only required-rule failure).

### PCB heart (KiCad, his) `[measured 2026-12-03]`
4 layers, 60 × 53 mm, 64 parts, WS2812B-2020 LEDs, USB-C. 0603/0805 hand-solder footprints, vias 0.6/0.3, test points
mostly bottom, unlabelled.

### Sound-reactive lights (KiCad, his) `[measured 2026-12-03]`
2 layers, ESP32-C3, 132 SK6805 LEDs, 01005 capacitors (below his 0402 house minimum: a project choice). Placed, not
routed. Schematic 1 % label-only pins.

### Power board rev 3 (Altium, his) `[measured 2026-12-03, altium-monkey]`
129 components, 279 nets, 2434 tracks, 612 vias, 20 net classes, 46 rules. TPS5450 and LM5146 bucks, e-fuses.

### Pilot 1: multiprotocol debugger (KiCad, Claude) — frozen
Isolated SWD/JTAG + UART + 2 × CAN FD, RP2040 + STM32G0B1 behind a USB hub, 126 × 54 mm, 4 layers. Frozen at routing
pass r7 with 3 open. Taught most of `08_lessons.md`; its schematic is the main entry in `03_dislikes.md`.
Files: branch `archive/toolkit-v0.1`, `pilots/multiprotocol_debugger/`.

### Pilot 2: CAN FD to USB adapter (KiCad, Claude) — ready to route
`[stated 2026-12-03]` "A good CAN debugger. Just CAN to USB first." STM32G0B1 + TJA1051T/3, candleLight FD pin map,
listen-only switch, switchable termination, DE-9 + JST-GH, 66 × 34 mm, 4 layers, 58 parts. Built end to end by
`hwkit build`: netlist 0 mismatches, 0 required rule failures, 5 % label-only pins, 58/58 placed, 0 courtyard or
clearance errors. Open: routing, silkscreen, ERC on KiCad 10, fab-confirmed impedance.
Generator: `tools/examples/can_usb_adapter/board.py`. Generated files: branch `archive/toolkit-v0.1`.

### Multiprotocol debugger rev B (KiCad, Claude) — schematic drafted, not reviewed
`[stated 2026-12-03]` Compose from open designs. Debug half from steppenprobe (FT2232HL MPSSE, stock OpenOCD config,
no custom firmware), CAN half from candleLight FD (STM32G0B1, 2 × FDCAN), isolation and power from pilot 1. Both
sources CERN-OHL-1.2: keep the credits. 7 sheets, 193 parts: netlist 0 mismatches, 0 required rule failures,
8 % label-only pins. Open: FT2232H current (USB budget), LCSC numbers, ERC on KiCad 10, layout.
Generator: `tools/examples/mpd_rev_b/board.py`, notes in its `README.md`.

### One-port debugger (KiCad, Claude) — schematic rev D, not reviewed
2026-12-04. Redirect of the MPD to a ~$50 tool for student firmware teams: one USB-C, one target port (SWD + UART
+ CAN FD), isolated for 60 V. ADuM3160 + TUSB2036 hub; RP2040 debugprobe (stock firmware, QFN accepted for this
project); STM32G431 CANnectivity (candleLight has no G4 target; G0B1 failed DigiKey stock); TCAN1042HGV. Project
choices: right-angle connectors, isolated builds only, 3D-printed case, hobby 1x7 always fitted, other headers
optional; target supply an optional hand-soldered TRACO TEA 1-0505E (1 W, 200 mA). Taught: the both-sites sourcing
rule, read JLCPCB directly, check module drawings. Rev A schematic rejected ("trash"); rev B redrawn to the
benchmark on 10 sheets (top block diagram, one frame per block), same netlist, BOOTSEL = LCSC C318884 (his pick). Files: `tools/examples/one_port_debugger`; plan
https://claude.ai/artifact/K27H3Wt4ZDrReNoXcN9x8i. Rev C (2026-12-05, from an external review he
pasted): one-port dropped; ARM 20-pin SEGGER header plus 2-row CAN/UART/power headers, firmware power-out interlock
(VTREF < 0.3 V), 100 mA shared budget (TPS2553), debugprobe fork for JTAG + SWO, VBUS under 10 uF. Plan
https://claude.ai/artifact/MGTUejGxWduuw3UMfSAnxc. Rev D (2026-12-05): a second external review checked claim by claim (5 held, 2
wrong); he approved the seven fixes: DPDT termination, hub bus-powered, pin 19 jumper, TEA preload kept at 20 mA,
RTCK left open, notes, USB budget on sheet 5.

### Wiring Hub and power distribution (Altium, his, UBC AeroDesign 2023-24) `[stated, show-and-tell]`
Carrier for a CubeOrange plus a 16.4 V → 5 V, 10-15 A ISL8117A synchronous buck on **2 layers** (JLCPCB cost, no
controlled impedance), dual battery input with reverse-polarity protection and MOSFET ideal-diode ORing, servo tail
module, daisy-chained battery pass-through. Worked; 5th overall. His retrospective: no FMEA, no system test plan,
fuse as a single point of failure, cost never optimised, other subteams not brought along.

### Power Monitor CAN (his, AeroDesign) `[stated]`
0.5 mΩ shunt + INA214, 20k:2k voltage divider, MCP2551 CAN. Built to bring CAN into the avionics.

### Simple Flight Controller (his first PCB) `[stated]`
4 layers, BNO055 IMU, barometer, reverse-polarity protection, COTS regulator, state machine with attitude logging.

### Project Z power and control units (co-op, not his design) `[stated]`
Bring-up, revision mods tracked in change logs, LM5069 hot-swap design (18-60 V, 10 A), EMC campaign (conducted,
radiated, EFT, ESD), design review that produced his review checklist.

### DC electronic load (his) `[stated]`
Two paralleled MOSFETs in linear mode, 150 W, forced air. Linear-mode paralleling needs per-FET degeneration or
feedback (thermal runaway in current sharing).

### FoC motor controller (KiCad, his) — design notes `[stated, logbook]`
STM32G431, ISC030N10NM6 inverter with DRV8323, LM5069 input protection, four-tier hardware e-stop, DC-link bulk
capacitance, brake-chopper analysis, connector architecture. Notes are in `skills/hw-1-planning/references/notes/`.

### Glowstick V4 wristband (KiCad, his) — project template `[2026-12-09]`
ESP32-C3-MINI-1, ICS-43434 I2S mic, ICM-42670-P, 8x8 WS2812B-2020, 1S LiPo with USB-C charging. His split of the work
`[stated]`: "Template only ... I will personally draft the schematic and PCB layout. But everything else, you do."
Claude prepared the KiCad project: local library (41 symbols with Manufacturer / MPN / LCSC and a `JLC_Checked` field,
25 footprints, 3D models), numbered A3 sheets with title blocks and note frames, JLCPCB rules, outline with mounting
holes and fiducials, design-notes and change-log templates, a BoM-tool CSV to confirm part numbers. Project choices
(this board only): ICs and sensors on JLCPCB and DigiKey.ca, passives / LEDs / connectors JLCPCB-only allowed; 4-layer
1.0 mm only if it costs no more than 1.6 mm (price not confirmed); 38 x 44 mm. Files: his project folder
`hardware/V4` (not in this repository). No circuit drawn yet.
Later the same day `[stated]`: "cook the schematic. using the references in the almanac", with one of his own KiCad
client-review schematics as a look reference (signal-flow top sheet, big sheet titles, note boxes with a legend; the
files stay on his machine). Rev A1 drawn with the drafter straight from the project library: 5 sheets, 165 parts,
parity 0 differences, 8 % label-only pins, decoupling 33 mm median, 0 overlaps; no KiCad ERC (KiCad 7 CLI has none).
Project choices (this board only): LED rail "direct from cell + pfet, but run a sim" (ngspice: 100 nF gate-to-drain
soft start is mandatory, 8.8 A inrush without it, 0.23 A with it); IMU LSM6DS3TR-C, "we dont really need sth accurate"
(pads also take ICM-42670-P); colour sensor on I2C, no IR, no motor. The drawing script is `hardware/V4/tools/draw_schematic.py`.
Floorplan r1 `[2026-12-09]`, by timer at his request: "begin PCB layout (double sided), and flooroplanning ...
ideally the top is LEDs, and minimal parts, bottom is other passoives and usb and esp32". Project choice (this board
only): two-sided assembly, LED matrix and its capacitors on top, the other 64 parts on the bottom. Delivered as a copy
(`Glowstick_V4_auto_r1.kicad_pcb`), nothing routed: DRC 0 clearance / courtyard / keep-out, 418 unconnected, silkscreen
not done; check-pcb 0 required failures. Waiting for his answers in `docs/FLOORPLAN_r1.md` (antenna margin, colour
sensor on the top face, side buttons, cell connector or solder pads, height).
Placement r2 `[2026-12-09]`, after his review of r1 `[stated]`: "we can make the board slightly longer perhaps for the
antenna. Color sensor I still want a footprint in, find it. Buttons should be side facing. Tidy the small parts. Make
sure the mounting holes are concentric with the corner fillet. I plan to use those to hold the enclosure assemblies
together. Tidy up everything". Done on a copy (`Glowstick_V4_auto_r2.kicad_pcb`): 38 x 48 mm, M2 holes on the 4 mm
fillet centres, Omron B3U-3000P side buttons, VEML6040 footprint from the Ultra Librarian file he supplied, loose
passives in rows and columns per block, test points on a 1 mm grid. DRC: only the 418 unconnected. Still unrouted.
Rev A4 and placement r3 `[2026-12-09]`, his words `[stated]`: "use my ultralibrarian to get all the models and footprints and
symbols you need, make sure to read stock", "replace the old sensor to this VEML3328", "then continue to decoupling
layout". Stock read for all 28 BoM lines on jlcpcb.com (all over 1000 after two swaps: WS2812B-2020 C965555 at 0 ->
WS2812B-2020-V6 C52917434, same pin table and pads, rated from 3.3 V; JST S2B-PH-SM4-TB C295747 at 0 -> XYECONN copy
C54582899, drawing not seen). VEML3328 (C509073): same pins, address and land pattern as VEML6040 (Vishay 84968 Fig. 9).
Decoupling local layout on `Glowstick_V4_auto_r3.kicad_pcb`: the LED chain now starts top-left so the VDD pins of each
row pair face each other across a gap; one capacitor per column in those four gaps with a 1.45 mm stub to each pin and a
ground via below its GND pad (32 identical cells); 14 more stubs and 14 vias for the bottom ICs and the sensor; 28 VLED
via sites reserved. Five bottom ICs and the cell connector moved clear of the via rows. DRC: only 294 unconnected;
check-pcb 0 failures. Open: how VLED and LED ground reach the matrix (plane and vias, or top-layer buses per gap).
Rev A5 `[2026-12-09]`, his words `[stated]`: "I would do 4 layers with the inner 2 be solid ground layer. For battery,
sure, lets do solder pads as long as the circuitry is safe. We need some form of failsafe to protect battery from fire",
then "BQ21040 with NTC, fuse, reverse-polarity FET, and a mandatory protected cell. I plan to buy a generic 1s liion for
small electronics. Use PTC". Drawn on sheet 2: BQ21040DBVR (C202311) with a Murata 10 k NTC on TS, 212 mA from two 5.1 k
in parallel (remove one for 106 mA), Littelfuse 1206L110 PTC at the + pad, AO3401A reverse-polarity FET with its gate at
GND, cell pads 5 mm apart. Record: `docs/BATTERY_SAFETY.md` with a bench list. Not on the board yet: where the cell
sits (the NTC must touch it) is his to decide. Ultra Librarian 3D models he supplied (VEML3328, LSM6DS3TR-C,
B3U-3000P) attached; footprints kept after comparing pads.
Placement r4 and rev A6 `[2026-12-09]`, his words `[stated]`: "cell will sit at the PCB bottom, separated by an
insulating tape between the bottom components and the battery". The only flat space is between the module can and the
USB-C leads: a cell zone of 30.5 x 21.6 mm (20 x 30 mm class, about 250 to 350 mAh, not the 400 to 500 mAh first
planned). Acted on: charge current default 106 mA (second Rset resistor placed, not fitted); charger, its parts and
the charge LED moved to the USB end, out from under the cell; thermistor in the middle of the zone; pads, fuse and
reverse FET in a strip beside the cell's lead end; L3 a second ground plane. DRC: only 300 unconnected. Told him a
stiff insulating sheet is needed, not tape alone. Open: whether the smaller cell is acceptable.
Placement r5 and rev A7 `[2026-12-09]`, his words `[stated]`: "tp is only for dev, so its ok for battery to be over the
esp32, over the tps, and over the usb", then "go with A" (cell over the module, not over the USB-C). Cell zone 30.5 x
33.9 mm (503030 class, about 500 mAh), charge current back to 212 mA. The cell now sits about 2 mm above the
thermistor (needs a 2 mm thermal gap pad), needs a 1 mm foam strip at the USB end, adds about 1 mm of thickness, and
its foil is 0.9 mm from the antenna strip: range to be measured. DRC: only 300 unconnected. Next stage: routing.
MCU question `[2026-12-09]`: he asked whether a jellybean MCU would be wiser, and said `[stated]` "I dont really plan
to use the wireless feature ... this thing just needs to look cool in a club, at a rave, at a party. A preprogrammed
firmware works". JLCPCB that day: module $3.12 / $2.21 at 100; bare ESP32-C3FH4 $2.19 / $1.50 (10,020 in stock);
RP2040 $1.09 / $0.86 (51,095); STM32C071K8T6 17 in stock. Offered the bare chip without antenna; his decision
`[stated]`: "honestly its not worth it, just keep what we have for now, and proceed". Routing stage 1 on
`Glowstick_V4_auto_r6.kicad_pcb`: the LED matrix on the top layer (VLED bus per supply gap and a side trunk, ground
bus per ground gap with 35 stitching vias, 63 data links). DRC 0 errors, 142 unconnected.
Routing stage 2 on `Glowstick_V4_auto_r7.kicad_pcb`: VLED feed on the bottom (0.5 mm, 13.3 mm), LED data in, USB as a
coupled pair 0.234 / 0.15 mm (19.7 mm) and both CC lines; every right-angle bend chamfered (0 bends sharper than
135 degrees); U201 turned a quarter turn at his suggestion for straight flow-through. DRC 0 errors, 127 unconnected.
Open: U201 pin 5 (VBUS) is enclosed by the two data lines and cannot leave on the bottom layer (top is the matrix,
both inner layers ground); three options put to him for the power stage.
Clean-up at his request: one project (`Glowstick_V4.kicad_pcb` is the routed board, template in `tools/`), bodies for
fuse, USB-C and LEDs (two stand-ins), 13 designators plus PWR / MODE / BAT+ / BAT- on the bottom silkscreen; merged to
`WeymenKoo/Glow_Stick` main (PR 1). He closed the task there "until i come back refining this".
Rev A8 (same day): he rejected the routing; all tracks and vias removed, he routes by hand. LED matrix spread to
4.5 x 5.2 mm pitch (x 3.25 to 34.75, y 6.8 to 43.2), buttons at y 16 / 32 on one edge, mounting holes removed for a
snap-fit enclosure (not designed yet). DRC 0 errors, 424 unconnected. Merged as Glow_Stick PR 2.
Snap-fit edge (same day): USB-C overhang 1.3 mm, two button notches, two locating notches, hook lands; rows 4.9 mm,
matrix centred. LED count study (first-order optical model): 6 x 6 = 36 LEDs recommended against 64, not applied,
awaiting his choice. Enclosure concepts written (two-shell pebble with under-body ribbon). Glow_Stick PR 3.
Rev A9 (same day): 36 x WS2812B-2020-V6 on four rings (17, 12, 6, 1), six LED capacitors on the bottom, no fiducials,
12 mm corners, white board. Budget CAD 250 for six units: two-sided JLCPCB assembly does not fit; bottom-only assembly
with hand-soldered LEDs might. Waiting for his routing, then panel and a real quote. Glow_Stick PR 4.
