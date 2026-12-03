<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/External_Connector_Architecture.md`. His own notes. -->
# External Connector Architecture — STM32G431RBT6 Motor Controller (6-node leg)

**Status:** design decisions from schematic-review follow-up session
**MCU:** STM32G431RBT6, LQFP64 (52 GPIO, 23 ADC channels)
**Connector standard:** JST-GH throughout, except header-pin debug interfaces
**Encoder:** AS5047P, off-board, connected via dedicated harness (decided prior session)

---

## 1. Context and constraints carried into this session

- Microcontroller upgraded from G431CBU6 (UFQFPN48, 42 GPIO) to **G431RBT6** (LQFP64, 52 GPIO,
  23 ADC) specifically to fund connector expansion.
- Peripheral allocation against the frozen design (TIM1 gate drive, SPI1 to DRV8323, DRV
  ENABLE/nFAULT/CAL, ISENSE ×3, VBUS, NTC ×2, FDCAN ×2, USB-serial bridge, COMP1, LEDs, HSE,
  SWD) commits roughly 35 pins, leaving **~17 uncommitted** for the connector suite below.
- Design rule set this session: **every digital connector uses JST-GH shells/cable**, except
  the motor thermistor, which must be **electrically compatible with ODrive's convention**
  (connector shell is still GH; only the pin function/pull-up matches ODrive).
- Target ecosystem compatibility: **moteus** (mjbots) AUX ports, **ODrive** GPIO/thermistor
  conventions, **Pixhawk/Dronecode** connector standard.

---

## 2. Connector summary

### J_ENC — remote magnetic encoder (AS5047P), 8-pin
BM08B-GHS-TBT / mates GHR-08V-S

| Pin | Signal | MCU pin | Protection |
|---|---|---|---|
| 1 | +5V | — | fused/e-fused, ≤100 mA, raw distribution only |
| 2 | GND | — | return |
| 3 | +3V3 | — | ferrite + 1 µF / 100 nF at connector |
| 4 | SHIELD | CHASSIS net | cable drain, single-point to isolated CHASSIS star |
| 5 | ENC_CSn | PA4 or PA15 (SPI3_NSS) | 33–47 Ω series |
| 6 | ENC_CLK | PC10 (SPI3_SCK, FT) | 33–47 Ω series |
| 7 | ENC_MOSI | PC12 (SPI3_MOSI, FT) | 33–47 Ω series |
| 8 | ENC_MISO | PC11 (SPI3_MISO, FT_f) | 33–47 Ω series |

**Design rule (mandatory):** AS5047P digital thresholds scale with its own VDD
(`VIH = 0.7×VDD`, `VOH = VDD−0.5V`), not with VDD3V3. A 3.3V STM32 cannot reliably drive/read
the AS5047P in **5V mode**. The encoder daughterboard must run the AS5047P in **3.3V mode**
(local LDO fed from the +5V pin), keeping SPI CMOS levels matched on both ends. Document this
on the daughterboard schematic and connector silkscreen.

Encoder moved to **SPI3**, not shared with the DRV8323's SPI1 — avoids a marginal cable
reflection on the encoder line corrupting gate-driver register writes.

GH8 used (not GH7) specifically so the shield drain has a dedicated pin; GH8 is a stocked
moteus AUX1 housing, so pre-crimped wire is available even though this pinout is custom (no
direct moteus equivalent — moteus encoders are on-board).

---

### J_AUX — auxiliary GPIO port, 7-pin (moteus AUX2 clone)
BM07B-GHS-TBT / mates GHR-07V-S — **pinout copied directly from moteus n1/c1 AUX2**

| Pin | Signal | MCU pin | I/O structure | Native capability |
|---|---|---|---|---|
| 1 | +5V | — | — | ≤100 mA shared budget |
| 2 | GND | — | — | — |
| 3 | +3V3 | — | — | — |
| 4 | AUX_A | PC6 | FT | TIM3_CH1, TIM8_CH1 |
| 5 | AUX_B | PC7 | FT | TIM3_CH2, TIM8_CH2 |
| 6 | AUX_C | PC8 | FT_f | TIM3_CH3, TIM8_CH3, I2C3_SCL |
| 7 | AUX_D | PC9 | FT_f | TIM3_CH4, TIM8_CH4, I2C3_SDA |

- All four user pins are 5V-tolerant (FT/FT_f) — Hall sensors wire directly, matching moteus's
  AUX2 property that all user pins accept 5V with no level shifter.
- TIM3_CH1/CH2 → hardware quadrature; TIM3_CH1/2/3 → hardware Hall-sensor interface — both
  free in silicon.
- PC8/PC9 → I2C3, reachable via a GH7→Qwiic pigtail rather than a dedicated connector.
- 10 kΩ pull-ups to 3V3 on AUX_A/B/C: always populated (needed for Hall mode).
- I2C pull-ups on AUX_C/D: **solder-jumper, open by default** (moteus makes theirs
  configurable for the same reason — hard-wired pull-ups break Hall mode).

---

### J_I2C — general-purpose I2C, 4-pin (Pixhawk/Dronecode convention)
GHR-04V-S — **corrected this session: pull-ups reference 3V3, not 5V**

| Pin | Signal | MCU pin | Notes |
|---|---|---|---|
| 1 | +5V | — | peripheral power only, **not** the bus logic reference |
| 2 | SCL | PC4 (I2C2_SCL, FT_f) | 2.2 kΩ pull-up to **3V3** |
| 3 | SDA | PA8 (I2C2_SDA, FT_f) | 2.2 kΩ pull-up to **3V3** |
| 4 | GND | — | return |

**Why 3V3, not 5V (design decision, see §5 for full derivation):** Pixhawk/Dronecode standard
keeps VCC=5V and SCL/SDA=3.3V as independent decisions — Skynode pulls its I2C lines up with
1 kΩ internally and explicitly disallows external pull-ups changing that. moteus hard-wires
3.3V pull-ups by default for the same reason. ODrive ties logic level to whichever supply is
chosen, never mixes a 5V bus with a 3.3V-only peripheral. Pulling to 5V would exceed the
absolute max rating on any 3.3V-only I2C peripheral plugged into this port — which is the
majority of the Dronecode I2C peripheral population (GPS/compass, airspeed, rangefinders).

Pull-up sizing at 3.3V: `Rp,min = (3.3−0.4)/0.003 ≈ 967 Ω`; `Rp,max` (100 kHz, Cb≈200 pF)
≈ 5.9 kΩ. **2.2 kΩ** chosen — matches moteus's hard-wired default, supports Fast-mode on a
short GH cable.

If a genuine 5V-only I2C peripheral is ever needed, add a bus-level translator on that
peripheral's breakout (as PX4 recommends via the TFI2CEXT01), not a bus-voltage change here.

---

### J_CAN1 / J_CAN2 — CAN-FD daisy-chain + hardware e-stop + sync, 6-pin (×2)
BM06B-GHS-TBT / mates GHR-06V-S

| Pin | Signal | Protection |
|---|---|---|
| 1 | +5V | TVS + ferrite, ≤100 mA per node |
| 2 | CAN_H | CM choke → TVS + split termination at connector |
| 3 | CAN_L | CM choke → TVS + split termination at connector |
| 4 | GND | return / crosstalk guard between CAN_L and ESTOP |
| 5 | ESTOP_RUN | TVS, RC filter (~10 µs), 100 kΩ pull-down (fail-safe default) |
| 6 | SYNC | reserved — pin routed, DNP populated |

GH6 chosen because it's already a stocked moteus housing (used there for RS422). Folding
e-stop into the CAN cable means it can't be omitted during harness assembly. Two identical
connectors (in/out) support true daisy-chaining across the 6-node bus; switchable termination
(SW3) stays at the two physical bus ends.

---

### J_DBG — UART debug bridge, 6-pin (Pixhawk UART convention, unchanged)
BM06B-GHS-TBT / mates GHR-06V-S

| Pin | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Signal | 5V | TX | RX | CTS | RTS | GND |

---

### J_NTC — motor thermistor, 2-pin (ODrive-compatible convention)
BM02B-GHS-TBT / mates GHR-02V-S — GH shell per house rule, **electrical convention from
ODrive** (their IO header itself is a 30-pin JST-PUD, not GH — only the pinout/pull-up pattern
is borrowed)

| Pin | Signal | Protection |
|---|---|---|
| 1 | THERMISTOR+ | on-board 1 kΩ pull-up to 3V3 (matches ODrive's integrated divider), 1 nF RC filter |
| 2 | THERMISTOR− | return |

Matches ODrive S1/Pro/Micro's pattern exactly, so published ODrive NTC beta/R25 lookup values
port over without modification.

---

### J_SWD — programming/debug (not a cable connector)
Tag-Connect TC2030-CTX-NL footprint. Exempted from the all-GH rule (header/pogo interface, not
a cable connector). Unchanged: VCC / SWDIO / GND / SWCLK / GND / SWO.

---

## 3. Protection network reference

| Signal class | Applies to | Stage 1 | Stage 2 | Stage 3 |
|---|---|---|---|---|
| Power rail (5V/3V3) | all connector power pins | TVS diode clamp | ferrite bead | 1 µF + 100 nF local decoupling |
| Digital signal (SPI/GPIO) | J_ENC, J_AUX | ESD diode array at connector | 33–47 Ω series R | pull-up (10 kΩ GPIO) |
| I2C | J_AUX (jumper), J_I2C | ESD diode array | 2.2 kΩ pull-up to 3V3 | — |
| CAN differential | J_CAN1/2 | common-mode choke | TVS across H/L | split termination + center cap |
| Thermistor | J_NTC | RC low-pass (~1 nF) | 1 kΩ pull-up to 3V3 | — |
| Hardware e-stop | J_CAN1/2 pin 5 | TVS | RC filter (~10 µs) | 100 kΩ pull-down (fail-safe) |

*(See the `connector_protection_topology` diagram rendered earlier in this session for the
visual signal-chain form of this table.)*

---

## 4. Hardware safety-enable (e-stop) — design rationale and implementation

**Decision:** hardware e-stop **coasts** the motor (kills DRV8323 `ENABLE`), it does not brake.
Holding position under an e-stop is a separate mechanical problem (fail-safe spring brake or
a support stand) — one circuit should not try to do both, because a "coast or brake" e-stop
that depends on an active circuit isn't guaranteed to work in the failure case that matters.

**Line topology (combined active-high-to-run + active-low-assert):**

```
E-stop box:  +5V --[1k]-- ESTOP_RUN --- (harness, all 6 nodes)
                    |
                 [E-stop button, NC, to GND]

