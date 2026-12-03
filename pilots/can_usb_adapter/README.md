# Pilot 2: CAN FD to USB adapter

The first board taken through `hwkit` end to end: schematic drawn from blocks, rules, placement with local layout,
every gate run by one command. It replaces the CAN half of pilot 1 with something small enough to finish.

**Status: ready to route, not fab-ready.** Routing, silkscreen and KiCad ERC are still open (see the gate report).

```
python3 -m hwkit build pilots/can_usb_adapter/board.py      # regenerates hardware/ and docs/, prints the gates
```

Schematic: [PDF](docs/can_usb_adapter_schematic.pdf). KiCad project: [`hardware/`](hardware/) (opens in KiCad 7 to 10).
Gate report: [`docs/report.md`](docs/report.md). BoM: [`docs/bom.csv`](docs/bom.csv).

| | |
|---|---|
| ![top sheet](docs/sch-1.png) | ![USB and power](docs/sch-2.png) |
| ![MCU](docs/sch-3.png) | ![CAN](docs/sch-4.png) |

Placement with local layout (top), and the bottom side with labelled test points (seen from below):

![layout top](docs/layout_top.png)
![layout bottom](docs/layout_bottom.png)

## Requirements and assumptions

Owner (2026-12-03): "a good CAN debugger. Just CAN to USB first", in KiCad, simpler than pilot 1. Everything else is
an assumption made by Claude under the project's authority rule; correct any of these and the board regenerates.

- One CAN FD channel, 5 Mbit/s data phase, classic CAN at 1 Mbit/s. USB 2.0 full speed, bus powered.
- **Not isolated.** CAN ground is USB ground, as on candleLight, CANable and the non-isolated PCAN-USB. The isolated
  port of pilot 1 stays available as a later block swap.
- Firmware exists already: the pin map is candleLight FD's, so candleLight_fw (gs_usb, SocketCAN) and CANnectivity
  build for it unchanged.
- Hardware listen-only switch and switchable 120 ohm split termination, because a debugger must be able to
  guarantee it cannot disturb a bus.
- DE-9 (CiA pinout) and JST-GH (DroneCAN) connectors. 4 layers, single-sided assembly, JLCPCB, 0402 minimum.
- Power, RX, TX and status LEDs; SWD header; BOOT button for USB DFU.

## Design

| Block (`hwkit/blocks/`) | Parts | Why |
|---|---|---|
| `usb_c_device` | USB-C receptacle, 2 x 5.1 k Rd, USBLC6-2SC6, shield 1 M / 4.7 n | Sink-only Type-C port with ESD on the data pair |
| `ldo_3v3` | LDL1117S33R, 2.2 u in, 10 u + 100 n out, power LED | About 30 mA load: (5 - 3.3) V x 30 mA = 51 mW |
| `stm32g0b1_core` | STM32G0B1CBT6, 8 MHz crystal, decoupling, reset, BOOT0, SWD | USB FS and FDCAN in one part; candleLight FD pin map |
| `can_fd_port` | TJA1051T/3, listen-only switch, 2 x 60.4 ohm + 4.7 n, DE-9, JST-GH, TVS footprint | 5 Mbit/s, bus pins +-58 V, VIO at 3.3 V, silent pin |

Napkin numbers:
- Crystal: 8 MHz, CL 12 pF, ESR 150 ohm (LCSC C2682775). Load caps 2 x (12 - 4.5) = 15 pF.
  gm_crit = 4 x ESR x (2 pi f)^2 x (C0 + CL)^2 = 0.55 mA/V with C0 = 7 pF (assumed), under the 1.5 mA/V limit of ST DS13560 table 42.
- Transceiver supply: 70 mA max dominant from VBUS (NXP datasheet); VCC must stay above 4.5 V, so a long cable on a
  passive hub (4.4 V worst case) is a risk to check at bring-up.
- Listen-only: S is pulled high through 10 k + 1 k until firmware drives PA15 low, so the port cannot transmit before
  firmware runs; the switch ties S to 3.3 V and wins over the MCU (3.3 mA through the 1 k).
- TVS footprint left unfitted: a 24 V part would conduct if the bus is mis-wired to a 14S pack; the transceiver's
  own +-58 V rating is the protection (pilot 1 decision 16).

## What was checked against a source, and what was not

| Item | Source read this session | Result |
|---|---|---|
| STM32G0B1CBT6 LQFP48 pin numbers used | ST DS13560 table 12 | Match KiCad's symbol (VBAT 4, VREF+ 5, VDD 6, VSS 7, PF0 8, PF1 9, NRST 10, PA3 14, PA4 15, PA11 33, PA12 34, PA13 35, PA14 36, PA15 37, PD0 38, PD1 39) |
| FDCAN1 on PD0/PD1, USB on PA11/PA12, LEDs PA3/PA4, silent control PA15, HSE 8 MHz | Zephyr `boards/others/candlelightfd/candlelightfd.dtsi` | Same pin map used |
| TJA1051T/3 pinout, S and TXD pulls, ratings | NXP TJA1051 datasheet table 3 and limiting values | 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 S |
| TJA1051T/3/1J and 8 MHz crystal part numbers | LCSC/JLCPCB listings C38695, C2682775 | In the catalogue; stock not checked on the order date |
| DE-9 pins 2/7/3/6 | candleLight FD README | CAN_L 2, CAN_H 7, GND 3 and 6 |
| **Not re-read** (KiCad library symbol or pilot 1): USBLC6-2SC6, LDL1117, crystal pad order, NUP2105L, JST-GH order, USB-C footprint | - | Confirm before ordering |

A lesson recorded here on purpose: the first automatic read of the ST datasheet returned wrong pin numbers taken from
the package drawing's text. The pin table (table 12) gave the right ones. Tables only, never figures.

## Open items

1. Route the board (96 connections). Planes are in: GND on layer 2, +3V3 on layer 3.
2. KiCad ERC on KiCad 10 (the sandbox has KiCad 7, which has no ERC on the command line).
3. Silkscreen stage; the 67 silkscreen DRC findings are all reference text placement.
4. Confirm the USB 90 ohm pair width (estimate 0.234 mm / 0.15 mm gap) in the JLCPCB calculator, then record it in `hwkit.toml`.
5. Unverified firmware-side points: STM32G0 BOOT0 pin use depends on the nBOOT_SEL option bit; PD0/PD1 share
   UCPD2 functions. Both work on candleLight FD with the same pins, but were not checked in the reference manual.
6. Placement is valid but loose (66 x 34 mm); alignment to a common grid and a tighter outline are layout polish.

## What the toolkit learned from this board

- KiCad joins wires only at their ends. A pin or a tee in the middle of a wire is not connected until the wire is
  split there. The drafter now splits; the parity gate (KiCad's own netlister against the intended netlist) is what
  caught it, on the first run, as 12 broken nets.
- Stacked symbol pins need one power port, not one each: found by `check-sch` as a four-way junction.
- Parts whose two pins are the same node (USBLC6 pins 1 and 6) need a symbol with stacked pins, or the drawing
  cannot be both readable and correct.
- A zone fill on a board that was never saved crashes pcbnew 7; fill after a save and reload.
