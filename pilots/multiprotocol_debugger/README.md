# Pilot: Multiprotocol Debugger (MPD)

One isolated USB tool for SWD, JTAG, USB-UART and two CAN FD channels, so the owner stops
borrowing J-Link, ST-Link, IXXAT and PCAN dongles and hunting for adapters. It is the first
project run end-to-end by Claude and the test case for the toolkit in this repository.

**State on 2026-12-02: schematic done, layout routing pass r5 leaves 12 connections open (around the RP2040), not fab-ready.**
Details: [docs/04_status_and_open_items.md](docs/04_status_and_open_items.md).

## Architecture

```
USB-C -> CH334R hub -+-> RP2040 (free-dap CMSIS-DAP: SWD, JTAG, UART) -> 3x ISO6741 -> debug domain (GND_TGT)
                     +-> STM32G0B1 (gs_usb / SLCAN, 2x CAN FD)        -> 2x ISO1042 -> CAN domain   (GND_CAN)
Isolated power: SN6505B + Wurth 760390014 (1:1.3) + LDO per domain. 4 mm spacing on every barrier.
```

- Debug plugs: 10-pin 1.27 mm Cortex, STDC14 (owner's Tag-Connect cable plugs in here), 2x6 2.54 mm flying leads (with 2 spare isolated AUX outputs, e.g. ESP32 boot control).
- CAN plugs: CAN1 DB9 (CiA pinout) + 3-way terminal; CAN2 2x JST-GH 4-pin (DroneCAN) + 3-way terminal.
- Slide switches: CAN termination x2, hardware listen-only x2, target power TARGET/PROBE.
- LEDs: power, VCP, DAP, CAN RX/TX, two firmware debug LEDs, VTGT, CAN 5 V.
- Board: 126 x 54 mm (r5; was 120 x 54), 4 layers, all parts top side, 34+ labelled test points bottom side.

![block diagram placement](docs/images/placement_v2.png)

## Folder map

| Path | What |
|---|---|
| `docs/01_requirements.md` | Requirements as agreed with the owner |
| `docs/02_decisions.md` | Decision log with reasons |
| `docs/03_session_log.md` | Chronological record of the design sessions |
| `docs/04_status_and_open_items.md` | Status, DRC numbers, open items, next steps |
| `docs/05_toolkit_lessons.md` | What the automation did well and badly: input for the toolkit |
| `docs/06_environment.md` | Tool versions, sandbox limits, workarounds |
| `docs/datasheets.md` | Datasheet list with URLs (PDFs not committed) |
| `docs/MPD_design_workbook.xlsx` | Calculations (power, isolation, timing, thermal), pin maps, BoM |
| `docs/MPD_schematic.pdf` | Schematic PDF (190-part version; regenerate for current) |
| `docs/images/` | Placement and routing previews, owner's markup |
| `hardware/kicad/` | KiCad project. `MPD.kicad_sch` = schematic root; `MPD_place_a` = approved placement; `MPD_auto_r1/r2` = routing passes |
| `gen/` | Generator scripts: the source of truth. See `gen/README.md` |
| `tools/iec60664_calc.py` | Clearance/creepage calculator (TI SLUAAR5 method) |
| `firmware/README.md` | Firmware plan and required patches |

## Regenerate

See [gen/README.md](gen/README.md). Short version, from `gen/`:

```
python3 design.py            # sanity check: part and net count, no single-pin nets
python3 gen_sch.py           # writes hardware/kicad/*.kicad_sch and netlist_expected.json
python3 gen_pcb.py a         # placement -> hardware/kicad/MPD_place_a.kicad_pcb (needs pcbnew)
python3 route_all.py r3      # routing -> hardware/kicad/MPD_auto_r3.*
python3 mkbook.py            # rebuilds docs/MPD_design_workbook.xlsx
```
