<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/IPC 2221 Trace Width.md`. His own notes. -->
> [!tip] Quick answer
> IPC-2221 sets trace width from current and allowable temperature rise. Use a calculator; check whether the trace is internal or external.

## Detail
Width depends on current, acceptable temperature rise above ambient, copper weight, and whether the trace is on an external layer (cooled by air) or internal (buried, worse cooling). Internal traces need substantially more width for the same current.

Altium's IPC-2221 calculator is the convenient tool.

## Rules of thumb
- 10 °C rise is a conservative default; 20 °C is common in space-constrained designs.
- External layers carry more current than internal for the same width.
- The standard covers steady state. Short pulses can exceed these numbers; long thin traces can also be limited by voltage drop rather than heating.

## Also check
- Voltage drop along the trace, especially on low-voltage high-current rails — often the binding constraint before temperature is
- Copper pours as an alternative to wide traces for high current
- Via current capacity — a wide trace necking down to a single via is the actual bottleneck

## Related
- Wiring Hub and Power Distribution System delivered 10–15 A on a 2-layer board, which makes this calculation load-bearing.

## Sources
- IPC-2221
- Altium IPC-2221 calculator
