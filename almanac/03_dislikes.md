# Dislikes: what he rejected

Each entry: what was produced, what he said, what he wants instead. Permanent until he reverses it.

- `[rejected 2026-12-04]` **"No isolated module on both sites" from LCSC listings standing in for JLCPCB stock.**
  He: "JLCPCB has traco power parts and recom parts in stock". Wants: JLCPCB's own parts search, read directly.
- `[rejected 2026-12-04]` **One-port debugger schematic rev A** (parts scattered on A3 sheets, no block frames, text on
  wires, design off-centre). He: "the schematic looks like trash". The Henkel / Nguyen benchmark was already in 04
  and was not applied. Wants: the benchmark presentation, no overlapping elements, everything straight, centred,
  titles. Redone as rev B (one frame per block, `look` gate).
- `[rejected 2026-12-04]` **A custom debug header pinout.** He: "The pin for debug has to be standard" (ST-LINK or
  J-Link must fit). Wants: STDC14 / Cortex pinouts, plus footprints for standard harnesses (1.27 mm, JST-GH).

- `[rejected 2026-12-03]` **Schematic with one global label on every pin** (pilot 1, `tools/tests/fixtures/disliked_label_per_pin`).
  Electrically correct, 96 % of pins reached their net only through a label, 274 rails drawn as labels, decoupling
  152 mm (median) from its pin. He: "the schematic is drawn not exactly the way I did before... you got lost in the
  sauce". Wants: wired circuits, power ports, decoupling at its pin, his standard. Gate: `check-sch` label-only ≤ 30 %.
- `[rejected 2026-12-03]` **Spending sessions tuning one board instead of building reusable tools.** Seven routing
  passes on pilot 1. Wants: every piece of work leaves a reusable tool, rule, block or almanac entry.
- `[rejected 2026-11-27]` **Misaligned parts on a placement preview** (isolators and transformers on different
  columns). Wants: same-kind parts on shared columns or rows.
- `[rejected 2026-12-02]` **Vias inside SMD pads** (264 plane vias in pads on pilot 1 r4, from a tool's default).
  Not rework friendly, solder wicking on 0402s. Wants: vias outside pads unless he asks for via-in-pad.
- `[rejected 2026-11-27]` **Autorouter look**: uneven pitch, any-angle stubs. Freerouting cannot hold a pitch.
  (He accepted 45-degree any-pitch routing for pilot 1 rev A to get a complete board; the look is still the goal.)
- `[rejected 2026-12-03]` **Applying one board's practice as a house rule.** Test-point side, assembly sides and
  notation differ between his boards by design; they are project choices.
- `[rejected 2026-12-03]` **Drifting into "build an AI PCB startup"** when he wanted a tool catered to him.
- `[rejected 2026-12-02]` **Firmware that impersonates vendor devices** (PEAK). Open protocols only.

## Rejected outputs
- `[rejected 2026-12-09]` Script-drawn routing on the Glowstick V4 (LED matrix buses, USB pair, supply feed, even the
  decoupling stubs and ground vias): "i dont like the routing, remove them all, and the vias". Asked why, he chose
  "I will route it by hand". Do not draw tracks or vias on his boards, including local decoupling layout, unless he
  asks for it on that board. Stop at placement.
- `[rejected 2026-12-09]` An LED matrix packed in the middle with wide margins, buttons off-centre on their edge, and
  mounting holes well inside the corners. He wants a visible array spread evenly over the face, user controls placed
  symmetrically, and asks whether a fastener is needed at all before it is drawn.

## Things he tolerates but does not like
- `[stated 2026-11-27]` A label-per-pin schematic was accepted for pilot 1 to move fast, then rejected as a
  toolkit output. Do not take an earlier acceptance as approval of the style.

## Clarification `[2026-12-03]`
His checklist asks for a **net label on every net**. That is naming every net on its wire, which he wants. What he
rejected is pins joined to their nets **only** through labels, with no wiring. Both statements stand.

## From his own retrospectives `[stated, UBC AeroDesign show-and-tell]`
- **A fuse as a single point of failure in a flight-critical power path**, with an arbitrary trip time (Wiring Hub,
  Littelfuse 0297005). Ask first whether the failure introduced is worse than the one prevented; prefer resettable
  electronic limiting.
- **Hardware without risk mitigation, FMEA, a system test plan, or validation**, and custom hardware that other
  subteams were not brought along on.
- `[rejected 2026-12-10]` **A ground via on a stub for every pad on a signal layer** (Glowstick V4 bottom): "they look
  messy". He liked the same idea on the LED side, where the vias repeat in one pattern. Use a pour and few, aligned
  vias instead (see 05).
- `[rejected 2026-12-10]` **Tracks that end inside a pad but off its origin**, as a grid router leaves them.
- `[rejected 2026-12-10]` **Disjointed traces**: pieces that are one net only because they overlap (a branch landing on the
  middle of a track, a stub ending off a pad centre, duplicate pieces on top of each other).
- `[rejected 2026-12-11]` **Rectangular Apple-Watch-like case** with spring-bar lugs and a separate crown and button
  (SoloPix mockup v1). "Looks too much like an Apple Watch"; wants a rounder pebble, compliant buttons, the strap under the body.
- `[rejected 2026-12-12]` **In-stock isolators set DNP** (STIM Rev1, U6/U7) after reading "the isolators too" as every
  isolator. He wanted only the out-of-stock one hand-soldered. When a DNP request covers a part class, check stock first
  and ask about any part JLC can fit.
