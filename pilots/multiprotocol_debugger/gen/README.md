# Generator scripts

`design.py` is the single source of truth: every part, footprint, LCSC number and pin->net map.
Everything else is generated from it. Run from this folder.

| Step | Command | Output | Needs |
|---|---|---|---|
| Check | `python3 design.py` | part/net count, single-pin nets | Python 3 |
| Schematic | `python3 gen_sch.py [outdir]` | `../hardware/kicad/*.kicad_sch`, `MPD.kicad_sym`, lib tables, `netlist_expected.json` | KiCad 7 symbol libs at `/usr/share/kicad/symbols` |
| Verify | `kicad-cli sch export netlist --format kicadsexpr -o x.net ../hardware/kicad/MPD.kicad_sch && python3 check_net.py x.net` | diff vs database (must be empty) | kicad-cli |
| Placement | `python3 gen_pcb.py a` | `../hardware/kicad/MPD_place_a.kicad_pcb`, `../build/place_a.json` | pcbnew SWIG (`/usr/bin/python3` with KiCad 7) |
| Critical routing (r1) | `python3 route_a.py` | `MPD_auto_r1.kicad_pcb` | pcbnew |
| Full routing | `python3 route_all.py r3` | `MPD_auto_r3.kicad_pcb/.kicad_pro/.kicad_dru`, `../build/route_r3.json` | pcbnew; ~3 min |
| Routing r3 | `python3 route_r3.py r3 a` (delete `../build/prio_r3.json` first) | `MPD_auto_r3.*`; prints KiCad's unconnected count | pcbnew; ~4 min |
| Connectivity | `python3 uncon.py <board>` | KiCad ratsnest count + per-net hint list | pcbnew |
| **Routing r5 (current)** | `MPD_DX=6 python3 gen_pcb.py f ../hardware/kicad/MPD_place_g6.kicad_pcb` then `MPD_DX=6 ORDER=planes-first sh route_krt.sh r5 ../hardware/kicad/MPD_place_g6.kicad_pcb <KiCadRoutingTools dir>` | `MPD_auto_r4.*`; prints unconnected and DRC counts | pcbnew 7; KiCadRoutingTools v0.17.4 with its Rust module built (`python3 build_router.py`); scipy, shapely; ~2 min |
| Sweep | `sh sweep.sh <KiCadRoutingTools dir> "name DX HALO ORDER" ...` | one score line per configuration, run in parallel | as above |
| DRC | `python3 drc7.py <board>` | counts by type, report beside the board | pcbnew 7 |
| Diagnosis | `python3 diag_alone.py` | per net: routes alone or not | pcbnew; ~1 min |
| Workbook | `python3 mkbook.py` then recalc in LibreOffice/Excel | `../docs/MPD_design_workbook.xlsx` | openpyxl |

Files:

- `sx.py` - minimal s-expression parser/writer and KiCad symbol-library access (flattens `extends`).
- `gen_sch.py` - one sheet per `design.SHEETS` entry; symbols on a grid, one global label per pin; adds PWR_FLAGs.
- `gen_pcb.py` - anchors placed by explicit rules (edge connectors, isolator columns at x = 42/56/70), passives by ring search with domain containment, courtyard inflation and an alignment bonus. Variants a/b/c.
- `route.py` - `Router`: occupancy maps per trace width, A* on a 0.1 mm grid with a 0.4 mm lattice preference, vias on lattice nodes, chamfered output; `pair()` centre-line differential pairs; `fanout()` plane vias.
- `route_all.py` - pairs -> crystals -> power loops -> plane fan-out -> remaining nets; per-domain plane zones (L2 GND, L3 power), isolation rule areas, labels, project rules (`.kicad_pro`, `.kicad_dru` with the 4 mm domain rule).
- `route_a.py` - first critical-net pass (r1), kept for comparison.
- `mkbook.py` - design workbook (requirements, decisions, calcs with live formulas, pin maps, BoM generated from `design.py`).

- `route_krt.sh` + `krt_prep.py`, `krt_addzones.py`, `krt_fab.txt`, `route_finish.py` - r4 pipeline around the external router: prep (edge nudge, grown keep-outs), signals, zone injection, plane vias, rip-up cleanup pass, then labels, rules and DRC.
- `drc7.py`, `uncon.py`, `diag_alone.py` - checks.

- `geom.py` - shared board geometry; `MPD_DX` widens the USB block and the board. Use the same value for every step.

Known issues: see `../docs/04_status_and_open_items.md` and `../docs/05_toolkit_lessons.md`.
The domain of a net is decided by its name prefix (`dom()` in gen_pcb.py and route_all.py); keep net names consistent.
