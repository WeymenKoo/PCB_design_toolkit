<!-- From Weymen's EE logbook (Obsidian), `02 Procedures/CAN M12 Pigtail Termination.md`. His own notes. -->
> [!tip] Quick answer
> 5-pin M12. Most devices are female, so a harness built for them takes the male-ended pigtail. Strip in 2–3 shallow passes so you don't nick the cores.

## Context
The CAN cable used at Dometic — often called a pigtail — uses 5-pin M12 connectors. Most devices carry a female M12, so when asked to make a CAN harness for one, use a pigtail with the **male** end.

## Stripping the outer jacket
1. Use the jacket stripping tool.
2. Make **2–3 rounds of shallow cuts** rather than one deep cut. One deep cut nicks the inner core insulation and you won't necessarily see it.
3. If the sleeve still isn't fully through, finish with a knife rather than forcing the tool deeper.

## Removing shielding
Use side cutters to remove:
- The woven copper mesh
- The tensile cord
- The aluminium shielding foil

## Strain relief
Heat shrink over the transition area where the outer sleeve ends and the core wires begin. This is the point that flexes and it's where cores break.

## Verification
- Continuity per pin end to end
- No continuity between any core and shield
- Heat shrink covers the full transition with no exposed braid

## Related
- IPC 620 Crimp Standard
