<!-- From Weymen's EE logbook (Obsidian), `04 Projects/FOC Motor Controller/STM32G431_Pin_Assignment.md`. His own notes. -->
# STM32G431RBTx Pin Assignment — Design Reference

**Package:** LQFP64
**Board:** FOC Motor Controller
**Status:** Locked for schematic capture / CubeMX configuration
**References:** DS12589 Rev 6 (STM32G431x6/x8/xB datasheet), RM0440 (STM32G4 reference manual), SLVSDJ3D (DRV8323 datasheet), AS5047P DS000324 v2-00, SLLSET0D (TCAN1051-Q1)

---

## 1. Orientation

LQFP64 rotated **90° CCW** from datasheet top view. Pin 1 at bottom-left; pins 1→16 run left-to-right along the south edge.

| Edge | Pins | Contents | Faces floorplan block |
|---|---|---|---|
| South | 1–16 | PC13–15, PF0/PF1, NRST, PC0–PC3, PA0–PA2 | AUX1 / AUX2 (analog + comms) |
| East | 17–32 | PA3–PA7, PC4/PC5, PB0–PB2, VSSA/VREF+/VDDA | NTCs, voltage sensing, power gen |
| North | 33–48 | PB11–PB15, PC6–PC9, PA8–PA12 (all TIM1 outputs + current-sense ADC) | DRV8323S |
| West | 49–64 | PA13–15 (SWD), PC10–12 (SPI3), PD2, PB3–PB9 | SWD, LEDs, USB-UART bridge, CAN |

Rotation is locked by TIM1: complementary PWM channels only exist on PA8–PA12/PB13–15/PC13, so the DRV8323 edge (north) is fixed; SWD then fixes the west edge.

**DRV8323S (RTA, 40-pin):** rotation still open — depends on power-stage (half-bridge) location, not yet confirmed on the floorplan (see §7 Open Items).

---

## 2. Full pin table

### South edge (pins 1–16, left→right)

| # | Pin | Net | CubeMX mode |
|---|---|---|---|
| 1 | VBAT | → VDD, 100 nF | — |
| 2 | PC13 | *spare* — ⚠ 3 mA / 2 MHz drive limit, never an LED | `GPIO_Analog` |
| 3 | PC14 | NC (no LSE fitted) | `GPIO_Analog` |
| 4 | PC15 | NC (no LSE fitted) | `GPIO_Analog` |
| 5 | PF0 | OSC_IN — 8 MHz HSE | `RCC_OSC_IN` |
| 6 | PF1 | OSC_OUT — 8 MHz HSE | `RCC_OSC_OUT` |
| 7 | PG10 | NRST | `SYS_NRST` |
| 8 | PC0 | AUX1_A | per use (AF8: LPUART1_RX) |
| 9 | PC1 | AUX1_B | per use (AF8: LPUART1_TX) |
| 10 | PC2 | AUX1_C | per use (AF1: LPTIM1_IN2) |
| 11 | PC3 | *spare* — ADC12_IN9, 5V-tol | `GPIO_Analog` |
| 12 | PA0 | AUX1_D | per use (AF1: TIM2_CH1) |
| 13 | PA1 | AUX1_E | per use (AF1: TIM2_CH2) |
| 14 | PA2 | *spare* — ADC1_IN3 / USART2_TX / TIM2_CH3 | `GPIO_Analog` |
| 15/16 | VSS/VDD | — | — |

### East edge (pins 17–32, bottom→top)

