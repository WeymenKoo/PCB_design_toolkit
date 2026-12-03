# Dislikes: what he rejected

Each entry: what was produced, what he said, what he wants instead. Permanent until he reverses it.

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

## Things he tolerates but does not like
- `[stated 2026-11-27]` A label-per-pin schematic was accepted for pilot 1 to move fast, then rejected as a
  toolkit output. Do not take an earlier acceptance as approval of the style.
