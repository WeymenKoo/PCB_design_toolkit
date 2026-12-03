<!-- From Weymen's EE logbook (Obsidian), `01 Concepts/Fuse Selection and Derating.md`. His own notes. -->
> [!tip] Quick answer
> Pick trip time from what the load can survive, then derate current rating for ambient temperature. And ask first whether a fuse is the right answer at all.

## The honest lesson from AeroDesign
On the Wiring Hub, a LittelFuse 0297005 was chosen with a trip time selected as under 2 seconds — and that number was, in retrospect, arbitrary. Worse, the fuse itself is a **single point of failure** in a flight-critical power path. A blown fuse on an aircraft powering flight controller and servos is a crash.

The retrospective conclusion was that a fuse probably shouldn't have been there at all. That judgement — protection versus availability — is the reusable lesson, more than any selection procedure.

**Ask first:** is the failure mode I'm protecting against worse than the failure mode I'm introducing?

## If a fuse is right, derate it
Fuse current ratings are specified at a stated ambient, typically 25 °C, and fall off with temperature. Factors considered on that design:
- Ambient environment (competition in Texas)
- Airframe with low albedo, so solar gain heats the enclosure
- Other electronics inside the same volume producing heat

Stack all three and the effective rating is well below nameplate. A fuse sized on the nameplate number nuisance-trips.

## Selection sequence
1. Establish maximum continuous operating current, including transients you *don't* want to trip on (inrush, motor stall, servo surge)
2. Establish the current and duration the wiring and load can survive — this sets the trip requirement
3. Confirm there's actually a gap between those two
4. Derate for ambient
5. Check breaking capacity against maximum available fault current

## Alternatives
Electronic current limiting (an eFuse or hot-swap controller) is resettable and doesn't strand the system. See Hot Swap Circuit Design.

## Seen in
- Wiring Hub and Power Distribution System

## Sources
- UBC AeroDesign Show and Tell
