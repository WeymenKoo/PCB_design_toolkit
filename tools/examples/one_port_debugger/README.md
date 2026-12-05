# One-port debugger: schematic (rev D)

> AI-generated (Claude, 2026-12-05), not yet reviewed by Weymen. Gates below are automated, not a design review.

One USB-C to the laptop; isolated (60 V system, 48 V nominal) ARM 20-pin JTAG/SWD, UART/ESP32, CAN FD and a
switched power output. Plan and decisions: [Rev C plan](https://claude.ai/artifact/MGTUejGxWduuw3UMfSAnxc) (from an
external review of rev B), earlier [hardware plan](https://claude.ai/artifact/K27H3Wt4ZDrReNoXcN9x8i).

Rev C (Weymen's decisions, 2026-12-05): the one-port requirement is dropped. J801 is an ARM 20-pin 2x10 shrouded
right-angle header with the strict SEGGER J-Link pinout (pin 1 VTREF sensed only, pin 19 switched 5 V, 14/16/18/20
grounded); CAN 2x2, UART/ESP32 2x3 and power 2x2 headers. Power-out is a firmware interlock: the switch only
requests, the RP2040 drives PWR_EN when VTREF reads under 0.3 V. 100 mA shared target budget (one TPS2553 ahead of
both outputs). JTAG (TDI GP16, nTRST GP0, TDO GP17) and SWO need the debugprobe fork. VBUS capacitance cut under
10 uF (about 5.9 uF plus the TEA module's input). TUSB2036 NPINT = 11.

Rev D (2026-12-05, Weymen approved all seven fixes from a checked external review of rev C): DPDT termination
switch (C&K JS202011JCQN) so "off" opens both legs and removes the 4.7 nF from CANH; TUSB2036 BUSPWR low
(bus-powered: all power comes from host VBUS); JP801 solder jumper (default open) between +5V_OUT and J801 pin 19;
R401 preload 240 ohm 1206 (TEA minimum load is 10 % = 20 mA); RTCK stays unconnected (a target output, never grounded
here); GP15/TMS note and debug MCU title corrected; USB current budget on sheet 5.

Build: `cd tools && python3 -m hwkit build examples/one_port_debugger/board.py`. Output: `docs/one_port_debugger_schematic.pdf`.

## Sheets

| Sheet | Contents |
|---|---|
| 1 Top | Block diagram (sheet symbols wired port to port; PWR_REQ/PWR_EN by name), ground legend, M2 holes, fiducials |
| 2 USB input and isolator | USB-C (GCT USB4105), USBLC6, ADuM3160 (24 ohm both sides), 1 uF + 100 nF on VBUS |
| 3 USB hub | TUSB2036 bus-powered 2-port hub (BUSPWR low), NPINT = 11 (ports permanently attached), 6 MHz crystal |
| 4 Isolated supplies | Tool: SN6505B (4.7 uF in) + Wurth 750315371 + TLV75533. Target (optional): TRACO TEA 1-0505E + TLV75533 |
| 5 Powered output | TPS2553 100 mA budget limiter (210k), request switch and LED, two TPS22950C output switches on PWR_EN, USB current budget |
| 6 Debug MCU | RP2040 + GD25Q16E; OEN probe GP12-15, TDI GP16, nTRST GP0, TDO/SWO GP17, PWR_REQ GP11, PWR_EN GP2, VTREF ADC GP26 |
| 7 Target interface | LVC2T45 x3 + LVC1T45 at VTREF (TDI/nTRST added), UMH3N reset and ESP32 auto-boot, pulls, VTREF sense (read only) |
| 8 Target connectors | 3x TPD4E1U06, test points, J801 ARM 20-pin SEGGER (pin 19 5 V via JP801, default open), J802 UART/ESP32 2x3, J803 power 2x2 |
| 9 CAN MCU | STM32G431RBT6 (CANnectivity), 8 MHz, SWD/NRST test points, LEDs |
| 10 CAN bus | TCAN1042HGV, split termination switched on both legs (DPDT), NUP2105L (DNP), J1001 CAN 2x2, J1002 JST-GH 4 (DNP, 5 V by jumper) |

## Gates (2026-12-05)

All required gates pass: 0 unrouted, KiCad netlist = intended (132 nets, 0 mismatches), 181/181 parts numbered, STANDARD rules 0 failed,
26 % label-only pins (limit 30 %), decoupling median 46 mm, 0 overlaps on all 10 sheets.
**ERC not run** (needs KiCad 8+; run in KiCad 10 on the Mac).

## Firmware (debugprobe fork)

Patch on raspberrypi/debugprobe master (2 Oct 2026), built with pico-sdk 2.3.0, `PICO_BOARD=onetool`: board file,
JTAG (CMSIS JTAG_DP bit-banged through SIO, PIO SWD engine unloaded in JTAG mode), SWO UART (PIO receiver on pio1 +
DMA, behind a CMSIS Driver_USART0), SWDIOEN inverted at the pad for the LVC1T45 DIR (active high), power-out
interlock task. Builds clean (stock debug_probe build too); **not run on hardware**. Patch and UF2 are in the
project files (`mpd/one_port/firmware/`), not in this repository.

## Part numbers (2026-12-05)

Every BoM part (181) carries Manufacturer, MPN and LCSC/JLCPCB numbers as hidden symbol fields, looked up on
jlcpcb.com/parts. `docs/bom.csv` lists them; `docs/bom_jlcpcb.csv` is the JLCPCB assembly upload. Changes the lookup
forced: slide switches on their real footprint (C&K JS102011SAQN, was PCM12); 8 MHz crystal now a 3225 part
(TAXM8M4RDBCCT2T, the old ABM3B MPN was 5032); 6 MHz hub crystal YXC X49SM6MSD2SC (HC-49 SMD: no 6 MHz crystal
exists in 3225); RUN LED yellow-green (KENTO yellow had 106 in stock). Passives and LEDs are JLCPCB-stock parts
(UNI-ROYAL, FH, KENTO are not on DigiKey; Samsung and YAGEO are).

## Open before layout

1. TPS2553DBVR: LCSC C55266 in stock, DigiKey 0 until the 14 Dec 2026 restock. At 210k the limit is 110/130/150 mA;
   at the 150 mA corner the estimated USB draw is ~470 mA (sheet 5 budget): measure at bring-up. (The base TPS22950 that would reach 100 mA exists
   only in WCSP; the SOT-23 part is the C variant, 0.5 A minimum.)
2. Wurth 750315371: JLCPCB lists it (C5184247) with 0 stock, so it is a DigiKey part to hand-fit or consign. Pin map is
   inferred from the drawing labels. SN6505B is 0 at DigiKey until the end-December restock.
9. 8 MHz crystal TAXM8M4RDBCCT2T has 250 ohm ESR: check the STM32G4 HSE gain margin (AN2867) before layout.
3. TUSB2036 EEDATA/GANGED level and the 6 MHz crystal drive resistor: TI's pin table is not explicit. Crystal part TBD.
4. TEA 1-0505E is unregulated and TRACO gives no load-regulation number: measure +5V_TGT_RAW at 20 mA and 120 mA against
   TPS2553 VIN 6.5 V max. Its input capacitance counts towards the USB 10 uF limit.
5. ARM 20-pin pin 19: JP801 open by default (original ARM pinout has DBGACK there). Close only for SEGGER-pinout targets.
10. DPDT JS202011JCQN: JLC C221665 in stock; DigiKey lists it (2094299 family) but stock not read (bot check).
11. Pre-enumeration draw ~200 mA exceeds USB's 100 mA unconfigured limit (hosts tolerate it; most probes do the same).
6. Headers: 2x10 shrouded RA (e.g. Sullins SBH11-PBPC-D10-RA-BK, DigiKey stock), 2x2 and 2x3 RA: DigiKey only.
7. BOOTSEL C318884 is JLC Basic but not sold directly at DigiKey (his pick, outside the both-sites rule).
8. Pin-number sources: ADI, TI, GigaDevice, TRACO, SEGGER pages read through WebFetch (paraphrased text); confirm by eye.
