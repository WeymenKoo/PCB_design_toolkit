# Requirements

Agreed with the owner between 2026-11-26 and 2026-11-27. "Owner" marks something the owner said;
everything else is a derived requirement with its reason.

## Purpose

- Owner: one tool that does what J-Link/ST-Link (debug) and PCAN/IXXAT (CAN) do, so they stop borrowing them and scrambling for adapters.
- Owner: it does not need to run the vendors' software. Open tools that read CAN, flash firmware and debug are the goal.
- Owner: useful to the hobbyist community and to design teams.

## Debug

| Item | Requirement | Source |
|---|---|---|
| Targets | STM32/Cortex-M (SWD), ESP32, RISC-V MCUs, FPGAs/CPLDs (JTAG) | Owner. So JTAG must work on day one. |
| Protocol | CMSIS-DAP v2: SWD + JTAG, plus USB-UART | Open protocol; works with OpenOCD, pyOCD, probe-rs, openFPGALoader |
| Target logic | 1.8 V to 5 V | ISO6741 is 1.71-5.5 V both sides. 1.2 V targets unsupported. |
| Connectors | 10-pin 1.27 mm Cortex, 14-pin STDC14, 2.54 mm flying leads | Owner. Tag-Connect is covered by the owner's STDC14 cable. |
| Target power | From target VTref, or from the probe (switch) | Isolators draw up to 17 mA, too much for VTref with series resistors |

## CAN

| Item | Requirement | Source |
|---|---|---|
| Use | DroneCAN, hobby projects, maybe a go-kart. Not vehicle diagnostics. | Owner, 2026-11-27 |
| Channels | 2, CAN FD | |
| Bitrate | 1 Mbit/s nominal, 5 Mbit/s data | DroneCAN default 1 Mbit/s; ArduPilot FD default 4 Mbit/s. 8 Mbit/s judged not needed. |
| Host protocol | gs_usb (Linux SocketCAN) **and SLCAN** | SLCAN added 2026-11-27: DroneCAN GUI Tool on macOS only speaks SLCAN |
| Connectors | DB9 (owner chose on-board, accepts ~18 mm case thickness), JST-GH 4-pin, screw terminal | Owner |
| Bus fault | Survive CANH/CANL short to the pack | Owner: pack up to 14S (58.8 V). ISO1042 is +/-70 V, 19% margin. Not for 16S. |
| Safety on live buses | Hardware listen-only switch | Design feature |

## Isolation and power

- USB, debug domain and CAN domain mutually isolated; functional isolation, not a safety barrier until hipot tested.
- Designed at 72 V across barriers (58.8 V + 20%). One 4 mm rule on every barrier, all layers.
- USB bus powered, <= 500 mA total.

## Board and manufacturing (owner, 2026-11-27)

- Compact, "similar to a MacBook dongle"; enclosure designed alongside. (Result: 120 x 54 mm; the DB9 and three debug headers set the size.)
- JLCPCB PCBA. Minimum passive size 0402. Rework friendly. Single-sided assembly if possible.
- Test points on the bottom layer, labelled.
- Debug LEDs, status LEDs, power LEDs.
- Routing aesthetically pleasing: aligned parts, parallel traces at equal pitch (except diff pairs), vias equidistant from surrounding nets.
- Layout preview before routing.

## Out of scope for rev A

LIN, logic analyser, trace (ETM), USB high-speed, CAN FD above 5 Mbit/s, CAN XL, compatibility with PEAK/IXXAT/Segger/Vector software.
