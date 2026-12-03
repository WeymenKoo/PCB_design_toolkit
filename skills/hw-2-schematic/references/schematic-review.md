<!-- Merged from the standalone skill "schematic-review" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Schematic review

The user corrects wrong findings and remembers when a reviewer cries wolf. Precision matters more than coverage: a short list of real issues, each with the pin and the datasheet section, beats a long list of maybes.

## Getting the schematic into context

- **KiCad PDF export**: reference designators and values are vector paths, not text. `pdftotext` returns nothing. Render with `pdftoppm -r 300` (A3 → ~4963×3509 px), then OCR with tesseract. Use a 3×2 tile grid with ~100 px overlap to find regions, then a 5×4 grid with 2–4× LANCZOS upscaling to read small component text. At 600 dpi, scale crop coordinates ×2.
- **.kicad_sch directly**: it's S-expression text; parse it rather than rendering if you need nets. Hierarchical designs: parse each child sheet. Tools that return zero components on the top sheet haven't recursed.
- **Altium**: ask for PDF export or a .SchDoc; `akcli` can read .SchDoc read-only if installed.
- **ERC/DRC**: ask the user to run it in the EDA tool and paste the report; don't reconstruct what the tool already checks.

## Review order

1. **Power tree first**: every rail's source, regulator, max current, sequencing, decoupling at every IC. Draw the tree in text if it isn't obvious.
2. **Each IC against its datasheet**: pin by pin for anything with more than ~16 pins or any driver/PMIC. Check: unused pins terminated as the datasheet says, config pins (mode, gain, address) at the intended level, references and bypass caps present with the datasheet's values, thermal pad connected.
3. **Interfaces**: pull-ups on I²C/open-drain, termination and transceiver standby pins on CAN, series resistance and ESD on USB/external connectors, level compatibility at every domain crossing.
4. **Protection**: TVS clamp vs downstream max rating, reverse polarity, inrush, fuse rating vs trace width.
5. **Debug and boot**: SWD/JTAG reachable, BOOT/reset pins not shared with buses, test points on every rail and critical signal.
6. **ERC triage** (if a report is supplied): group by rule, mark each group real / false positive / needs-info, and say why.

## Known false positives (don't re-flag)

- **Local vs global labels** in KiCad hierarchical ERC produce isolated-pin warnings that are label scope, not opens. Check scope first.
- **Binary-weighted resistor ladders** built from parallel combinations of two values (e.g. 100 kΩ ∥ 24.9 kΩ) are BoM consolidation, not a mistake.
- **Charge-pump / bootstrap caps** on gate drivers connected to pins with odd names (CPH/CPL, BST) are correct per datasheet.
- **DNP parts** present on the schematic for alternate builds are intentional; check the DNP field before flagging.

## Severity and format

Use exactly four buckets:
- **Blocker**: will damage hardware or prevent boot (wrong V rating, missing bypass on a regulator, swapped pins).
- **Fix before order**: works on the bench but fails in the field or costs a respin (no ESD on connector, shared boot pin, missing test point).
- **Consider**: margin, BoM, or layout-impacting (gain choice, extra bulk cap).
- **Note**: style and documentation.

Each item: `[Bucket] Ref/pin — what's wrong — why (datasheet section or standard) — suggested fix`. Finish with what you could not verify and what you'd need to verify it.
