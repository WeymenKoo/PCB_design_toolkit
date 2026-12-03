---
name: hw-8-harness
description: Use for cables, wire harnesses and board connectors - choosing a connector family and pinout, crimping and de-pinning Molex MX150, Deutsch DT/DTM, M12 CAN pigtails, splices, and checking crimps against IPC/WHMA-A-620.
---

# Connectors and harnesses

A board is only as reliable as the cable that feeds it. Choose the connector with the harness in mind, write the
pinout once, and build and check crimps to a standard.

## Choosing a board connector

1. Function and current per pin (with margin), voltage, mating cycles, vibration, sealing, the cable it mates with.
2. Use an existing convention where one exists, so off-the-shelf cables work: Pixhawk/Dronecode for JST-GH I2C,
   UART and CAN (DroneCAN), CiA 303-1 for DE-9 CAN, the ARM 10-pin for SWD.
   Worked example: `references/notes/external-connector-architecture.md` (his FoC controller: encoder, I2C, UART
   debug, SWD, e-stop line).
3. Keyed and polarised; no two connectors on one board that accept each other's cable.
4. Put protection (TVS to chassis) at the connector, before anything else (`hw-1-planning`, ESD notes).
5. Place on the board edge it faces in the enclosure; strain relief for any cable that moves (`hw-3-layout`, `hw-6-mech-cad`).
6. Pinout table in the schematic and in the project README: pin, net, wire colour, mating part number.

## Building and checking

| Task | Note |
|---|---|
| Molex MX150: mate, unmate, de-pin; CPA and TPA | `references/notes/molex-mx150-crimping-and-depinning.md` |
| MX150L is not MX150 (different crimper) | `references/notes/molex-mx150l-differences.md` |
| Deutsch DT / DTM pinning, retainer colours | `references/notes/deutsch-dt-and-dtm-connectors.md` |
| 5-pin M12 CAN pigtail: stripping, shield, strain relief | `references/notes/can-m12-pigtail-termination.md` |
| Solderless sealed splices | `references/notes/perma-seal-butt-splice.md` |
| Crimp acceptance | `references/notes/ipc-620-crimp-standard.md` (IPC/WHMA-A-620; the standard itself is not stored here) |

Every crimp: right tool for the exact terminal family, pull test, secondary lock (TPA/retainer) fully seated, and
continuity per pin end to end with no core-to-shield continuity. A tool that "looks right" is the most common fault.

## Records

Harness drawing or table per cable (both ends, pin to pin, wire gauge and colour, length, labels), kept beside the
board files and listed in the project entry in `almanac/09_projects.md`.

## The almanac (read first, update last)

`github.com/WeymenKoo/PCB_design_toolkit` is the user's PCB almanac. Before work: `CLAUDE.md`, then
`almanac/00`-`03` (profile, likes, **dislikes**) and the file for this stage. Never produce anything listed in
`almanac/03_dislikes.md` without asking. When the user states a preference, rejects an output or finishes a board,
record it in the almanac as `CLAUDE.md` describes and merge by pull request.
