# Status and open items (2026-12-02, after r3)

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
| Routing | **In progress, r3: 54 unconnected** | `hardware/kicad/MPD_auto_r3.kicad_pcb`, `images/routing_r3.png` |
| Firmware | Not started | `firmware/README.md` |
| Enclosure | Not started | |
| Independent review | Not started | |

## r3 result (2026-12-02, KiCad 7.0.11 ratsnest in the sandbox; full KiCad 10 DRC not yet run on r3)

| Measure | r2 | r3 |
|---|---|---|
| Unconnected (KiCad ratsnest) | 70 | **54** |
| Plane fan-out failures | not logged | 9 (+3V3) |
| Signal nets failed | about 29 | 17 |
| Differential pairs coupled | 2 of 6 | 2 of 6 (no change) |
| Vias | 0.6 / 0.3 mm | 0.45 / 0.2 mm |
| Schematic netlist vs database | 0 diffs | 0 diffs |

Still open on r3: `+1V1`, `VBUS`, `ST_USB_DM`, `SEC1_A/B`, `QSPI_SD1`, `CAN1/2_SILENT`, `LED_RX_A`, and nine `DBG_*` nets
(RP2040 to the debug isolators). Clearance, edge, hole and mask counts are unknown until KiCad 10 DRC runs.

**Diagnosis (corrected 2026-12-03).** The first reading was "floorplan limit in the USB block". Moving the RP2040 to
the gateway (variant e) made it worse (78), and `gen/diag_alone.py` shows 13 of 15 persistently failing nets route
cleanly when they go first. So the placement has the capacity; the router does not find it, because it routes in a
fixed order and cannot rip up. Two nets (`DBG_SWDIO_OE_N`, `QSPI_SD1`) fail even early: likely RP2040 pad-escape geometry.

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

1. Try KiCadRoutingTools (open-source A* router with rip-up, CLI) on `MPD_place_a`; compare unconnected count with r3.
2. If it cannot hold the owner's look or the isolation rules: give `route.py` removable occupancy and negotiated rip-up.
3. Fix the two pad-escape failures at the RP2040 (QFN breakout template).
4. Breakout templates for the four uncoupled pairs.
5. KiCad 10 DRC; loop until unconnected = 0 and clearance = 0. Then aesthetics, stitching, silkscreen.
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
| O-16 | r3 has had no KiCad 10 DRC; only the KiCad 7 ratsnest count | Medium |
