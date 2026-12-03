<!-- Merged from the standalone skill "ltspice-package" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# LTspice package

The user runs the simulations personally and may have to defend the results to a client or reviewer. So the deliverable is a package they can open and run, with every directive already in the schematic, and every result-statement traceable to a figure. The user builds understanding from first principles; don't hand over a black box.

## Building a deck

**Folder layout**
```
<project>-sim/
├── README.md          # what each file tests, how to run, expected runtime
├── 01_<test>.asc      # one schematic per question, numbered in run order
├── 02_<test>.asc
├── lib/               # third-party models, with source URL in README
├── results/           # user drops .raw/.log and screenshots here
└── make_figures.py    # optional: regenerate plots from .raw files
```

**Schematic rules**
- Human-readable: labelled nets, components placed to read left-to-right (source → circuit → load), comments on the sheet explaining what the test asserts.
- All `.tran`, `.ac`, `.step`, `.meas`, `.param` directives placed on the sheet. No separate netlist tweaks.
- Parameters at the top as `.param` so sweeps are one edit.
- `.meas` statements for every number the README promises, so the log file contains the answer and nobody reads it off a cursor.
- Vendor models in `lib/` with a note on where they came from and which version. Generic op-amp models are fine for topology decisions; label every number derived from them as model-dependent.

**Test set for an analog block** (pick what applies)
1. DC operating point and headroom at supply corners
2. Transfer function / AC response, flat band and corner
3. Step response: settling to 1%, overshoot stated relative to final value
4. Loop gain via Middlebrook or Tian probe; report with closed-loop evidence too (kick damping, AC peaking), since measured T often doesn't predict closed-loop peaking in bootstrapped or nested loops
5. Worst-case corners (tolerance extremes) before Monte Carlo; Monte Carlo with stated N and distribution
6. Fault cases: open load, short, rail loss, power-up order
7. Ripple/PSRR vs the real converter frequency, with harmonics marked against the loop's peaking band

## Reviewing a deck or its results

Go figure by figure; a claim without a figure number is not a result.
- Does the stated number match the plot? Check units and whether "error" is amplitude or phase (a capacitive output impedance gives a phase lag that looks like a gain error).
- Overshoot and settling: relative to what? From what edge rate? Don't infer damping ratio from a step with an unrealistically fast edge.
- Open-loop vs closed-loop consistency: if Nyquist distance predicts peaking the closed-loop plot doesn't show, mark it "not yet reconciled" rather than inventing an explanation.
- Macromodel limits: currents or voltages outside the model's supply range are estimates. Say so in the caption.
- Component stress: V_CE/V_DS/V_R at the worst rail option against the datasheet absolute max, with margin.
- Housekeeping: duplicated captions, stale N in Monte Carlo text, placeholder slides, wrong frequency labels.

Output of a review: **Must-fix** (technical), **Wording** (claims that overstate or mislabel), **Housekeeping**, then **Derived requirements** for the blocks downstream (DAC source impedance, rail ripple limit, interlock latency, telemetry resolution), because the point of the sim is to set those numbers.
