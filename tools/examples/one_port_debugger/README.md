# One-port debugger: schematic draft (rev A)

> AI-generated (Claude, 2026-12-04), not yet reviewed by Weymen. Gates below are automated, not a design review.

One USB-C to the laptop; one target port carrying SWD, UART and CAN FD; isolated for a 60 V (48 V nominal) system.
Plan and decisions: [hardware plan](https://claude.ai/artifact/K27H3Wt4ZDrReNoXcN9x8i). Supersedes `mpd_rev_b` as the
build target (rev B stays as a reference).

Build: `cd tools && python3 -m hwkit build examples/one_port_debugger/board.py`. Output: `docs/one_port_debugger_schematic.pdf`.

## Blocks

| Sheet | Contents |
|---|---|
| 2 USB isolator and hub | USB-C (GCT USB4105), USBLC6, ADuM3160 (24 ohm both sides), TUSB2036 self-powered 2-port hub, 6 MHz |
| 3 Isolated supplies | Tool: SN6505B + Wurth 750315371 + TLV75533. Target (optional, hand-soldered): TRACO TEA 1-0505E + TLV75533, two TPS22950C switched outputs (3.3 V on VTGT, 5 V to JST-GH pin 1 by jumper) |
| 4 Debug MCU | RP2040 + GD25Q16E, debugprobe PROBE_IO_OEN pin map (GP12-15), reset GP1, UART1 GP4/5, RTS/DTR GP9/10 |
| 5 Target interface | LVC2T45/LVC1T45 at VTGT, 47 ohm, TPD4E1U06, UMH3N reset and ESP32 auto-boot, STDC14, hobby 1x7, ESP-Prog 2x3, JST-GH 6 |
| 6 CAN | STM32G431RBT6 (CANnectivity, mks_canable_v20 pin map), TCAN1042HGV, switched split termination, 2 x JST-GH 4, terminal |

## Gates (2026-12-04)

All required gates pass: 0 unrouted, KiCad netlist = intended (124 nets, 0 mismatches), STANDARD rules 0 failed,
9 % label-only pins, decoupling median 54 mm. **ERC not run** (needs KiCad 8+; run in KiCad 10 on the Mac).

## Open before layout

1. Wurth 750315371 pin map is inferred from the drawing labels; SN6505B is 0 at DigiKey until the end-December restock.
2. TUSB2036 EEDATA/GANGED level and the 6 MHz crystal drive resistor: TI's pin table is not explicit. Crystal part TBD.
3. debugprobe SWDIOEN polarity vs LVC1T45 DIR; the board file can invert it. GD25Q16E QE bit set by boot2 with 01h + 2 bytes.
4. TEA 1-0505E no-load voltage vs TPS22950 VIN 5.5 V max (270 ohm preload fitted for its 10 % minimum load).
5. Telemetry GH-6 TX/RX default (Pixhawk DS-009) set by jumpers; ARK and RaccoonLab differ.
6. Pin-number sources: ADI, TI, GigaDevice, TRACO datasheets read through WebFetch (paraphrased text); confirm by eye.
