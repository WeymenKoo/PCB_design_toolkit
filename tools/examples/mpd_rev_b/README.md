# Multiprotocol debugger rev B: schematic

> AI-generated (Claude, 2026-12-03), not yet reviewed by Weymen. Gates below are automated, not a design review.

Rev B replaces the rev A debug half (RP2040 + free-dap, needed a firmware patch) with an FT2232HL MPSSE probe driven by
**stock OpenOCD** (`interface/ftdi/steppenprobe.cfg`), and adds a second CAN FD channel following candleLight FD.
Build: `cd tools && python3 -m hwkit build examples/mpd_rev_b/board.py`. Output: `docs/mpd_rev_b_schematic.pdf`.

## Where each part comes from

| Block | Source | Licence |
|---|---|---|
| USB-C, CH334R hub (port 1 FT2232H, port 2 G0B1), 3.3 V LDO | pilot 1 (rev A) | his |
| FT2232HL pin map, SWD/JTAG steering signals, LEDs | steppenprobe (diegoherranz) | CERN-OHL-1.2 |
| Isolation 3x ISO6741, target side at VTGT, target connectors | rev A, changed for FT2232H signals | his |
| STM32G0B1 + 2x FDCAN pin map (PD0/PD1, PB0/PB1, EN PA15/PB2) | candleLight FD (linux-automation) | CERN-OHL-1.2 |
| ISO1042 x2, listen-only 1G332, split termination, DE-9/JST-GH/screw | rev A, duplicated | his |
| SN6505B isolated supplies, target current limit | rev A | his |

CERN-OHL-1.2 asks derived hardware to keep the licence and credit the source: keep this table and the notices in the
schematic text when publishing.

## Changes from rev A

- RP2040 + flash + free-dap removed; FT2232HL (C27882), 12 MHz crystal, 12k 1 % REF, ferrite-filtered VPHY/VPLL. No EEPROM:
  enumerates as 0403:6010, no unique serial (fine for one probe per PC).
- Probe-side steering (1G125/1G126/1G08) so only one direction-switched buffer sits on the target side. Unlike
  steppenprobe, the target-side buffers run from VTGT, so 1.8 V targets read correctly (steppenprobe's 3.3 V inputs do not).
- Second CAN channel (CAN2) identical to CAN1.
- Target current limit 10 ohm -> 13 ohm (65 -> 50 mA) to keep the USB budget positive; see open items.

## Gates (2026-12-03)

All required gates pass: 0 unrouted, KiCad netlist = intended (124 nets, 0 mismatches), STANDARD rules 0 failed,
8 % label-only pins, decap median 35 mm (8 caps > 100 mm, CAN LDO outputs). **ERC not run** (needs KiCad 8+; run in
KiCad 10 on the Mac).

## Open before layout

1. FT2232H supply current not read from the datasheet (vendor sites blocked here). USB budget assumes ~70 mA.
2. LCSC numbers missing for 1G126, 1G08, switches, connectors and all passives (assign at the hw-7 BOM step).
3. CH334R pin numbers taken from KiCad's library, not the WCH datasheet. 1G332 pinout from TI, custom symbol.
4. Debug firmware becomes OpenOCD-only: no CMSIS-DAP, so pyOCD and probe-rs need the FTDI backend or do not work.
5. Transformer 760390014 is consigned (DigiKey). TJA1051/14S survival (D2) stays a spin-off question: ISO1042 is +-70 V.
6. Sheet 3 steering logic is dense; readable but worth a manual tidy in KiCad.
