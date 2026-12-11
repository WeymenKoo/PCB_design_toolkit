# Parts, fab and stackup

## Sourcing rule `[stated 2026-12-04]`
- Every part: **Active, well stocked, and sold directly on both jlcpcb.com/parts and digikey.ca** (no DigiKey
  Marketplace). His words: "this is to build strong supply chain".
- Headers and connectors only need DigiKey: "As long as i can buy them on digikey its all good". Hobby headers are
  good-quality DigiKey parts bought in bulk and hand-soldered.
- Easy-to-assemble, non-critical modules (e.g. an isolated DC-DC): prioritise DigiKey, he hand-solders them.
- Check JLCPCB's own parts pages (browser), not LCSC, for JLCPCB stock.
- `[stated 2026-12-09]` **Stock threshold: a part is safe when JLCPCB shows more than 1000 in stock.** His words: "make
  sure to read stock, a safe one is when there are over 1000 in stock". Read every BoM line, not only the ICs, and
  read it when the part is chosen: on Glowstick V4 the LED (64 per board) and the cell connector showed 0 after the
  schematic was drawn.
- `[stated 2026-12-04]` Tactile button he picked: LCSC C318884 (XKB TS-1187A-B-A-B, JLC Basic), used even though
  DigiKey does not sell it directly: his explicit pick overrides the both-sites rule for that part.
- `[stated 2026-12-05]` Every part in the schematic is parameterised JLCPCB-style: Manufacturer, the original
  manufacturer P/N (MPN) and the JLCPCB/LCSC P/N as symbol fields, passives included. hwkit gate: "every BoM part has
  Manufacturer, MPN and LCSC"; `docs/bom_jlcpcb.csv` is the JLCPCB upload (Comment, Designator, Footprint, JLCPCB Part #).
- `[stated 2026-12-11]` **Any part change reruns the whole parts pass**: "If parts change, make sure to rerun the
  whole parameter checks, BoM build, and datasheet acquisition again ... this is part of the pcb design workflow". A
  part added, removed or swapped (value, footprint, MPN) is not done until: every symbol re-checked for Manufacturer,
  MPN, LCSC, Datasheet, Description, JLC Basic/Extended and stock (> 1000), with value, package and rating matched
  against the LCSC part page, the BoM and JLCPCB files rebuilt, and the datasheet link and local datasheet index
  updated (PDFs stay out of a public repo). Applies to review fixes too, not only new designs.

## Fab floors
- `[source: jlcpcb.com/capabilities, read 2026-12-02]` JLCPCB smallest no-surcharge via **0.45 mm pad / 0.2 mm
  hole**; 1 oz multilayer track/space 0.09 mm. House net-class clearance 0.127 mm on dense boards, 0.15 mm default.
- `[measured, FoC .kicad_dru]` PCBWay 6-layer 2 oz set he used: track and clearance 0.2 mm, via 0.55/0.25.
- `[learned]` Pin the floor in the router config or it escalates to fab-surcharge sizes.

## Stackup and impedance
- `[source: JLCPCB PCB Stackup FAQ, read 2026-12-03]` JLC04161H-7628, 1.6 mm 4 layer: L1 35 µm / 7628 prepreg
  0.2 mm εr 4.6 / L2 / core 1.065 mm / L3 / 7628 0.2 mm / L4 35 µm; solder mask 0.5 mil over traces, εr 3.8.
- `[learned]` Use: L1 signal, L2 GND, L3 power, L4 signal and test points.
- `[estimate, not fab-confirmed]` Closed-form widths on that stack: USB 90 Ω pair 0.234 mm / 0.15 mm gap, 100 Ω pair
  0.185 mm / 0.15 mm, 50 Ω single-ended 0.322 mm. Replace with the JLCPCB calculator's values when he runs it.

## Parts he has used (LCSC numbers)

| Part | Use | LCSC | Notes |
|---|---|---|---|
| STM32G0B1CBT6 | USB + CAN FD MCU | C2847904 | candleLight FD pin map (FDCAN1 PD0/PD1) |
| TJA1051T/3/1J | CAN FD transceiver, 5 Mbit/s | C38695 | VIO pin; S high = silent |
| ISO1042BDWR | Isolated CAN FD | C2671499 | pin 11 is VCC2 (memory got it wrong once) |
| RP2040 + W25Q64JVSSIQ | Debug MCU + flash | C2040, C179171 | |
| CH334R | USB hub | C4154405 | |
| LDL1117S33R | 3.3 V LDO, SOT-223 | C435835 | |
| USBLC6-2SC6 | USB ESD | C7519 | |
| HRO TYPE-C-31-M-12 | USB-C receptacle | C165948 | |
| X32258MOB4SI | 8 MHz crystal 12 pF | C2682775 | |
| X322512MSB4SI | 12 MHz crystal | C9002 | |
| SM04B-GHS-TB | JST-GH 4 pin | C20584968 | DroneCAN |
| B5819WS | Schottky | C22624 | |
| TPS5450, LM5146 | Bucks (power board rev 3, Altium) | | blocks to harvest |
| DRV8323SRTAR | Gate driver (FoC) | | Qg x f_sw vs 25 mA charge pump |

## From his logbook `[stated, EE logbook]`

| Part | Use | Notes |
|---|---|---|
| LM5069 | Hot-swap controller, 18-60 V, 10 A (Project Z; FoC input) | SOA during soft-start is the binding constraint |
| SIR580DP-T1-RE3 | Hot-swap FET | Chosen over SIR120DP (Rds(on)) and PSMN4R8-100BSEJ (cost) |
| PMR25HZPFV4L00 | Hot-swap shunt | |
| ISL8117A | Sync buck controller, 16.4 V → 5 V, 10-15 A, 2 layers (Wiring Hub) | fsw by RT resistor; check the vendor tool's values |
| INA214 + 0.5 mΩ shunt | Current sense (Power Monitor CAN) | |
| MCP2551 | CAN transceiver (Power Monitor CAN) | 5 V-only, classic CAN |
| BNO055 | 9-axis IMU with fusion (Simple Flight Controller) | |
| ISC030N10NM6 + DRV8323 | FoC inverter | |
| PESD2CANFD24V-UX | CAN bus TVS, ~6 pF, 24 V standoff, 42 V clamp | Not for USB HS (needs ~2 pF) |
| Murata DLW21SN900SQ2L (C97856) | CAN common-mode choke, 0805, JLCPCB Basic | |
| Littelfuse 0297005 | Fuse on the Wiring Hub | **Rejected in hindsight**: single point of failure |
- USBLC6-2SC6 and USBLC6-4SC6 share a footprint but are **not pin-compatible** (2-ch: pins 1/6 and 3/4 are one net each).
- `[stated 2026-12-09]` Glowstick V4 stackup, his choice over a power plane or top-layer-only proposal: "4 layers with
  the inner 2 be solid ground layer". Power then runs as tracks and buses on the outer layers. Offer signal / GND / GND /
  signal first on small low-current boards.
- `[stated 2026-12-09]` Battery on solder pads is acceptable to him "as long as the circuitry is safe"; he wants "some
  form of failsafe to protect battery from fire". What he chose from the options offered: charger with NTC and timer,
  resettable fuse (PTC, not a one-time fuse), reverse-polarity FET, protected cell mandatory. He did not take the second
  on-board protector IC.

