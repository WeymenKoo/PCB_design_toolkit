<!-- Merged from the standalone skill "altium-schematic-color-coding" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Altium schematic colour coding and sheet labelling

One table of signal families drives every colour in the project: object colours on the sheets, the key in the template, and the project net colours. Cosmetic only: no net names, parts, positions or PCB data change.

## Tooling

In the user's library folder: `...\Flight Controller SoM Lib\Tools\Schematic Style\`

| File | Role |
|---|---|
| `generator\spec.py` | Single source: families (`CATS`, dark and tint colour each), classification rules, sheet table (`SHEETS`), title-block values (`PROJECT`), revisions. |
| `generator\layout.py` | Template geometry and reserved areas (title block, key, banner, Top cover panel). |
| `generator\gen.py` | Generates both DelphiScripts into `generator\out\`. Copy them up one folder. |
| `generator\pascheck.py` | Syntax and lint check for the generated scripts. Run after every generation. |
| `generator\sim.py` | Python dry run of the script logic on the SchDocs: numbering, parameter changes, bus families, names with no rule, layout findings. |
| `generator\netcolors.py` | Rewrites project net colours in the `.PrjPcb` from `spec.py`. |
| `FC_Sch_Style.pas` | Run in Altium: `DryRunAllSheets`, `StyleAllSheets`, `StyleActiveSheet`, `CheckLayout`. |
| `FC_Sch_Template.pas` | Builds the `.SchDot` templates (A4, A3, A3_Top with cover panel, A2). |

Procedure and colour table for people: `Docs\FC_SoM_Schematic_Style_Guide.md`. Keep it in step with any change here.

## The two colour systems (the usual source of confusion)

1. **Object colour**: the colour of each net label, port, sheet entry, power port, wire, junction, bus, harness and note on the sheet. Set by `FC_Sch_Style.pas`.
2. **Project net colour**: the swatch in a net's Properties and what Net Color Override (F5) paints over wires and labels. Stored per net in the `.PrjPcb` under `[NetInfos]` as `NetN=NetName=<name>|NetColor=<clName or $00BBGGRR>`. Set by `netcolors.py`.

If labels and nets disagree, the project net colours are stale or hand-picked. Either turn F5 off, or run `netcolors.py` so both use the family colour.

## Classification

A name is matched in this order: exact name, prefix, suffix, contains, MCU pin-name pattern (P + port letter + digits), otherwise the GPIO/Ctrl family. Names that fall through are reported as "no colour rule" so the user can decide. To change a colour or add a rule, edit `spec.py`, never the generated script.

What takes its colour from what:
- Net labels, ports, sheet entries, power ports: their own name.
- Power-rail wires and junctions: traced by connectivity from power ports and power net labels.
- Buses: the net label on the bus, else the port or sheet entry at an end. Bus entries: their bus.
- Harness connectors, entries and signal harnesses: the harness type or attached port.
- Notes: first word. Headings: large free text becomes Arial bold navy.

## Procedure: sheet colours and labels

1. Stage the library scripts, the SchDocs and the `.PrjPcb`. Check what state the project is really in (are titles `*`, are label colours already family colours, is the report folder present) before assuming the script has or has not been run.
2. Edit `spec.py` (rules, `SHEETS` order and titles, `PROJECT` values, `REVISIONS`). Run `gen.py`, then `pascheck.py`. Both scripts must come out clean ASCII with CRLF.
3. Run `sim.py` on the staged SchDocs and read it: overwritten values, names with no rule, layout findings.
4. Commit the scripts and updated guide to the library. Keep the previous scripts in an `_old_vN` folder if the library is not under git.
5. The user runs in Altium: `DryRunAllSheets`, read the report, then `StyleAllSheets`. Full report: `Project Logs FC_Sch_Style\FC_Sch_Style_report.txt` beside the `.PrjPcb`.
6. Verify: Validate PCB Project gives the same messages as before, Design > Update PCB Document lists nothing (or only Change Net Color after `netcolors.py`).

Sheet labelling done by the same run: `Title`, `SheetNumber`, `SheetTotal` in `SHEETS` order, and the title-block fields. A project parameter of the same name wins over the sheet copy. The Top sheet index and revision history are template special strings fed by hidden sheet parameters; the script draws nothing.

## Procedure: project net colours

1. The project must be closed in Altium. Ask. An open project overwrites the `.PrjPcb` on its next save.
2. Re-stage the `.PrjPcb` right before editing. Altium often rewrote it on close.
3. `python netcolors.py "<Altium project folder>"` reports only. Add `--write` to apply. It rebuilds `[NetInfos]` for every net named in the schematics and drops entries for names that no longer exist and auto-named nets.
4. Diff against the staged original: only `NetN=NetName` lines may differ. Preserve the BOM and CRLF.
5. Commit with `expectedMtimeMs`. If rejected, re-stage and reapply to the newer file. Never force.
6. Tell the user: Update PCB will list only Change Net Color items, which are safe to execute. Net colours are display-only: Gerbers, drill, BOM and pick-and-place do not use them. Anything else in the ECO list: cancel.
7. Re-run after nets are added or renamed.

Note for the PCB editor: black (GND) and navy (GPIO/Ctrl) are hard to see on its dark background. Offer lighter net colours for those two if the user uses net colour override there.

## Rules for the DelphiScript (Altium's interpreter is strict and varies by build)

- No `Var` parameters, no `Var` blocks between routines, no local arrays: keep state in globals declared once at the top.
- Do not name anything after a builtin (`Ord`), and avoid locals that shadow globals (Pascal is case-insensitive).
- Avoid `BoolToStr`, `AddStrings` and many-argument `MkSet`. Filter by `ObjectId` in code instead.
- Removing objects while iterating: advance the iterator first, then remove.
- Wrap each pass in `Try/Except`, count failures, and report them instead of stopping.
- Wrap changes in `PreProcess`/`PostProcess` so Ctrl+Z works per sheet.
- The script must never create, move or delete drawing objects, so it stays safe to re-run after the user rearranges a sheet. Anything position-based (deleting inside fixed areas, block moves) does not belong in it.
- Never write project net colours from the script: they travel to the PCB as an ECO. That is `netcolors.py`'s job, with the user's agreement.

## Reporting

Say plainly what was checked offline (syntax check, Python simulation on the real sheets) and what has not been run in Altium yet. List values the run will overwrite, names with no rule, and layout findings, and leave decisions such as status, approver and ambiguous names to the user.
