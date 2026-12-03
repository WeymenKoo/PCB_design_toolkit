<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Ferrite Bead Placement.md`. His own notes. -->
> [!tip] Quick answer
> A ferrite bead is a frequency-dependent resistor, not an inductor. Position on the cable does matter — put it where the noise is being coupled off.

## Stub — to expand

Points to develop:
- A bead's useful property is its resistive component at high frequency, which dissipates noise rather than reflecting it. Selecting by "inductance" misses the point; select on the impedance-vs-frequency curve at your noise frequency.
- DC current rating and DC resistance matter on power rails — a bead in a supply line drops voltage and saturates.
- On cables, position affects which loop the impedance is inserted into. Near the noisy end is usually right, but it depends on the coupling path.
- Bead plus capacitor forms a low-pass filter; the bead alone does less than people assume.

## Sources to work through
- Laird ferrite cable core documentation
- The EE Stack Exchange thread on whether ferrite bead position on a cable matters

## Sources
- Weymens Log
