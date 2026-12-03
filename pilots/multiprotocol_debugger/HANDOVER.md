# Multiprotocol debugger: handover

Written 2026-12-03 by Claude for Weymen Koo, to move this board out of the PCB-almanac project into its own
project. It covers what was asked for, what was designed and why, what was researched, how far it got, and what is
still wrong or unchecked. Nothing here has been built or bench-tested. **Neither board is fab-ready.**

## 1. Where everything is

| What | Where |
|---|---|
| All files for both boards | github.com/WeymenKoo/PCB_design_toolkit, branch **`archive/toolkit-v0.1`** |
| Full debugger ("MPD") | `pilots/multiprotocol_debugger/` on that branch |
| CAN-only spin-off | `pilots/can_usb_adapter/` on that branch |
| Requirements, decisions (57), session log (38 entries), status, lessons, environment | `pilots/multiprotocol_debugger/docs/01` to `06` |
| Calculations, pin maps, BoM | `pilots/multiprotocol_debugger/docs/MPD_design_workbook.xlsx` |
| Schematic PDF (7 pages, label-per-pin style) | `pilots/multiprotocol_debugger/docs/MPD_schematic.pdf` |
| Latest board | `pilots/multiprotocol_debugger/hardware/kicad/MPD_auto_r7.kicad_pcb` |
| Generator scripts (source of truth for the debugger) | `pilots/multiprotocol_debugger/gen/` (`design.py` holds every part and net) |
| Datasheet list with URLs (PDFs not in the repo) | `pilots/multiprotocol_debugger/docs/datasheets.md` |
| How Weymen wants PCBs done | `main` branch of the same repo: `almanac/` and the hw-1 to hw-8 skills |

## 2. What was asked for

Weymen, 2026-11-26 to 2026-12-03:

- One USB tool that does what J-Link/ST-Link and PCAN/IXXAT do, so he stops borrowing dongles and hunting adapters.
  Open tools are the goal; running the vendors' software is not.
- Debug: STM32/Cortex-M over SWD, plus ESP32, RISC-V and FPGAs over JTAG, plus USB-UART. Target logic 1.8 to 5 V.
  Connectors: 10-pin 1.27 mm Cortex, STDC14 (his Tag-Connect cable), 2.54 mm flying leads.
- CAN: two CAN FD channels, 1 Mbit/s nominal and 5 Mbit/s data, for DroneCAN and hobby work. gs_usb and SLCAN
  (DroneCAN GUI Tool on macOS only speaks SLCAN). DB9 on board, JST-GH 4-pin, screw terminal.
- Must survive CANH/CANL shorted to a battery pack up to 14S (58.8 V). Hardware listen-only switch.
- JLCPCB assembly, 0402 minimum, rework friendly, single-sided, test points on the bottom with labels, LEDs,
  enclosure in mind, deliberate-looking routing, layout preview before routing.
- 2026-12-02: "optimise for EMC, cost and functionality"; Claude makes the design decisions.
- 2026-12-03: board size is free; then "the USB debugger is a bit too complex... simplify it into chunks, a good CAN
  debugger. Just CAN to USB first." That produced the spin-off in section 7.

Out of scope for rev A: LIN, logic analyser, trace, USB high speed, CAN above 5 Mbit/s, CAN XL.

## 3. The design

```
USB-C -> CH334R hub -+-> RP2040 (free-dap CMSIS-DAP: SWD, JTAG, UART) -> 3x ISO6741 -> debug domain (GND_TGT)
                     +-> STM32G0B1 (gs_usb / SLCAN, 2x CAN FD)        -> 2x ISO1042 -> CAN domain   (GND_CAN)
Isolated power: SN6505B + Wurth 760390014 (1:1.3) + LDO per domain. 4 mm spacing on every barrier.
```

220 parts, 123 nets, 126 x 54 mm, 4 layers (L1 signal, L2 ground per domain, L3 power, L4 signal and test points),
all parts on top, 34 labelled test points on the bottom.

### Decisions that shape it (full log: `docs/02_decisions.md`)

