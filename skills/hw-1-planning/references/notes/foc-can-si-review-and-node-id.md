<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/chat_summary.md`. His own notes. -->
# Chat summary: signal integrity review + CAN node ID selector design

## 1. Signal integrity review — CAN and SPI lines

**Question:** Board currently has direct IC-to-connector and IC-to-MCU connections. Evaluate whether CAN common-mode chokes and SPI series resistors are needed.

| Net | Exposure | Recommendation |
|---|---|---|
| CAN_H/CAN_L (transceiver → connector) | Off-board bus, harness routed near motor/inverter switching noise | **Add common-mode choke (~100 µH)** at the connector, alongside existing termination. Carried over from an earlier open checklist item. |
| AS5047P SPI (encoder → MCU) | Fully on-board, short trace | No change needed unless the trace runs near the gate-drive loop; if so, a 22–33 Ω damping resistor at the MCU end is cheap insurance. |
| AUX SPI (IC → external encoder connector) | Off-board, short (<15 cm) low-noise jumper | **Add 33–47 Ω series resistors** on SCLK/MOSI/MISO/CS at the connector, for ESD/fault-current limiting. No CM choke or ESD diode array needed given the short, low-exposure run. |

**Reasoning:** CAN needs the choke because bus imbalance (trace/cable/driver asymmetry) converts differential signal into common-mode noise, and the harness runs close to a switching inverter — a classic EMC/immunity case per TI's CAN app notes. SPI only needs hardening once it leaves the board through a connector; a fully on-board net between IC and MCU has no such exposure.

**References cited:**
- TI SLLA271, *Common-Mode Chokes in CAN Networks* — https://www.ti.com/lit/an/slla271/slla271.pdf
- TI E2E forum thread on when series resistors are/aren't warranted on GPIO/SPI/I2C/UART lines — https://e2e.ti.com/support/interface-group/interface/f/interface-forum/1227308

## 2. JLCPCB part numbers

- **CAN common-mode choke:** `C97856` — Murata DLW21SN900SQ2L, 90 Ω @ 100 MHz, 330 mA max, 0805, JLCPCB basic library.
- **SPI series resistors:** generic 0402 33 Ω 5% (e.g. `C25087`), basic library.

## 3. CAN node ID selector — resistor divider design

**Requirement (clarified with user):** up to 16 unique node IDs (4-bit), selected via a 4-position DIP switch with binary-weighted resistors.

### Topology
A single ADC input node is pulled up to VDD through `R_pu`, and pulled down through four parallel branches (DIP switch in series with a binary-weighted resistor per bit). Closing a switch adds that bit's conductance to the node.

### Governing equation
With `R_pu = R_unit` (the bit-0/LSB resistor) and bit weights `R_i = R_unit / 2^i`:

```
V_ADC(code) = VDD / (1 + code)     for code = 0–15 (binary value of closed switches)
```

### Component values (E96, 1%)
- R_pu / R0 (bit 0, LSB): 100 kΩ
- R1 (bit 1): 49.9 kΩ
- R2 (bit 2): 24.9 kΩ
- R3 (bit 3, MSB): 12.4 kΩ
- 100 nF filter cap from ADC node to DGND (settling/noise)

### Design caveats (first-principles checks)
- STM32G431 ADC wants source impedance ≤50 kΩ (datasheet Table 60); our network reaches 100 kΩ at code 0. Mitigated by using the ADC's maximum sampling time (~10.7 µs at 60 MHz) for this channel — settling time constant is only ~0.5 µs, so this is not a practical constraint for a boot-time-only read.
- The `1/(1+code)` response compresses at high codes (code14/15 gap ≈ 14 mV). Mitigate with 1% (or 0.1%) resistors, averaged/oversampled ADC reads, and reading once at boot before the inverter/PWM stage is active (avoids switching noise entirely).

### LUT: switch code → ADC value

| DIP4 DIP3 DIP2 DIP1 | Code | Node ID | V_ADC (V) | 12-bit ADC count | Decode threshold (≥) |
|---|---|---|---|---|---|
| 0 0 0 0 | 0 | 0 | 3.300 | 4095 | 3072 |
| 0 0 0 1 | 1 | 1 | 1.650 | 2048 | 1706 |
| 0 0 1 0 | 2 | 2 | 1.100 | 1365 | 1195 |
| 0 0 1 1 | 3 | 3 | 0.825 | 1024 | 921 |
| 0 1 0 0 | 4 | 4 | 0.660 | 819 | 751 |
| 0 1 0 1 | 5 | 5 | 0.550 | 683 | 634 |
| 0 1 1 0 | 6 | 6 | 0.471 | 585 | 548 |
| 0 1 1 1 | 7 | 7 | 0.413 | 512 | 483 |
| 1 0 0 0 | 8 | 8 | 0.367 | 455 | 432 |
| 1 0 0 1 | 9 | 9 | 0.330 | 410 | 391 |
| 1 0 1 0 | 10 | 10 | 0.300 | 372 | 356 |
| 1 0 1 1 | 11 | 11 | 0.275 | 341 | 328 |
| 1 1 0 0 | 12 | 12 | 0.254 | 315 | 304 |
| 1 1 0 1 | 13 | 13 | 0.236 | 293 | 283 |
| 1 1 1 0 | 14 | 14 | 0.220 | 273 | 264 |
| 1 1 1 1 | 15 | 15 | 0.206 | 256 | — |

DIP switch closed = binary "1" (connects its resistor to GND); open = "0" (pull-up dominates). Decode logic: walk thresholds top to bottom, take the first row where `raw_adc_count ≥ threshold`; otherwise code 15.

### Board implementation notes
- 4-position SMD DIP switch (e.g. Copal/Nidec CHS-04B) + 5× 0402 resistors (Rpu + R0–R3).
- Any spare ADC-capable GPIO on ADC1/ADC2.
- 100 nF 0402 filter cap to DGND at the MCU pin.
- Keep the network on the digital/logic side, away from the gate-drive loop and shunt resistors — referencing PGND anywhere in this path would corrupt the reading with switching noise.
- Sample once at boot (before PWM/inverter enable), using max ADC sampling time, averaged over 8–16 samples.
- KiCad: `Device:SW_DIP_x04` switch symbol, standard `Device:R` resistors.

A schematic diagram of this network (pull-up → ADC node → 4 switch/resistor branches → GND) was rendered inline earlier in the chat.
