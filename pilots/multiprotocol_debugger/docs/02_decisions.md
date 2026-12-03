# Decision log

Newest decisions at the bottom. "Superseded" entries are kept so the reasoning trail is visible.

| # | Date | Decision | Why | Source |
|---|---|---|---|---|
| 1 | 11-26 | ~~Single STM32G474 with merged CMSIS-DAP + gs_usb + CDC firmware~~ (superseded by 9) | Cheapest single-chip option | Initial proposal |
| 2 | 11-26 | Two isolated domains (debug, CAN) instead of one USB isolator | One USB isolator ties CAN ground to debug ground; fails when the debugged MCU sits on pack potential and CAN on chassis | Architecture review |
| 3 | 11-26 | ISO67xx-class isolators as level shifters | 1.71-5.5 V both sides, no separate shifter stage | TI SLLSFJ6 |
| 4 | 11-26 | 4 mm rule on all barriers | IEC 60664-1 worst case 2.6 mm (debug-CAN 144 V, PD3 2.5 mm) x 1.2 fab tolerance = 3.1 mm | `tools/iec60664_calc.py`, TI SLUAAR5 |
| 5 | 11-26 | CAN FD spec 1 M / 5 M; 8 M stretch dropped | ISO1042 limit; loop delay 215 ns > 200 ns bit, so TDC mandatory | TI SLLSF09 |
| 6 | 11-26 | ISO1042 (+/-70 V) over ISO1044 (+/-58 V) | Owner's pack up to 60 V | TI datasheets |
| 7 | 11-26 | ~~B0505S isolated module~~ -> SN6505B + 1:1.3 transformer + LDO | Module needs 20 mA min load (idle load 5.6 mA) and rises above 5.5 V; is through-hole | Mornsun B0505S-1WR3L; TI SLLSEP9 Table 9-3 |
| 8 | 11-26 | ~~candleLight on G474~~ -> CANnectivity / candleLight FD | candleLight README: G431 not supported; CANnectivity supports FD, multi-channel, HW timestamps | Repo READMEs |
| 9 | 11-26 | Two MCUs behind a USB hub: RP2040 (free-dap) + STM32G0B1 (candleLight FD pinout) | Owner needs JTAG day one; merged firmware does not exist and cannot be bench-tested by the designer. Each half gets its own USB link. | Owner answer: all four target families |
| 10 | 11-26 | Hub CH334R (QSOP-16) instead of CH334F | Reviewed KiCad library symbol, no config pins | WCH CH334DS1 |
| 11 | 11-26 | SWDIO split into OUT, IN and OE across the barrier; OE active low on GP10 | Tri-state info must cross the barrier; isolator outputs default high so active-low keeps the buffer off at boot. Needs a free-dap board patch. | Analysis |
| 12 | 11-26 | Third isolator carries "USB off"; pulls EN2 of the others low via 2N7002 | Unpowered probe left on a live target must not drive it | ISO6741 EN2 |
| 13 | 11-26 | Pull-ups on nRESET, UART TX, SWDIO_OE at the RP2040 | RP2040 pins reset with pull-down; target would sit in reset during probe boot | RP2040 datasheet |
| 14 | 11-26 | Target power switch TARGET/PROBE; PROBE path = limiter (0.65 V / 10 ohm, ~65 mA) + LDO + Schottky (~3.0 V) | Protect USB budget and back-feed | Power sheet |
| 15 | 11-26 | Hardware listen-only: TXD = OR(MCU TX, enable_n, switch) | Cannot disturb a bus regardless of firmware; recessive before firmware starts | Design feature |
| 16 | 11-26 | No TVS fitted on CAN (footprint only) | Needs standoff > 58.8 V and clamp < 70 V: no such part | "Clamp sets the ceiling" check |
| 17 | 11-26 | Termination: slide switch, split 60.4 + 60.4 ohm + 4.7 nF 100 V | No firmware dependency | |
| 18 | 11-26 | CAN clock 60 MHz from 8 MHz crystal | Matches candleLight FD firmware (12 tq at 5 Mbit/s) | Zephyr candlelightfd.dtsi |
| 19 | 11-26 | Schematic generated from a Python database with a global label on every pin | Fast and exactly netlist-verifiable; owner accepted lower readability | Owner 11-27 |
| 20 | 11-27 | Keep CAN hardware at 5 Mbit/s and full-speed USB | Owner's buses run 1 Mbit/s classic or <= 5 M FD; saturated-bus drop and >5 M do not apply | Owner use case; DroneCAN spec |
| 21 | 11-27 | Add SLCAN firmware requirement | DroneCAN GUI Tool: SLCAN on all OS, SocketCAN Linux only | dronecan.github.io GUI Tool guide |
| 22 | 11-27 | Will not build firmware that impersonates PEAK devices | Licence terms for vendor software | Discussed with owner |
| 23 | 11-27 | Two spare isolated outputs (AUX1/2) to flying-lead header; MCU sync line RP GP22 <-> ST PA8 | ESP32 boot automation; shared time base later | |
| 24 | 11-27 | DB9 stays on board | Owner chose it over a pigtail despite ~18 mm case height | Owner |
| 25 | 11-27 | Board 120 x 54 mm, 4 layers, single-sided, M2 holes, 3 fiducials | Owner constraints + connector set | |
| 26 | 11-27 | Isolators/transformers on shared columns x = 42, 56, 70 mm (debug transformer 84) | Owner flagged misalignment on placement v1 | Owner markup `images/owner_markup_alignment.png` |
| 27 | 11-27 | Custom lattice router instead of Freerouting for visible routing | Owner wants equal pitch and deliberate look; Freerouting cannot hold a pitch | Owner |
| 28 | 11-27 | Stackup L1 signal, L2 ground planes (one per domain), L3 power planes, L4 signal + test points | | route_all.py |
| 29 | 12-02 | Owner delegated all design decisions to Claude; owner input only for their account, files and machines | Owner instruction | Session log 27 |
| 30 | 12-02 | Architecture kept as is (two MCUs, isolated). "Optimise for EMC, cost, functionality" is applied to finishing rev A; cost cuts are rev B candidates | Decisions 2 and 9 still hold: JTAG day one, untestable merged firmware, 14S pack | Session log 27 |
| 31 | 12-02 | Vias 0.45 mm pad / 0.2 mm hole (was 0.6 / 0.3) | Smallest via with no JLCPCB surcharge; frees via sites in the dense USB block | jlcpcb.com/capabilities/pcb-capabilities (read 2026-12-02) |
| 32 | 12-02 | Routing order: pairs, crystals, power loops, IC escape, plane fan-out, remaining signals, wide-window retry | Toolkit lesson 16; measured 70 -> 54 unconnected together with 31 and the fan-out fallback | `gen/route_r3.py`, `build/route_r3.json` |
| 33 | 12-02 | Placement variant d (wider spacing, halo around dense ICs) rejected | Measured worse: 2 parts unplaced, 74 unconnected | `gen/gen_pcb.py d` |
| 34 | 12-02 | Next: re-floorplan the USB block before more router work | Two routers (Freerouting, lattice) both stall at about 20 nets in the same area: capacity, not algorithm | Status file |
| 35 | 12-03 | Placement variant e (RP2040 at the gateway, flash below, LDO moved) rejected | Measured 78 unconnected vs 54, although wire length fell 14% (HPWL 3292 -> 2846 mm) | `gen/gen_pcb.py e`, `gen/route_r3.py r3e e` |
| 36 | 12-03 | Decision 34 corrected: the limit is the router (fixed order, no rip-up), not the floorplan alone | 13 of 15 persistently failing nets route cleanly when routed first on the same placement | `gen/diag_alone.py` |
| 37 | 12-03 | Next: test an existing rip-up router (KiCadRoutingTools CLI) on this board before writing a negotiated-congestion router | Borrow before build; rip-up is the missing capability | Toolkit lesson 26, 29 |
| 38 | 12-03 | Pilot work must leave a toolkit artefact each step (tool, rule or measured lesson) | Owner: the pilot exists to test and iterate on the tooling | Session log 31 |
| 39 | 12-03 | Signals and plane vias routed by KiCadRoutingTools (MIT, rip-up A* router); own lattice router kept only as reference (r1-r3) | Measured on the same placement: 54 -> 13 unconnected, 0 clearance / isolation / keep-out violations, 2 min end to end | `gen/route_krt.sh`, `gen/drc7.py` |
| 40 | 12-03 | Routing no longer holds the owner's fixed-pitch look; 45-degree any-pitch routing accepted for rev A | Owner now only polishes; a complete, rule-clean board ranks above the look. Lattice look can return as a post-pass | Supersedes the aesthetic part of 27 |
| 41 | 12-03 | Net-class clearance 0.127 mm (was 0.15); router floors pinned by `gen/krt_fab.txt` (via 0.45/0.2, clearance and track 0.127) | JLCPCB multilayer minimum is 0.09 mm, so 0.127 is inside the no-surcharge range; pinning stops the router escalating to 0.25/0.15 vias | jlcpcb.com/capabilities/pcb-capabilities (read 2026-12-02) |
| 42 | 12-03 | Isolation keep-outs given to the router are grown by 0.4 mm per side | Router keeps track centres out of the polygon; ungrown, copper sat 3.78-3.98 mm from the far domain (rule 4 mm) | `gen/krt_prep.py`, DRC before/after |
| 43 | 12-03 | Isolation DRC rule also requires both items to have a net | KiCad 7 otherwise flags every unconnected pad against other classes (hundreds of false hits) | `gen/route_finish.py` |
| 44 | 12-03 | Board size is free (owner); next step may enlarge the USB block to finish the RP2040 escape and move edge pads in | Owner: "no constraint on board size, just around that big"; end user needs a board that works over a compact one | Session log 33 |
| 45 | 12-03 | Placement variant e re-tested with the new router and rejected again (20 vs 13) | Measured | `gen/route_krt.sh r4e` |
| 46 | 12-03 | r4 withdrawn as the reference board | It has 264 plane vias inside SMD pads (the plane tool's CLI default). Not rework friendly, risks solder wicking on 0402s, and filled vias cost extra. Missed in the r4 report because DRC does not flag it | `gen/route_krt.sh` history; via-in-pad count script in session log 35 |
| 47 | 12-03 | Plane vias forced outside pads (`--same-net-pad-clearance 0.1`) | Owner rules: JLCPCB standard process, rework friendly | KiCadRoutingTools docs/route-plane.md |
| 48 | 12-03 | Board widened by 6 mm to 126 x 54 mm; geometry now parametric (`gen/geom.py`, `MPD_DX`) | Decision 44; USB block needs via sites once via-in-pad is banned | r5 |
| 49 | 12-03 | Routing order: plane vias first, then signals, then a rip-up cleanup pass | Best of three orders measured without via-in-pad (planes-first 8-12, signals-first 17, escape-first 30 open) | `gen/route_krt.sh`, `gen/sweep.sh` |
| 50 | 12-03 | Stop tuning global knobs; next is a hand-defined RP2040 cell (MCU, crystal, flash, decoupling at fixed relative positions, escape pre-planned), placed as one block | Sweeps over width, halo and order scatter between 8 and 26 open with no trend, and the same configuration gave 8 then 12. Every remaining failure is at U2 | `build/sweep/*.score` |
| 51 | 12-03 | Placement rule "far": pull-ups, pull-downs, LED resistors and test points go to the net's other end, not to the 40+ pin ICs | They only need to be on the net; at the IC they take the escape room that decoupling, crystal and series parts need | `gen/gen_pcb.py` (`MPD_FAR=1`) |
| 52 | 12-03 | Router search limit raised to 3,000,000 iterations | Router log: 50-60 mm debug nets gave up at the 200,000 default ("No route found after 200000 iterations"), a budget limit read as a capacity limit | `/tmp/.../krt1.log`, `gen/route_krt.sh` |
| 53 | 12-03 | Decision 50 (hand-defined RP2040 cell) deferred, not dropped | The router log now names the blocker: plane-via stubs placed first box in U2's pad exits ("preexisting_blockers"), and signals-first leaves no via sites. Fix the order per IC before designing cells | Status file |
| 54 | 12-03 | Moving the LDO out of the gateway mouth rejected for now | 12 open vs 8 without it (inside run-to-run noise), and it overlapped the USB-C connector | `build/sweep/ldo6.score` |
| 55 | 12-03 | Routing order "fan-out first": escape stubs on the signal pins of U2 and U4 (router's QFN fan-out tool), then plane vias, then signals, then cleanup | Reserves pad exits before plane stubs arrive; measured 7 -> 3 open on the same placement | `gen/route_krt.sh` (default order), r7 |
| 56 | 12-03 | Rejected after measurement: under-package escape vias for U2 (11 clearance violations, 8 dangling vias); shorter stubs (4 open); narrower stubs (4); aggressive rip-up on the last three nets (7); RP2040 rotated 180 degrees (3, no gain) | Keep-if-better gate | `/tmp` run logs summarised in status file |
| 57 | 12-03 | Pilot frozen at r7; work moves to the toolkit (`hwkit/`, `docs/ROADMAP.md`) | Owner: "focus on the kicad tool... the schematic is drawn not exactly the way I did before". Measured: 96 % label-only pins, 274 rails as labels | `python3 -m hwkit check-sch` |