| # | Pin | Net | CubeMX mode |
|---|---|---|---|
| 17 | PA3 | **CAN_NODE_ID** (analog strap) | `ADC1_IN4` |
| 18 | PA4 | POS_SENSOR_CS (AS5047P) | `SPI1_NSS` |
| 19 | PA5 | POS_SENSOR_CLK | `SPI1_SCK` |
| 20 | PA6 | POS_SENSOR_MISO | `SPI1_MISO` |
| 21 | PA7 | POS_SENSOR_MOSI | `SPI1_MOSI` |
| 22 | PC4 | **AUX1_PULLUP** (proposed — needs confirmation) | `GPIO_Output`? |
| 23 | PC5 | **AUX2_PULLUP** (proposed — needs confirmation) | `GPIO_Output`? |
| 24 | PB0 | VBAT_SENSE (VBUS) | `ADC1_IN15` |
| 25 | PB1 | TEMP_SENSE (board NTC) | `ADC1_IN12` |
| 26 | PB2 | MOT_TEMP_SENSE (motor NTC) | `ADC2_IN12` |
| 27 | VSSA | Analog ground | — |
| 28 | VREF+ | 100 nF ∥ 1 µF at pin | — |
| 29 | VDDA | Ferrite from VDD + 100 nF ∥ 1 µF | — |
| 30 | PB10 | *spare* — ⚠ no ADC channel | `GPIO_Analog` |
| 31/32 | VSS/VDD | — | — |

### North edge (pins 33–48, right→left)

| # | Pin | Net | CubeMX mode |
|---|---|---|---|
| 33 | PB11 | FILTER_SOB (phase B current) | `ADC2_IN14` |
| 34 | PB12 | FILTER_SOA (phase A current) | `ADC1_IN11` |
| 35 | PB13 | *spare* — ⚠ no ADC channel, drive low as guard | `GPIO_Output` |
| 36 | PB14 | FILTER_SOC (phase C current) | `ADC1_IN5` |
| 37 | PB15 | PWM_PHASEC_L | `TIM1_CH3N` (AF4) |
| 38 | PC6 | **DRV_CAL** | `GPIO_Output` |
| 39 | PC7 | **DRV_ENABLE** (moved from PC9) | `GPIO_Output` |
| 40 | PC8 | **I2C3_SCL** (new) | `I2C3_SCL` (AF8) |
| 41 | PC9 | **I2C3_SDA** (new, freed by ENABLE move) | `I2C3_SDA` (AF8) |
| 42 | PA8 | PWM_PHASEA_H | `TIM1_CH1` (AF6) |
| 43 | PA9 | PWM_PHASEB_H | `TIM1_CH2` (AF6) |
| 44 | PA10 | PWM_PHASEC_H | `TIM1_CH3` (AF6) |
| 45 | PA11 | PWM_PHASEA_L | `TIM1_CH1N` (AF6) |
| 46 | PA12 | PWM_PHASEB_L | `TIM1_CH2N` (AF6) |
| 47/48 | VSS/VDD | — | — |

### West edge (pins 49–64, top→bottom)

| # | Pin | Net | CubeMX mode |
|---|---|---|---|
| 49 | PA13 | SWDIO | `SYS_JTMS-SWDIO` |
| 50 | PA14 | SWCLK | `SYS_JTCK-SWCLK` |
| 51 | PA15 | DRV_nFAULT → hardware PWM kill | `TIM1_BKIN` (AF9) |
| 52 | PC10 | DRV_SCLK | `SPI3_SCK` (AF6) |
| 53 | PC11 | DRV_MISO (DRV SDO) | `SPI3_MISO` (AF6) |
| 54 | PC12 | DRV_MOSI (DRV SDI) | `SPI3_MOSI` (AF6) |
| 55 | PD2 | DRV_CS (software NSS) | `GPIO_Output` |
| 56 | PB3 | *spare* — SWO/trace if needed | `GPIO_Analog` / `SYS_JTDO-SWO` |
| 57 | PB4 | MCU_LED — ⚠ UCPD note §4 | `GPIO_Output` |
| 58 | PB5 | PWR_LED | `GPIO_Output` |
| 59 | PB6 | UART1_TX → bridge RX — ⚠ UCPD note §4 | `USART1_TX` (AF7) |
| 60 | PB7 | UART1_RX ← bridge TX | `USART1_RX` (AF7) |
| 61 | PB8 | FDCAN_RX — ⚠ BOOT0, §4 | `FDCAN1_RX` (AF9) |
| 62 | PB9 | FDCAN_TX | `FDCAN1_TX` (AF9) |
| 63/64 | VSS/VDD | — | — |

---

## 3. Peripheral configuration (CubeMX)