| Decision | Reason |
|---|---|
| Two MCUs behind a USB hub, not one | JTAG was needed on day one and a merged debug + CAN firmware does not exist; Claude cannot bench-test firmware. Each half runs existing open firmware. |
| RP2040 running free-dap for debug | CMSIS-DAP v2 with SWD, JTAG and a serial port; works with OpenOCD, pyOCD, probe-rs, openFPGALoader |
| STM32G0B1CBT6 on the candleLight FD pin map for CAN | Dual CAN FD; candleLight FD firmware or CANnectivity (Zephyr board `candlelightfd`) should build for it |
| Two isolated domains (debug, CAN), not one USB isolator | One isolator would tie CAN ground to debug ground, which fails when the target sits at pack potential and CAN at chassis |
| ISO6741 isolators double as level shifters | 1.71 to 5.5 V both sides |
| SWDIO split into out, in and an active-low enable across the barrier | Direction must cross the barrier; isolator outputs default high, so active-low keeps the target buffer off at power-up |
| ISO1042 isolated CAN transceivers | +-70 V bus fault (19 % over a 58.8 V pack), 5 Mbit/s; ISO1044 is only +-58 V |
| SN6505B + transformer + LDO per domain, not a B0505S module | The module needs 20 mA minimum load (idle is 5.6 mA) and rises above 5.5 V |
| One 4 mm rule on all barriers | IEC 60664-1 worst case 2.6 mm x 1.2 fab tolerance = 3.1 mm, rounded up (designed for 72 V across a barrier) |
| Hardware listen-only: TXD = OR(MCU TX, enable, switch) | Cannot disturb a bus whatever the firmware does; recessive before firmware starts |
| No TVS fitted on CAN (footprint only) | Needs standoff above 58.8 V and clamp below 70 V; no such part found |
| Split 60.4 + 60.4 ohm termination with 4.7 nF, on a slide switch | No firmware dependency |
| Target power switch: from the target, or from the probe (about 3.0 V, limited to about 65 mA) | Isolators draw up to 17 mA, too much for some VTref pins |
| Pull-ups on nRESET, UART TX and the SWDIO enable at the RP2040 | RP2040 pins reset with pull-downs; the target would be held in reset while the probe boots |
| Vias 0.45 / 0.2 mm; clearance 0.127 mm | JLCPCB's smallest no-surcharge via; inside the 0.09 mm multilayer minimum |

### Main parts (LCSC numbers as used in `design.py`)

CH334R C4154405 (stock not checked) · RP2040 C2040 · W25Q64JVSSIQ C179171 · STM32G0B1CBT6 C2847904 ·
ISO6741DWR C5216432 · ISO1042BDWR C2671499 · SN6505BDBVR C74518 · Wurth 760390014 (DigiKey, consigned) ·
LDL1117S33R C435835 · LDL1117S50R C970558 · USBLC6-2SC6 C7519 · SN74LVC1G125 C23654 · SN74LVC1G07 C7829 ·
SN74LVC1G332 C43368 · B5819WS C22624 · 12 MHz crystal C9002 · USB-C HRO TYPE-C-31-M-12 C165948 ·
JST-GH SM04B-GHS-TB C20584968 · 2N7002 C8545 (number from memory, unverified).
No number yet: 8 MHz crystal, BCX53, MMBT3906, switches, DB9, headers, most passives.

### Numbers

- USB budget: worst case 493 mA of 500 mA (about 7 mA margin). Several loads are estimates.
- CAN: ISO1042 loop delay 215 ns max against a 200 ns bit at 5 Mbit/s, so transmitter delay compensation is required.
- Debug speed ceiling through the isolators: roughly 6 to 7 MHz.

## 4. How far it got

| Stage | State |
|---|---|
| Requirements | Frozen (`docs/01_requirements.md`) |
| Calculations | Done in the workbook (power, isolation, timing, thermal); some inputs are estimates and marked |
| Schematic | Electrically complete; KiCad's netlist equals the generator's netlist. **Drawn with a global label on every pin, which Weymen rejected** as a style |
| Placement | His approved v2, then widened by 6 mm for the RP2040 |
| Routing | **r7: 3 connections open** (`DBG_NRST`, `DBG_TCK`, `DBG_TDO` at RP2040 pads 18, 14, 17). 0 clearance, isolation or keep-out violations in KiCad 7 DRC |
| KiCad 10 ERC and DRC | Not run on the current schematic or on r7 |
| Firmware, enclosure, independent review, bring-up plan | Not started |

Routing history: 70 open (own lattice router) → 54 → 13 (KiCadRoutingTools; withdrawn, 264 vias inside pads) → 12
→ 7 → 3. Why the last three fail: the RP2040's 0.4 mm-pitch pads sit off the router's 0.1 mm grid, so neighbouring
escapes collide; the router's fan-out tool only reserves exits for 25 of the 45 pins asked for. Rotating the chip,
shorter or narrower stubs, under-package vias and aggressive rip-up were all tried and measured worse.

Known defects on r7 beyond the 3 open nets: 25 signal vias inside R/C/IC pads, 14 pads too close to the board edge
(slide switches, JST-GH mounting pads), 4 of 6 differential pairs routed uncoupled in earlier passes and not
re-checked, results vary by about 4 connections from run to run, and the routing does not have the even-pitch look
he asked for.

## 5. Open items (from `docs/04_status_and_open_items.md`)

High
- free-dap needs a board patch: drive GP10 low while the probe drives SWDIO. Without it SWD does not work.
- free-dap's JTAG is less tested than its SWD (its author's statement). JTAG was the reason for this architecture.
- Nothing can be bench-tested by Claude; the first article is the test.

