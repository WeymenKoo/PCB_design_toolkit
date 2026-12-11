# Engineering checks

## Sourcing
- `[stated]` Every number has a source. Pinouts from the datasheet **pin table**, never from memory.
- `[learned 2026-11-26]` Memory got ISO1042 pin 11 wrong (it is VCC2).
- `[learned 2026-12-03]` An automatic read of an ST datasheet's package figure gave wrong STM32 pin numbers; table 12
  gave the right ones. Tables, never figures.
- `[stated]` Vendor PDFs are never committed to a public repo; record the URL and section.

## After any part change `[stated 2026-12-11]`
Run all three, on every BoM line, before the next stage continues:
1. Parameter check: Manufacturer, MPN, LCSC, Datasheet, Description, JLC Basic/Extended, stock > 1000; JLC match of
   value, package and rating against the LCSC part page.
2. BoM rebuilt from the schematic fields (never edited by hand).
3. Datasheets fetched for new or changed parts, index regenerated (PDFs git-ignored, index with URLs committed).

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

## From his logbook `[stated, EE logbook; FoC design notes]`

Protection
- TVS: VRWM above max operating voltage, IPP above surge current, **VCLAMP below the protected part's abs max**, in that order.
- TVS goes **before** an ORing or blocking diode (connector side); each power input gets its own TVS at its entry.
- TVS returns to **chassis**, by a short direct path; signal ground and chassis join at one point away from TVS returns.
- Rail-clamp TVS (USBLC6 type): reference pin to the rail that powers the protected circuit, locally decoupled.
- Data-line TVS capacitance within the interface budget (USB 2.0 HS about 2 pF).
- Hot-swap: check FET SOA for the soft-start ramp, repeatedly, at temperature.
- Fuse: maximum continuous current vs what the wiring survives, a real gap between them, ambient derating, breaking
  capacity, and whether a fuse belongs there at all.
- Hardware e-stop: independent of firmware, tiered (timer break input in ns, enable gate in µs, firmware in ms), with
  explicit re-arm conditions (FoC e-stop notes).

Components
- Ceramic dielectric: C0G for timing, filters, references; X7R/X7S for decoupling and bulk, with DC-bias derating.
- Resistors: 1.5-2× dissipation margin, then the ambient derating curve; TCR for shunts, dividers, references.
- Divider: load impedance ≥ 100 × R1∥R2; ADC sampling caps read low from high-impedance dividers; top resistor's
  working voltage on HV dividers.
- Decoupling: one cap per power **pin**, placement dominates value, its own GND via at the cap pad (never shared),
  supply routed into the cap pad first, then to the pin.

Debugging habits `[stated, co-op logbook]`
- Verify the measurement chain before believing a reading (a "14 V" was a firmware report; the meter read 13.5 V).
- A protection network that is slower (larger RC) than the part it protects arrives too late: compare time constants.
- ESD: grounding a metal housing can make results worse; test both.
