<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/TVS Diode Key Specifications.md`. His own notes. -->
> [!tip] Quick answer
> Set VRWM above your max operating voltage, IPP above your surge current, and VCLAMP below the protected part's absolute maximum. Those three, in that order.

## The five specs that matter

**VRWM — reverse working maximum voltage.** The voltage the diode sees in normal operation without significant leakage. Must sit above your maximum normal operating voltage, including tolerance and transient-free overshoot.

**VBR — breakdown voltage.** Where the diode starts conducting, conventionally defined at 1 mA. Design so nominal voltage stays below VRWM rather than below VBR — that's what keeps system leakage low. During a surge, VBR is where clamping begins, so lower VBR means better protection.

**IPP — peak pulse current.** The most current the diode can conduct during a transient. Must exceed the expected surge current, with temperature derating applied. Reference it to your actual waveform, not a generic one.

**VCLAMP — clamping voltage.** What the protected circuit actually sees during the event: VBR + Isurge × RDYN. This must be below the protected part's absolute maximum rating. Datasheets always quote VCLAMP relative to a specific ISURGE and reference waveform.

**RDYN — dynamic resistance.** Internal resistance during conduction. Lower RDYN → tighter clamping.

## Also check
- **Polarity.** Unidirectional for DC rails; bidirectional for AC or reversible-polarity systems.
- **Leakage current.** Matters on power-sensitive or battery systems.
- **Capacitance.** The TVS looks like a capacitor to your signal. On high-speed lines this degrades signal integrity and slows edges — use low-capacitance parts on data lines.

## Gotcha
The trap is picking on VBR alone and discovering the clamp voltage under real surge current is well above what the protected IC can survive. VCLAMP is the spec that decides whether the protection works.

## Sources
- Interview Prep Technical Notes