Medium
- Confirm a dual-channel CAN firmware builds for this pin map, and that it offers SLCAN as well as gs_usb.
- USB budget margin of 7 mA.
- Transformer winding creepage against the 4 mm rule not confirmed.
- Pins not read from the datasheet PDF: BCX53, USBLC6, 74LVC1G125/07, and the full STM32 and RP2040 symbols.
  (ISO1042 pin 11 was wrong from memory once; it is VCC2.)
- LDL1117S50 dropout at 150 mA: about 0.3 V needed, 0.32 V available at 4.4 V VBUS.
- Missing JLCPCB numbers (above).

Low
- 19 % bus-fault margin at 58.8 V: not for 16S packs. Probe-powered target rail is about 3.0 V, not 3.3 V.

## 6. What was researched

- **Firmware:** free-dap (RP2040 CMSIS-DAP), candleLight FD (linux-automation), CANnectivity (Zephyr), candleLight_fw
  (mainline said STM32G431 unsupported at the time), DroneCAN GUI Tool (SLCAN on every OS, SocketCAN on Linux only).
  The candleLight FD pin map was confirmed against Zephyr's `candlelightfd.dtsi`: FDCAN1 on PD0/PD1, USB on
  PA11/PA12, LEDs on PA3/PA4 active low, transceiver enable on PA15 active low, 8 MHz crystal, 60 MHz CAN clock.
- **Isolation:** IEC 60664-1 by TI's voltage-block method (SLUAAR5, SLUP419), cross-checked with IPC-2221B;
  calculator in `tools/iec60664_calc.py`.
- **Routers:** Freerouting 2.6.0 stalled at about 20 unrouted and cannot hold a pitch. An own lattice router gave the
  look but no rip-up. KiCadRoutingTools v0.17.4 (MIT, rip-up) did most of the work; its defaults allow via-in-pad and a
  200,000-iteration search cap that looks like a full board. Working order: IC fan-out, plane vias, signals, cleanup.
- **Fab:** JLCPCB no-surcharge via 0.45/0.2 mm; 4-layer JLC04161H-7628 stack (0.2 mm prepreg, er 4.6).
- **Environment:** vendor datasheet sites are blocked from the cloud sandbox; LCSC copies or his Mac's browser work.
  KiCad 7 headless in the sandbox, KiCad 10 on his Mac.
- 48 process lessons are in `docs/05_toolkit_lessons.md`; the ones that generalise are now in the almanac.

## 7. The spin-off: CAN FD to USB adapter

His simplification on 2026-12-03. One CAN FD channel, **not isolated**, STM32G0B1 + TJA1051T/3, same candleLight FD
pin map, listen-only switch on the transceiver's silent pin, switchable termination, DE-9 and JST-GH, 66 x 34 mm,
4 layers, 58 parts. Schematic drawn in his style from blocks (4 sheets).

State: **ready to route.** Netlist matches intent (29 nets), 0 required failures against his schematic standard,
5 % label-only pins, 58 of 58 parts placed with 0 courtyard or clearance errors, 34 local tracks and 14 decoupling
vias. Open: routing (96 connections), silkscreen, ERC on KiCad 10, USB pair width (estimate 0.234 mm at 0.15 mm gap,
not confirmed with JLCPCB's calculator).

Checked against sources: STM32G0B1 LQFP48 pin numbers (ST DS13560 table 12), TJA1051T/3 pinout and ratings (NXP),
pin map (Zephyr), part numbers C38695 and C2682775. **Not re-read:** USBLC6, LDL1117, crystal pad order, NUP2105L,
JST-GH pin order. Unchecked firmware points: BOOT0 depends on an option bit on STM32G0; PD0/PD1 share UCPD functions.
Risk: the transceiver needs 4.5 V and runs straight off USB VBUS.

Rebuild: on the archive branch, `python3 -m hwkit build pilots/can_usb_adapter/board.py` (needs KiCad 7+).

## 8. Claude's recommendations for the new project

These are opinions, not decisions he has made.

1. **Decide the shape first.** Either finish the full isolated two-MCU tool, or build it as chunks (CAN adapter,
   then a debug probe, then isolation). He asked for chunks; the CAN adapter is the nearest thing to a finished board.
2. **Prove the firmware before any more layout.** Patch and run free-dap on a Pico with the SWDIO-enable line, and
   build the CAN firmware for a G0B1 board, including SLCAN. Both top risks are firmware, and both are cheap to test.
3. **Redraw the debugger schematic in his style** before review. The current one is correct but he rejected the form.
4. **Do not keep tuning the router on the RP2040.** Either hand-place and hand-escape that chip as one cell, or
   route those nets by hand. Note his stated preference to avoid QFN and BGA; the RP2040 only comes in QFN, so the
   debug MCU choice is worth revisiting (alternatives were not researched).
5. Read the remaining pinouts from the PDFs, then run ERC and DRC in KiCad 10 on his Mac.
6. Recheck the USB power budget with measured or datasheet currents; 7 mA of margin on estimates is not a margin.
7. Write the bring-up plan and test plan before ordering; order 5, populate 2.
