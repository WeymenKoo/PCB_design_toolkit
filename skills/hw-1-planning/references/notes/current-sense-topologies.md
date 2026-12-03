<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Current Sense Topologies.md`. His own notes. -->
> [!tip] Quick answer
> High-side sensing sees load current and catches shorts to ground but needs a common-mode-capable amplifier. Low-side is simpler but puts impedance in the ground return.

## Stub — to expand

To develop from the workbook and the Power Monitor CAN design:

**High side** — shunt between supply and load.
- Detects shorts to ground
- Ground reference stays clean
- Amplifier must handle common-mode voltage at the rail, sometimes well above its own supply

**Low side** — shunt between load and ground.
- Simple, cheap, ordinary op-amp works
- Introduces resistance into the ground return, so the load's ground is no longer at 0 V
- Blind to a short from load to ground

**Shunt sizing** is the usual trade: larger shunt gives more signal and better SNR, but more dissipation and more voltage burden.

## Practical example
Power Monitor CAN uses a 0.5 mΩ shunt with an INA214 current-sense amplifier. Worth working the numbers back out: what full-scale current does that give, at what output voltage, with what dissipation in the shunt?

## Related
- INA214
- Resistor Power Derating — a sense shunt with poor TCR reads its own self-heating back as measurement error

## Sources
- Interview Prep Technical Notes
