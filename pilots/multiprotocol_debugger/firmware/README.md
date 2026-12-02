# Firmware plan

Not started. No custom firmware project: each MCU runs existing open firmware with small patches.

## Debug MCU: RP2040, free-dap (CMSIS-DAP v2 + VCP)

Pin map (`../docs/MPD_design_workbook.xlsx`, PinMap sheet):
GP0 UART TX, GP1 UART RX, GP2 LED VCP, GP3 LED DBG1, GP9 SWDIO return (optional), GP10 SWDIO_OE_N,
GP11 SWCLK/TCK, GP12 SWDIO/TMS, GP13 TDI, GP14 TDO/SWO, GP15 nRESET, GP16/17 AUX1/2, GP22 sync to STM32, GP25 LED DAP.

Required patch (O-3, blocks SWD):
- Drive GP10 low when the probe drives SWDIO, high otherwise. The target-side 74LVC1G125 is enabled only while GP10 is low.
- SWDIO return reaches GP12 through 470 ohm, so stock read paths keep working.
- Build UF2, test before ordering boards.

Later: PIO-based SWD/JTAG for speed (ceiling ~6-7 MHz through the isolators), SWO, AUX control
(ESP32 boot/EN), JTAG verification (O-1).

## CAN MCU: STM32G0B1CBT6, candleLight FD pinout

PD0/PD1 FDCAN1 RX/TX, PB0/PB1 FDCAN2 RX/TX, PA15 CAN1_EN_N, PB2 CAN2_EN_N, PA3/PA4 LED RX/TX,
PA5 LED DBG2, PA8 sync, PF0/PF1 8 MHz crystal, PA14 BOOT0 button. Empty chip boots to USB DFU.

- Base: candleLight FD firmware or CANnectivity (Zephyr board `candlelightfd`, dual). Confirm one builds (O-2).
- Requirement: SLCAN interface in addition to gs_usb (O-14), for DroneCAN GUI Tool and Mission Planner on macOS/Windows.
- Firmware must drive CANx_EN_N low to transmit; hardware listen-only switch overrides it.