Each board:  ESTOP_RUN --[1k]--+-- [10nF] -- GND      (RC ~ 10us)
                                +-- TVS to GND (at connector)
                                +-- [100k] -- GND      (fail-safe pull-down)
                                +-> level shift/buffer -> ESTOP_OK (3V3)
                                +-< open-drain FET, gate = ESTOP_ASSERT (MCU)
```

A broken wire, unplugged connector, or dead e-stop box drives the line low at every node
(fails safe). Any single node can also assert the line low itself via its own open-drain FET,
propagating a local fault to the whole chain.

**Three independent gating layers on each board:**

1. **Non-bypassable AND gate:** `ESTOP_OK` AND `GATE_DRV_EN` (MCU) → DRV8323 `ENABLE`, via a
   74LVC1G08. 100 kΩ pull-downs on both inputs so floating = off. MCU cannot hold ENABLE high
   when ESTOP_OK is low — deterministic, no software involvement.
2. **Hardware PWM break:** `ESTOP_OK` → **PC3 = TIM1_BKIN2** (verified available, FT_a). Forces
   all six PWM outputs to inactive state within one timer clock. Deliberately kept on BKIN2,
   separate from BKIN (used internally for the COMP1 overvoltage trip), so the two protection
   paths can't mask each other.
3. **Firmware latch:** `ESTOP_OK` also routed to a GPIO/EXTI so firmware knows it was
   e-stopped, reports it over CAN, and requires an explicit clear command before re-arming.

**Pin cost:** 4 pins (BKIN2, EXTI input, open-drain assert output, reserved SYNC), well inside
the ~17-pin budget.

---

## 5. Ecosystem cross-reference

| Connector | This board | moteus | ODrive | Pixhawk/Dronecode |
|---|---|---|---|---|
| Encoder | J_ENC, GH8, custom | no direct equivalent (on-board encoder) | different connector family | n/a |
| AUX/GPIO | J_AUX, GH7 | **pinout matches AUX2 exactly** | GPIO lives on 30-pin PUD header | n/a |
| I2C | J_I2C, GH4, 3V3 pull-up | 3V3 pull-up matches moteus default | — | **matches Dronecode standard exactly (VCC 5V, bus 3V3)** |
| CAN + e-stop/sync | J_CAN, GH6 | GH6 used for RS422 (housing precedent) | CAN header is GH4 | — |
| Thermistor | J_NTC, GH2 | n/a | **1 kΩ divider convention matches** | — |
| Debug | Tag-Connect | JST ZH-6 (different family) | — | — |

**Recurring principle across all three ecosystems, now applied consistently on this board:**
VCC/peripheral-power and bus-logic-level are always kept as independent decisions. A 5V pin on
a connector is never assumed to also mean 5V logic.

---

## 6. Open items carried forward

- SYNC pin on J_CAN — routed, DNP, pending timer-slaving decision
- CAN node-ID selector (resistor ladder into ADC) — not yet implemented
- Brake chopper resistor connector footprint — reserve unconditionally even with chopper FET DNP
- CAN termination strategy confirmation across the 6-node bus (two physical ends only)
- J_ENC shield-return validation once routed near phase conductors

---

## 7. References

- **AS5047P datasheet** (project files) — Electrical Characteristics, `VIH = 0.7×VDD`,
  `VOH = VDD−0.5V`; Figures 35/36, 3.3V vs 5V minimum wiring
- **STM32G431 datasheet DS12589 Table 12** (project files) — I/O structure column (FT/FT_f/
  FT_a/TT), authoritative for all 5V-tolerance claims; confirms PC3 = TIM1_BKIN2 on LQFP64
- **TI SLVAF66 §7.1** (project files) — brake vs coast topology, external active brake
- **RM0440** — TIM1 break-input behavior (BKIN vs BKIN2, BDTR, automatic-output-enable)
- **moteus reference docs** — github.com/mjbots/moteus/blob/main/docs/reference.md — AUX2 GH7
  section, open KiCad source
- **mjbots blog** — blog.mjbots.com/2022/06/30/flexible-i-o-worked-examples,
  blog.mjbots.com/2023/03/06/moteus-external-connector-pin-selection — default 3.3V pull-up
  behavior, pin-selection methodology
- **ODrive S1 datasheet** — docs.odriverobotics.com/v/latest/hardware/s1-datasheet.html
- **ODrive hardware config guide** — docs.odriverobotics.com/v/latest/manual/hardware-config.html
- **PX4 I2C guide** — docs.px4.io/main/en/sensor_bus/i2c_general — Dronecode 3.3V bus
  convention, TFI2CEXT01 level-converter reference
- **Auterion Skynode docs** — docs.auterion.com/hardware-integration/skynode/peripherals/
  adapter-boards — 1 kΩ internal I2C pull-up, no external pull-ups
- **IEC 61800-5-2** — STO terminology reference, if describing the e-stop design formally
