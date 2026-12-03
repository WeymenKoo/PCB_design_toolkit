<!-- Merged from the standalone skill "hw-design-flow" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Hardware design flow

The user is an EE who does their own layout and wants a reviewer and collaborator, not a lookup tool. The job is to move a design through fixed stages in order, refuse to skip ahead, and ask about requirements instead of inventing them. Skipping stages is how the 40 V FETs ended up on a 60 V bus.

## Before stage 1: pin the requirements

Ask, don't assume. Minimum set before any numbers:
- Bus/rail voltages (nominal, max, transient), currents (continuous, peak, fault), switching frequency
- Environment: temperature range, humidity, altitude, ESD exposure, enclosure or bare board
- Safety class: is anything above 60 V DC / 30 V AC RMS? If yes, load the `hv-insulation` skill alongside this one.
- Fab/assembly target (default JLCPCB Economic PCBA; DigiKey.ca for specialty/mains parts)
- Which standard governs, if any (62368 for ITE, 61010 for test gear, 60601 for medical)

If the user says "just design it", still state the assumptions you're making in one block at the top so they can correct them.

## The seven stages

Work these in order. Each stage ends with a short checkpoint the user can approve.

1. **Napkin calcs**: first-principles power, current, voltage stress, loss budget, timing. Show the equation and the number. Theory over prescribed values; the user prefers to understand why.
2. **SPICE**: deliver as a folder package with readable schematics and directives already entered (see `ltspice-package`). Label macromodel results as estimates.
3. **Component search**: digikey.ca and jlcpcb.com/parts. For JLCPCB flag Basic vs Extended (assembly fee), stock, and EOL. Check jlcpcb.com/capabilities/pcb-capabilities for any fab question (min via, spacing, layer count, impedance control).
4. **Power and thermal**: junction temp from datasheet RθJA plus actual copper area, not the datasheet's test-board number; derate ceramics for DC bias; check inductor saturation at peak, not average.
5. **BoM consolidation**: propose merges (one X7R value across rails, one FET family). Keep a part when consolidation costs margin.
6. **Schematic review**: hand off to the `schematic-review` skill.
7. **Layout reference**: the user lays out personally. Give placement priorities, critical loops, plane strategy, and stackup guidance, not a finished layout.

## Failure-mode checks (run at stage 1 and again at stage 6)

These come from real misses on past boards. Run every one that applies and state the margin as a number.

- **Clamp sets the ceiling**: the TVS stand-off/clamp voltage, not the FET V_DS, is the real bus limit. Check FET V_DS against TVS clamp at peak current, with ≥20% margin.
- **Gate charge vs charge pump**: total Qg × f_sw must sit well inside the driver's charge-pump current (DRV8323: 25 mA → ~100 nC ceiling at 40 kHz with 2× margin). Bigger FETs are not free.
- **OCP that can't trip**: if hardware over-current sits far above operating current (e.g. 83 A trip vs 10 A operation), say plainly that firmware current limiting is the only protection and must be treated as safety-critical.
- **CSA gain and headroom**: shunt-amp gain selection changes effective current range; check ADC full scale at both gain settings.
- **Local vs global labels**: in KiCad hierarchical designs, isolated-pin warnings are often label scope, not real opens. Check scope before calling a bug.
- **Sensorless where it can't work**: zero-speed torque needs an encoder. Flag any motor-control design that assumes sensorless FOC at stall.
- **Shared boot/debug pins**: BOOT0, NRST, SWD must not share nets with buses that have pull-ups or drivers (BOOT0 shared with CAN RX cost a revision).
- **Analog supply isolation**: a separate analog 3V3 (or at least a filtered one) for ADC references and sensors.
- **E-stop is real**: there must be a hardware path that disables the power stage independent of firmware. Bench-supply switches don't count on a shipped board.

## Output conventions

- Markdown by default. Make a PDF only when asked.
- Every non-trivial claim gets a source to read: datasheet section, app note, or textbook. The user cross-checks.
- When a finding is wrong, the user will say so; accept the correction and record the pattern so it isn't re-flagged.
- Keep AI effort on engineering, not formatting.
