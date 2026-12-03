<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Through Hole vs Surface Mount.md`. His own notes. -->
> [!tip] Quick answer
> THT for high power, rework, and things you expect to break or swap. SMD for density, cost, assembly, and everything else.

## Through hole
Choose when:
- Easy soldering and desoldering matters — rework and iteration
- Mechanical robustness matters, especially for connectors taking cable strain
- You intend to swap the part later: experimental designs, or a component prone to failure
- High power parts needing lead-frame heat paths and physical bulk

Costs: poor for dense boards, higher assembly cost, less compact.

## Surface mount
Choose when:
- Density matters
- You're using automated assembly (which you are, if JLCPCB is assembling)
- Cost matters — SMD parts are generally cheaper and the assembly is cheaper
- High frequency, where lead inductance would hurt

Costs: harder rework by hand, less mechanically robust.

## Practical
A design under iteration might use THT for the parts you expect to change and SMD for everything settled. That's a legitimate strategy, not a compromise.

## Related
- Supplier Selection JLCPCB vs Digikey — footprint choice and supplier choice are coupled, because assembly cost depends on whether the part is in the assembler's standard library.

## Sources
- How To Altium
