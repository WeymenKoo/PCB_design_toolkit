# Parts, fab and stackup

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
