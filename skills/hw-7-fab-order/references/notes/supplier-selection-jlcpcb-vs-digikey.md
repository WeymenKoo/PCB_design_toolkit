<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Supplier Selection JLCPCB vs Digikey.md`. His own notes. -->
> [!tip] Quick answer
> Design to JLCPCB's parts library first, prefer their Basic parts over Extended. Go to Digikey only for critical parts with no equivalent, bulk orders, or urgency.

## Why design around the assembler's library
If JLCPCB is fabricating and assembling, using their stock removes a whole class of problems: no separate sourcing, no consigned parts, no shipping and import costs on components.

**Basic parts** are already loaded on the pick-and-place feeders and occupy permanent positions, so the operator never swaps them. No additional labour charge.

**Extended parts** require the operator to mount a feeder manually. That's roughly $3 per extended component, per order. Three or four Extended parts on a small run is a meaningful fraction of the board cost.

So: pick Basic parts wherever a Basic part will do. Resistors, capacitors, common logic, common regulators.

## When Digikey is the right call
- The part is genuinely critical and no equivalent exists in JLCPCB stock
- You already have enough on a Digikey order that shipping and import cost amortise
- You need something urgently

Digikey is also where you go for component models, footprints, and symbols to import into Altium, regardless of who ultimately supplies the part.

## Design consequence
Component selection and supplier selection happen together, not sequentially. "Is this a JLC Basic part?" belongs in the same breath as "does it meet the spec?"

## Related
- A company engineering-order process is a different situation entirely (not recorded here).

## Sources
- How To Altium
