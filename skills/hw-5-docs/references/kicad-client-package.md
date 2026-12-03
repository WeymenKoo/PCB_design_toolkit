<!-- Merged from the standalone skill "kicad-client-package" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# KiCad client package

Goal: the reviewer unzips, double-clicks the `.kicad_pro`, and sees every part down to its 3D body, with nothing pointing at the sender's machine.

## Before
- KiCad closed (no `*.lck`). The user's hand edits are saved; stage and commit the current state to git first, so the package matches a commit.
- Schematic final: ERC 0. Notes and centring done (see kicad-schematic-relayout).

## PCB
1. Schematic parity: `kicad-cli pcb drc --schematic-parity`. Any parity issue means the user runs Update PCB from Schematic (F8) in KiCad; do not hand-edit footprint fields to hide it. DNP flags count.
2. Refill zones and save: `kicad-cli pcb drc --refill-zones --save-board` (do not combine with `--severity-all`; the CLI rejects it in some builds).
3. DRC again with parity: 0 violations, 0 unconnected, 0 parity.
4. Teardrops: count `(teardrop` entries. kicad-cli cannot regenerate them; if tracks changed after the last GUI save, tell the user to run Edit > Teardrops once.

## Libraries and 3D models
- `sym-lib-table` and `fp-lib-table` point only at `${KIPRJMOD}/lib/...`. No global library paths.
- Every footprint `(model ...)` on the board and in `lib/lib_fp` resolves to an existing file under `${KIPRJMOD}/lib/3d_models`. Script the check. A missing standard model can be fetched from the KiCad packages3D repository (raw.githubusercontent.com/KiCad/kicad-packages3D) into `lib/3d_models`.
- Footprints with no body (test pads, mounting holes, fiducials, logos) need no model; list them so the user knows it is deliberate.
- Export a STEP (`kicad-cli pcb export step`) and check the log for missing-model warnings.

## Zip
- Include: the project folder (`.kicad_pro`, `.kicad_sch` sheets, `.kicad_pcb`, `.kicad_dru`, lib tables, `lib/`, worksheet template, a freshly exported schematic PDF for readers without KiCad) and the Datasheets folder, keeping their sibling layout.
- Exclude: `.history/`, `*-backups/`, `*.kicad_prl`, `*.lck`, `.DS_Store`, `fp-info-cache`, `production/` and `reports/` (fab outputs go stale), helper scripts.
- Name it `<project>_client_review_<YYYY-MM-DD>.zip`, place it beside the project folder, and list its contents with `unzip -l`.
- Over 25 MB: tell the user to share it as a Drive link, not an email attachment.

## Hand back
- One line each: parity, DRC, teardrops, 3D models (count and any added), zip size and path.
- Sending it is the user's action unless they ask Claude to send it and a mail connector is attached; draft the email for review first.
- Merge the matching PR only when the user says so.
