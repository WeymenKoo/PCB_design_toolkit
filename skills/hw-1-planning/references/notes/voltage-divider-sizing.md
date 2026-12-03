<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Voltage Divider Sizing.md`. His own notes. -->
> [!tip] Quick answer
> Vout = Vin × R2/(R1+R2). Keep the pair in roughly 1k–100k: small enough that the load doesn't shift it, large enough that you aren't burning current.

## Why it matters
The divider is the most common circuit in existence and the one most often built without thinking. Two requirements pull in opposite directions:

- **Small resistors** → stiff output, better regulation under load, insensitive to the load's input impedance
- **Large resistors** → less wasted quiescent current

## How to actually pick
1. What voltage does the load need, and how precisely?
2. What is the load's input impedance? If it's an ADC or op-amp input, its impedance must be much greater than the divider's Thevenin resistance — a factor of 100 or more is a comfortable target.
3. Size the pair so the divider's output impedance R1∥R2 is small relative to the load, then push both values as high as that allows.

## Detail
Thevenin output impedance of the divider is R1∥R2. That, with any input capacitance on the load, also sets a low-pass corner — sometimes useful, sometimes an unwanted delay on a sense line.

## Gotchas
- ADC input sampling capacitance charges from your divider. Too-high impedance means the ADC reads low.
- Tolerance stacks: two 1 % resistors give a worse-than-1 % ratio in the worst case.
- On a high-voltage sense divider, the top resistor sees most of the voltage — check its maximum working voltage, not just its power rating.

## Example from practice
The Power Monitor CAN board uses a 20k : 2k divider for voltage sensing.

## Seen in
- Power Monitor CAN

## Sources
- Interview Prep Technical Notes
