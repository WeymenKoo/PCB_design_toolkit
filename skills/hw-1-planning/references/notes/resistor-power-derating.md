<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Resistor Power Derating.md`. His own notes. -->
> [!tip] Quick answer
> Spec a resistor rated for at least 1.5–2x the calculated dissipation, then check the manufacturer's temperature derating curve at your actual ambient.

## Why it matters
Resistor power ratings are quoted at a stated ambient, often 70 °C, and fall off linearly above it. A resistor sitting next to a hot converter in a sealed enclosure in Texas is not operating at 25 °C.

## Detail
Dissipation is P = I²R = V²/R. Take the worst case, not the nominal — fault currents, startup transients, and stalled-motor conditions are where resistors actually die.

Then apply, in order:
1. Design margin: 1.5–2x the calculated dissipation.
2. Ambient derating from the datasheet curve.
3. Self-heating effects on resistance if the part has a meaningful temperature coefficient.

## Temperature coefficient
TCR matters separately from power. A 100 ppm/°C part in a 10 °C swing shifts about 0.1 %. That's irrelevant in a pull-up and unacceptable in a current-sense shunt or a voltage reference divider.

Where TCR bites:
- Analog — drift changes amplifier gain and filter response
- Timing — RC time constants skew
- Precision sensing — a shunt that self-heats reads its own error back to you

## Rules of thumb
- Pull-ups, LED limiting: 5 % is fine.
- Feedback dividers, gain setting: 1 %.
- References, shunts, precision instrumentation: 0.1 % or better, and check TCR explicitly.

## Gotchas
- Automotive and aerospace ambient ranges make TCR a first-order concern, not a footnote.

## Seen in
- Shunt selection for the LM5069 hot-swap design, Sept 2024

## Sources
- Interview Prep Technical Notes
