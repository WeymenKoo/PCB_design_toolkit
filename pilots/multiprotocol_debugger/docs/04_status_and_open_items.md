# Status and open items (2026-12-03, after r5)

## Stage status

| Stage | State | Evidence |
|---|---|---|
| Requirements | Frozen | `01_requirements.md` |
| Napkin calcs | Done | Workbook: Power, Isolation, Timing, Thermal sheets |
| SPICE | Skipped | Digital board; only termination/TVS were candidates |
| Parts | Partly verified | Workbook BoM; see O-12 |
| Power / thermal | Done, estimates flagged | Worst case 493 mA of 500 mA |
| Schematic | Done | 220 parts, 123 nets; KiCad netlist == `gen/netlist_expected.json` |
| Placement | v2 approved by owner; r5 uses variant g6 (board 126 x 54 mm, room around the RP2040) | `hardware/kicad/MPD_place_g6.kicad_pcb` |
| Routing | **In progress, r5: 12 unconnected** (r4 withdrawn, decision 46) | `hardware/kicad/MPD_auto_r5.kicad_pcb`, `images/routing_r5.png` |
| Firmware | Not started | `firmware/README.md` |
| Enclosure | Not started | |
| Independent review | Not started | |

## r5 result (2026-12-03, KiCad 7.0.11 headless DRC with project rules; KiCad 10 DRC not yet run)

| Measure | r3 | r4 (withdrawn) | r5 |
|---|---|---|---|
| Board | 120 x 54 | 120 x 54 | **126 x 54** |
| Unconnected | 54 | 13 | **12** |
| Clearance, isolation, keep-out violations | 4 / 0 / 0 | 0 | **0** |
| Vias inside SMD pads | 0 | **264** | 22 (not yet classified; thermal-pad vias are fine, others are not) |
| Copper to edge | 14 | 14 | 14 |

r4 looked better than it was: its plane vias were inside the pads. r5 bans that and is the honest number.

Open on r5 (all in the USB block, most at the RP2040): `DBG_TMS`, `DBG_TCK`, `DBG_UART_TX`, `DBG_AUX2`, `RP_XOUT`, `RP_RUN`,
`QSPI_SD2`, `MCU_SYNC_RP`, `ST_USB_DP`, `CAN1_TX`, `VBUS`.

**What the sweep showed.** Width 6 or 10 mm, halo 1.3 or 2.0 mm, three routing orders: 8 to 30 open with no trend, and the
same configuration gave 8 once and 12 once. Global knobs are exhausted. The auto-placer scatters the RP2040's crystal,
flash and decoupling by wire length; a routable QFN needs those parts at designed positions.

Not checked: KiCad 10 DRC, differential pairs, return paths, the 22 in-pad vias, the 14 edge pads, the look.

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

1. RP2040 cell: fixed relative positions for U2, crystal, flash, decoupling, series resistors (from the RP2040 hardware design guide), escape directions planned per side; place as one anchor block. Same for the STM32 and hub if they then become the limit.
2. Make runs repeatable (fixed seeds / ordering) so a one-net change is a real signal.
3. Classify the 22 in-pad vias; fix the edge pads; route pairs with the pair tool.
4. KiCad 10 DRC. Then stitching, silkscreen, aesthetics.
5. Close O-6, O-12, O-4. Then Gerbers/BoM/CPL, enclosure, independent review, bring-up plan.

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
| O-19 | 22 vias inside SMD pads on r5 not yet classified | Medium |
| O-20 | Results not repeatable run to run (spread about 4 open connections) | Medium |
| O-18 | KiCadRoutingTools is an external dependency at a moving version (v0.17.4 used); pin a commit in the toolkit | Medium |
