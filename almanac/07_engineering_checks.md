# Engineering checks

## Sourcing
- `[stated]` Every number has a source. Pinouts from the datasheet **pin table**, never from memory.
- `[learned 2026-11-26]` Memory got ISO1042 pin 11 wrong (it is VCC2).
- `[learned 2026-12-03]` An automatic read of an ST datasheet's package figure gave wrong STM32 pin numbers; table 12
  gave the right ones. Tables, never figures.
- `[stated]` Vendor PDFs are never committed to a public repo; record the URL and section.

## Failure-mode checks (run at napkin stage and again before layout) `[stated]`
- Clamp sets the ceiling: TVS clamp vs FET V_DS / IC abs max at peak current, ≥ 20 % margin.
- Gate charge × f_sw inside the driver's charge-pump current (DRV8323: 25 mA → ~100 nC at 40 kHz with 2× margin).
- OCP that cannot trip (83 A trip at 10 A operation means firmware is the only protection).
- Current-sense amplifier gain vs ADC full scale at every gain setting.
- Sensorless control at stall does not work; zero-speed torque needs an encoder.
- **Shared boot/debug pins**: BOOT0 shared with CAN RX cost him a revision.
- Analog supply separate or filtered for ADC references and sensors.
- Hardware E-stop independent of firmware.
- `[learned 2026-12-03]` Supply minimum at worst-case cable drop: a 4.5 V CAN transceiver on USB VBUS (4.4 V worst).

## Isolation and high voltage `[stated]`
IEC 60664-1 voltage-block method (TI SLUAAR5), cross-checked with IPC-2221B, overlay 61010/60601/62368, × 1.2 for fab
tolerance. Calculator kept in the archive branch (`pilots/multiprotocol_debugger/tools/iec60664_calc.py`).
- `[learned 2026-11-26]` No TVS on a CAN bus that may meet a 14S pack: no part has standoff > 58.8 V and clamp < 70 V.
