<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Hot Swap Circuit Design.md`. His own notes. -->
> [!tip] Quick answer
> Controls inrush when a board is connected to a live bus by ramping a series FET on slowly. The FET must survive that ramp inside its safe operating area.

## The problem
Plugging a board with bulk capacitance into a live supply draws an enormous inrush current — the capacitor is effectively a short at t=0. That current can trip upstream protection, brown out neighbouring boards, weld connector pins, or destroy the capacitor.

## The mechanism
A hot-swap controller drives a series MOSFET's gate slowly (soft-start), so the FET spends a controlled period in its linear region, limiting dI/dt into the load capacitance. It also typically provides current limiting, overcurrent shutdown via a sense shunt, and undervoltage/overvoltage lockout.

## SOA is the constraint
During soft-start the FET simultaneously holds significant Vds and passes significant Id — precisely the condition its safe operating area curves describe. The design question is whether the FET survives that time in that region, repeatedly.

This drives:
- FET selection toward parts with generous SOA and good junction-to-case thermal resistance, not just low Rds(on)
- Thermal stability analysis, since a hot FET in linear mode can thermally run away
- Soft-start timing — slower ramp is gentler on upstream supply but harder on the FET

## Worked example — LM5069 design
Requirements from the Project Z power board:
- Input 18–60 V, nominal 52 V
- 10 A limit
- 50 µF load capacitance
- Operating temperature 77 °C

Shunt: PMR25HZPFV4L00, revised from 10 A to 17.5 A when the spec changed.

FET selection criteria used:
- Id at 25 °C ≥ 20 A
- Rds(on) max between about 1.05 mΩ and 3.04 mΩ
- Vdss 80–150 V
- Surface mount, N-channel

Candidates compared: SIR120DP, SIR580DP, PSMN4R8-100BSEJ, SISS22LDN. SIR580DP was selected for lower Rds(on) than the SIR120DP at modestly higher cost; the TI-recommended part from their EVM was several times the price.

See LM5069.

## Related
The soft-start resistor is a good candidate for a pulse-withstanding part.

## Seen in
- Project Z Power and Control Units

## Sources
- Weymens Log
- Interview Prep Technical Notes
