<!-- Merged from the standalone skill "bringup-plan" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Bring-up plan

Bring-up is where a design meets the physical board and the firmware meets both. Most of what went wrong on past boards was found here and was cheap to find *because* the plan limited what could break at each step. Keep that discipline: nothing is energized or enabled until the step before it has passed and been written down.

## Ask first

- What board, what revision, what changed since last rev
- Bench supply current limit available? Scope channels? Thermal camera or at least a finger test?
- Is there an actuator (motor, heater, HV output)? If yes, the plan gets an unloaded/dummy-load phase before the real load.
- Which firmware build will be loaded first, and does it have a locked dry-run mode?

## Phase 0: before power

- Visual: solder bridges on fine pitch, tombstones, polarity of diodes/caps/connectors, missing parts vs BoM.
- Continuity: every rail to GND for shorts; rail-to-rail; connector pin 1 orientation.
- Pin map audit: compare firmware pin definitions against the schematic *by net name*, pin by pin, for every peripheral enable, chip select and interrupt. Two past "dead" subsystems were a wrong pin in code.
- Default state audit: what do the power stage and outputs do with the MCU unprogrammed or in reset? Pull-ups/downs on enable lines must hold a safe state.

## Phase 1: rails only, current-limited

Bench supply at a low current limit (tens of mA above expected quiescent). Bring rails up one at a time if the board allows. Measure every rail, note the value to the mV, check sequencing and ripple on a scope. Thermal check on every regulator after 2 minutes. Only then raise the limit.

## Phase 2: MCU alive, outputs locked

- Program a build with power outputs compiled out or hard-disabled (e.g. `APP_PWM_OUTPUTS_ALLOWED = 0`). The repo default should be this locked build.
- Verify: SWD, clock, UART/USB link, GPIO toggles on LEDs.
- Peripheral comms before anything else: read a known register (device ID) from every SPI/I²C device. Watch SPI on a scope; open-drain SDO with a slow pull-up shifts bits at speed (fixed on a past board by lowering the clock, then by changing the pull-up).
- ADC sanity: every channel reads a plausible value *and changes* when it should. Verify the HAL actually configured injected/secondary sequences; a frozen reading is a bug, not a quiet channel.
- Add staleness supervision: any slow-loop measurement older than a threshold refuses to arm.

## Phase 3: staged actuation with caps

Define approved test scopes, each with compile-time caps that can't be exceeded from the GUI: e.g. PWM_TEST (no load), PHASE_CHECK / ID_R / ID_L (low current identification), IF_SPIN (open-loop, speed and current cap). Advance one tier at a time (e.g. 0.5 A → 1.5 A → 3 A), and re-check thermals and switch-node waveform at each tier. The switch node must be scoped at least once before full voltage; this was skipped on a past board and is still an open item.

An E-stop that doesn't depend on firmware must exist before Phase 3. If it's the bench supply switch, say so, and put a real one on the Rev-N+1 list.

## Measurement log

Keep a table per phase: measurement, expected, measured, instrument, notes. Record measured numbers as measured; don't round them. Datasheet mismatches (e.g. 98 mΩ phase resistance vs 39 mΩ spec) go in an "unexplained" list, not swept under a tolerance.

## Output format

1. Pre-power checklist (checkboxes)
2. Phase table with pass criteria and the cap for each tier
3. Blank measurement log
4. Findings list, written as findings, not failures
5. Rev-N+1 wishes, each tied to a finding

If the user is presenting results later, the same findings list is the show-and-tell material: safety gets a slide, not the whole talk.
