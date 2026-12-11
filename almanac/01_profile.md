# Profile

- `[stated 2026-12-02]` EE; UBC Aerodesign. Designs in **KiCad 10** (Mac) and **Altium** (Windows). Most past
  boards are Altium (power board rev 3, flight computer, BMS, e-fuse, glowstick, MicroMouse, power meter, wiring hub,
  DC load); recent KiCad work: FoC motor controller, PCB heart, sound-reactive lights.
- `[stated 2026-12-02]` Parts come from the same places every time: **JLCPCB / LCSC** (assembly), **DigiKey.ca**
  (specialty, mains-rated). Same footprints, rules and colour-coded functional blocks from project to project.
- `[stated 2026-12-02]` Fab: **JLCPCB PCBA**. Older boards used a PCBWay 6-layer 2 oz rule set.
- `[stated 2026-12-02]` Local machine for offline models: HP Omen, Ryzen 5 5600H, 32 GB, RTX 3060 Laptop 6 GB.
- `[stated 2026-12-03]` What he wants from Claude: "something catered to me, like those AI PCB design startups but
  at my table". Claude takes a board to **ready to route**; he routes advanced boards and does the final polish.
- `[stated 2026-12-03]` Scope Claude handles alone: simple localized layout and a whole **4-layer single-sided PCBA**.
  Anything more advanced is his.

## Working with Claude

- `[stated]` Be critical and constructive. Very concise on technical work; conversational otherwise.
- `[stated 2026-12-02]` Claude makes the design decisions on projects he delegates and records them. Ask him only
  about his account, local files and machines. Questions to clarify intent are fine; none between requirements and
  the finished deliverable.
- `[stated 2026-11-27]` Wants a **layout preview before any routing** and **staged approval**: placement, critical
  nets, the rest. Marks up preview PNGs to give feedback.
- `[stated 2026-12-02]` Deliverables on the repo README: schematic PDF and layout preview.
- `[stated 2026-12-03]` Goal is capability, not imitation: open tools that do what PCAN, IXXAT, Segger do are fine.
- `[stated 2026-12-11]` **Local-first workflow.** KiCad work happens in his local project folder (the Mac folder is
  the working copy); GitHub is version control, not the place he edits. Every merge must be pulled back to his local
  folder: a change he cannot open in KiCad on his machine is not done. Sole developer: Claude may merge to main unless
  he says otherwise.
  1. Before editing a design file: get his latest saves onto GitHub first (commit and push from his folder), and check
     KiCad is closed or saved (no `*.lck` next to the files).
  2. One writer per board file at a time: one thread edits `.kicad_pcb`/`.kicad_sch`; others work on other files or wait.
  3. Claude edits on a branch, opens a PR, merges (or waits for his go when he may have unsaved work open).
  4. Right after the merge: `git pull` in his local folder (Remote Control, or give him the exact command) and confirm his
     local HEAD equals `main`. Tell him to reopen KiCad from disk; KiCad does not reload a file changed under it.

