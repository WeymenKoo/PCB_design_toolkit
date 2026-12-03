<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Power Topology Selection.md`. His own notes. -->
> [!tip] Quick answer
> Vout < Vin and efficiency matters → buck. Vout > Vin → boost. Small step-down, low noise, low current → LDO.

## Buck
Output below input. Inductor-based, switching, high efficiency. Continuous mode when inductor current never hits zero; discontinuous at light load. See Synchronous Buck Converter.

## Boost
Output above input. Runs on the inductor's resistance to current change:
- Switch closed — current builds through the inductor, energy stored in the magnetic field
- Switch open — the field collapses to maintain current, inductor polarity reverses, source and inductor voltages add in series and forward-bias the diode into the load

That series addition is why the output exceeds the input.

## LDO
Linear pass element. Efficiency is roughly Vout/Vin — a 12 V to 3.3 V LDO throws away most of the input power as heat. But: no switching noise, tiny external component count, fast transient response, trivial layout.

## Choosing
| Need | Use |
|---|---|
| Big step-down, current above a few hundred mA | Buck |
| Step-up | Boost |
| Small drop, low noise, analog or RF rail | LDO |
| Clean rail downstream of a switcher | Buck then LDO in series |

That last row is the common real answer: buck for the bulk conversion, LDO to clean up the sensitive rail.

## To write
Buck-boost, flyback, isolated topologies.

## Sources
- Interview Prep Technical Notes
