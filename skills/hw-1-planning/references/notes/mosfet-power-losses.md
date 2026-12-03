<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/MOSFET Power Losses.md`. His own notes. -->
> [!tip] Quick answer
> Two buckets: conduction loss (I²·Rds(on), dominant at high current and low frequency) and switching loss (dominant at high frequency). Turn-on and turn-off are calculated separately.

## Conduction loss
I²·Rds(on)·D. Rds(on) rises substantially with junction temperature — check the datasheet curve at your actual Tj, not the headline 25 °C number. This loss dominates in high-current, low-frequency applications and in a synchronous rectifier.

## Switching loss
Energy burned during the transition, while the device is simultaneously carrying current and holding voltage. Proportional to switching frequency. Turn-on and turn-off are computed with the same form of expression and summed.

## In a synchronous buck
The two FETs have completely different loss profiles, which is why they're often different parts:
- **High-side (S1)** — switches under load, takes the switching loss
- **Low-side (S2)** — conducts freewheeling current, takes conduction loss, negligible switching loss

Deadtime between them prevents shoot-through.

## Design consequence
This is the mechanism behind the switching-frequency trade-off in Synchronous Buck Converter: lower frequency cuts switching loss but demands larger inductance and output capacitance to hold ripple and transient response.

## To do
Work through TI's application note and add the actual expressions with a worked example from the AeroDesign buck.

## Sources
- TI SLYT664 application note on MOSFET power loss
