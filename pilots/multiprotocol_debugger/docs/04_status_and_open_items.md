# Status and open items (2026-12-03, after r4)

## Stage status

| Stage | State | Evidence |
|---|---|---|
| Requirements | Frozen | `01_requirements.md` |
| Napkin calcs | Done | Workbook: Power, Isolation, Timing, Thermal sheets |
| SPICE | Skipped | Digital board; only termination/TVS were candidates |
| Parts | Partly verified | Workbook BoM; see O-12 |
| Power / thermal | Done, estimates flagged | Worst case 493 mA of 500 mA |
| Schematic | Done | 220 parts, 123 nets; KiCad netlist == `gen/netlist_expected.json` |
| Placement | Approved by owner (v2) | `hardware/kicad/MPD_place_a.kicad_pcb`, `images/placement_v2.png` |
| Routing | **In progress, r4: 13 unconnected, rule-clean otherwise** | `hardware/kicad/MPD_auto_r4.kicad_pcb`, `images/routing_r4.png` |
| Firmware | Not started | `firmware/README.md` |
| Enclosure | Not started | |
| Independent review | Not started | |

## r4 result (2026-12-03, KiCad 7.0.11 headless DRC with project rules; KiCad 10 DRC not yet run)

| Measure | r2 | r3 | r4 |
|---|---|---|---|
| Router | own lattice | own lattice | KiCadRoutingTools + own finishing |
| Unconnected | 70 | 54 | **13** |
| Clearance violations | 4 (KiCad 10) | 4 | **0** |
| Isolation (4 mm) and keep-out violations | 0 | 0 | **0** |
| Copper to edge | 14 | 14 | 14 |
| Dangling tracks | 14 | 15 | 0 |
| Run time | ~3 min | ~4 min | ~2 min |

What is still open on r4: all at the RP2040 (U2). Pads 2, 13, 17, 28 (`DBG_UART_TX`, `DBG_SWDIO_OE_N`, `DBG_TDO`, `DBG_AUX2`),
`DBG_UART_RX`, `+1V1` pads 45 and 50, and plane vias for a few `+3V3` / `GND` pads beside it (R16 and neighbours).
The 14 edge items are no-net shell pads of the slide switches and JST-GH mounting pads at the board edge.

**Diagnosis.** With rip-up the board routes except for the RP2040 QFN-56 escape. Its decoupling and series parts sit
too close for every pad to get out and for every power pad to get a via. Board size is free (decision 44), so the
fix is room around U2, not more router work.

Not checked: KiCad 10 DRC, differential-pair coupling and length, return paths, anything on the look of the routing.

## r2 DRC for reference (KiCad 10.0.6)

| Type | Count | Cause |
|---|---|---|
| unconnected_items | 70 | ~29 nets incomplete: QSPI flash, RP2040 debug signals, +1V1, VBUS (10), two CAN-side transformer secondaries, termination nets, ST_USB_DM, CC1 |
| copper_edge_clearance | 14 | PCM12 slide switches and JST-GH mounting pads 0.2 mm from edge: move parts in ~0.3 mm |
| track_dangling | 14 | Stubs from fan-out / failed routes |
| clearance | 4 | ST_USB_DP trace 0.03 mm from CH334R pad 1 at pair entry; trace inside FID2 keep-clear |
| hole_to_hole | 3 | Not yet investigated |
| solder_mask_bridge | 2 | Not yet investigated |
| isolation (4 mm rule) | 0 | Rule areas + per-domain netclasses |

Routing quality not yet acceptable to the owner: 4 of 6 differential pairs fell back to
uncoupled routing (USB at connector, RP2040 side, both CAN pairs); loops around hub and transformer drivers.

## Next steps (Claude decides, decision 29)

1. Give the RP2040 room: escape halo around U2 and a wider USB block (board may grow a few mm), then rerun `gen/route_krt.sh`. Target 0 unconnected.
2. Move the slide switches and JST-GH so their pads clear the edge by 0.2 mm, or confirm the footprints are edge-mount by design.
3. Differential pairs: route USB and CAN pairs with the router's pair tool (`route_diff.py`) before the single-ended pass.
4. KiCad 10 DRC on the owner's machine (needs a connected folder) or a KiCad 10 build in the sandbox.
5. Ground stitching per domain, bottom silkscreen check, aesthetic pass.
6. Close O-6, O-12, O-4. Then Gerbers/BoM/CPL, enclosure, independent review, bring-up plan.

## Open items

| ID | Item | Severity |
|---|---|---|
| O-1 | free-dap JTAG is less tested than SWD (author's statement). First bring-up test. | High |
| O-2 | Confirm dual-channel CAN firmware (candleLight FD or CANnectivity) builds for this pinout | Medium |
| O-3 | free-dap board patch: SWDIO_OE_N on GP10 (active low). Without it SWD does not work. | High |
| O-4 | USB budget: worst case 493 mA, margin ~7 mA | Medium |
| O-5 | Transformer winding creepage vs 4 mm not confirmed | Medium |
| O-6 | Pins not yet read from PDF: BCX53, USBLC6, 74LVC1G125/07, full STM32 and RP2040 vs library symbols | Medium |
| O-7 | LDL1117S50 dropout at 150 mA (needs <= 0.3 V; headroom 0.32 V at VBUS 4.4 V) | Medium |
| O-8 | Bus-fault margin 19% at 58.8 V; do not use on 16S | Low |
| O-9 | Files generated in KiCad 7 format; KiCad 10 upgrades on save; ERC warnings are mostly library-version mismatch | Low |
| O-10 | Designer cannot bench-test: first article is the test; order 5, populate 2 | High |
| O-11 | ERC rerun needed on the 220-part schematic | Low |
| O-12 | No JLCPCB number yet: 8 MHz crystal, BCX53, MMBT3906, connectors, switches, passives. 2N7002 LCSC number from memory. CH334R stock unchecked. | Medium |
| O-13 | PROBE position gives ~3.0 V, not 3.3 V; silkscreen it | Low |
| O-14 | SLCAN support in CAN firmware (for DroneCAN GUI Tool on macOS) | Medium |
| O-15 | ~~Schematic PDF in docs is the 190-part version~~ Regenerated 12-02 (220 parts, 7 pages) | Closed |
| O-16 | r4 checked with KiCad 7 DRC only; KiCad 10 DRC outstanding | Medium |
| O-17 | Routing no longer follows the fixed-pitch look (decision 40) | Low |
| O-18 | KiCadRoutingTools is an external dependency at a moving version (v0.17.4 used); pin a commit in the toolkit | Medium |