- **RCC:** HSE Crystal 8 MHz → PLL → 170 MHz (Range 1 boost, 4 WS flash latency)
- **TIM1:** 6-PWM, center-aligned mode 1, complementary CH1/2/3 + dead-time; **BKIN enabled, active-low, filtered**, Automatic Output = Disable
- **ADC1 (injected, TIM1-triggered):** rank1 IN11 (SOA), rank2 IN5 (SOC), rank3 IN15 (VBAT_SENSE)
- **ADC2 (injected, dual-simultaneous with ADC1):** rank1 IN14 (SOB)
- ADC1/ADC2 regular (DMA, slow): IN12/IN12 (NTCs), IN4 (CAN_NODE_ID, read once at boot)
- **SPI3** — DRV8323S link: Master, NSS software, **CPOL=0/CPHA=1**, ~5 MHz, 16-bit, MSB-first
- **SPI1** — AS5047P link: Master, NSS hardware, **CPOL=0/CPHA=1**, 2–5 MHz (cable-derated from part's 10 MHz max), 16-bit, MSB-first
- **I2C3** — PC8 (SCL) / PC9 (SDA), standard/fast mode as needed
- **FDCAN1** — kernel clock from PLLQ, tuned for clean bit-timing divisors
- **USART1** — async, UART-bridge link
- **SYS Debug** — Serial Wire (+ SWO optional on PB3)

---

## 4. Design cautions

| Issue | Detail | Mitigation |
|---|---|---|
| **BOOT0 / FDCAN conflict** | PB8 = BOOT0 pin. TCAN1051 RXD idles high (recessive) → default `nSWBOOT0=1` samples BOOT0=1 at reset → MCU enters system bootloader instead of app. **No pin-level fix exists**: FDCAN1 only routes to PA11/12 (PWM) or PB8/9 on LQFP64; PD0/PD1 don't exist on this package. | Program **`nSWBOOT0 = 0`** option byte during bring-up so BOOT0 comes from `nBOOT0` bit, not the pin. Do this via SWD before first CAN exposure. Document as a mandatory production step. Trade-off: loses pin-strapped DFU entry in the field (acceptable — SWD-only programming). |
| **UCPD dead-battery pulldowns** | PB6/PB4 (UCPD1_CC1/CC2) have internal 5.1 kΩ pulldowns gated by PA9/PA10 — both are active PWM outputs, switching at PWM rate. | Set `PWR_CR3.UCPD1_DBDIS = 1` in early startup ("Dead Battery signals" in CubeMX PWR config). |
| **5 V-tolerance ≠ simultaneous analog tolerance** | FT_a/FT_fa pins (PC0/2/3/4, PF0/1, PB11/12/15) tolerate 5 V only in digital mode; analog switch is VDDA-referenced. | Treat "ADC + 5VT" as choose-one-per-config, not simultaneous. External divider if 5 V analog must reach an ADC pin. |
| **Current-sense routing** | SOA/SOB/SOC (PB12/11/14) sit at the far end of the north edge from the PWM pins (PA8–12), ~10–14 mm parallel run. | Route on inner layer, ground above/below; place RC filter cap at the MCU pin. |
| **DRV_CAL default state** | GPIO floats until firmware configures it post-reset; floating CAL could short amp inputs unintentionally. | External 10 kΩ pull-down at the DRV8323 CAL pin. Firmware drives low for normal ops, pulses high only for calibration (motor stationary) — or skip the pin entirely and use SPI `CSA_CAL_A/B/C` register bits instead. |
| **PB10/PB13** | No ADC channel exists on either despite being in the ADC-heavy region. | Use as digital-only (output/guard) if repurposed. |
| **PC13** | 3 mA / 2 MHz drive limit (shared wake-up pin circuitry). | Input or slow output only. |

---

## 5. AUX connector mapping

**AUX1 (JST GH-8)** — no hardware SPI or I²C available; ADC + LPUART + TIM2 only.
| Signal | Pin | Capability |
|---|---|---|
| AUX1_A | PC0 | ADC12_IN6, LPUART1_RX |
| AUX1_B | PC1 | ADC12_IN7, LPUART1_TX |
| AUX1_C | PC2 | ADC12_IN8 |
| AUX1_D | PA0 | ADC12_IN1, TIM2_CH1 |
| AUX1_E | PA1 | ADC12_IN2, TIM2_CH2 |

**AUX2 (JST GH-7)** — dedicated to the AS5047P position sensor (off-board), full hardware SPI1.
| Signal | Pin | Function |
|---|---|---|
| POS_SENSOR_CS | PA4 | SPI1_NSS |
| POS_SENSOR_CLK | PA5 | SPI1_SCK |
| POS_SENSOR_MISO | PA6 | SPI1_MISO |
| POS_SENSOR_MOSI | PA7 | SPI1_MOSI |

AS5047P and DRV8323S both use **SPI mode 1 (CPOL=0, CPHA=1)**, MSB-first, 16-bit frames — confirmed against both datasheets.

Recommended for schematic review: 33 Ω series resistors on CLK/MOSI/CSn at the MCU (cable reflection damping), 10 kΩ pull-up on CSn (keeps encoder deselected during MCU reset), SPI1 run at 2–5 MHz over cable rather than the part's 10 MHz max. AS5047P frame includes parity + error flag — check both every read as a free cable-integrity monitor.

---

## 6. CAN node ID (analog strap)

No spare digital pin budget for a multi-bit ID, so implemented as a single analog strap:

```
3V3 ──[ R_top ]──┬── PA3 (ADC1_IN4)
                 │
                 ├── 100 nF ── GND
                 │
              [ R_bot, per-board stuffed]
                 │
                GND
```

- Keep Thévenin resistance ≤ 10 kΩ; ADC sample time ≥ 247.5 cycles for settling
- 1% resistors → 8 codes comfortable (~410 mV spacing over 0–3.3 V)
- Reserve both endpoints (short / open) as "unprogrammed / fault" so a missing resistor is detectable
- Average 32–64 samples once at boot; latch the value, don't re-read during operation
- **Expansion:** PC4 (ADC2_IN5) is free and physically adjacent — a second strap gives 8×8 = 64 addresses if needed later

---

## 7. Open items / questions pending answer

1. **DRV8323S orientation** — depends on where the IPT015N10N5 half-bridges physically sit. Floorplan currently shows "Power Generation" as the 5 V/3V3 regulators, not the motor half-bridges; their location is still unconfirmed.
2. **AUX1_PULLUP / AUX2_PULLUP** — function not yet specified (pull-up enable via FET/analog switch? resistor-to-rail gate?). Pins PC4/PC5 proposed but not confirmed — drive requirements need clarifying before lock-in.
3. **UART bridge implementation** — confirmed UART bridge (not native USB), but IC vs. pass-through connector not specified. If a bridge IC (CP2102/CH340/FT232) is used, DTR/RTS auto-reset/auto-boot0 lines are not currently allocated (and auto-BOOT0 isn't usable anyway since PB8 is CAN_RX).
4. **Power block topology** (LDO vs. switching buck) — affects layout guidance for the analog-heavy east edge (pins 24–29) that faces it directly.

---

## 8. Reference literature

- **DS12589 Rev 6** — STM32G431x6/x8/xB datasheet: §4.6 (LQFP64 pinout), §4.10 Table 12 (pin definitions/I-O structure), §4.11 Table 13 (alternate functions)
- **RM0440** — STM32G4 reference manual: PWR (`UCPD1_DBDIS`), FLASH option bytes (`nSWBOOT0`/`nBOOT0`), TIM1 break inputs, ADC dual injected simultaneous mode
- **AN4013** — STM32 cross-series timer overview (complementary PWM + dead-time + break)
- **AN2867** — Oscillator design guide (HSE crystal on PF0/PF1)
- **AN4899** — STM32 GPIO configuration for unused/low-power pins
- **SLVSDJ3D** — DRV8320/8323 datasheet: §6 pin functions, §7.6 SPI timing, §11 layout guidelines
- **AS5047P DS000324 v2-00** — §Pin Assignment, §SPI Interface (mode 1, timing)
- **SLLSET0D** — TCAN1051-Q1 datasheet: §5 pin functions (confirmed HGV variant: VIO pin 5, S/silent-mode pin 8)
