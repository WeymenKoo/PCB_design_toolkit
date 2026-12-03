# Session log

Chronological record of the design conversation (claude.ai project "Random Project Ideas",
2026-11-26 to 2026-12-02). Owner instructions are paraphrased closely; quotes are the owner's words.

## 2026-11-26: idea and architecture

1. Owner: build a custom SWD/JTAG/CAN debug tool because commercial ones (PCAN at Tesla, IXXAT, Segger) are too expensive; "all in one com debug tool".
2. Claude pushed back: CANable + Pi Debug Probe already cost ~$42; build for integration, isolation and learning. Proposed STM32G474 single-MCU, CMSIS-DAP + gs_usb + CDC.
3. Owner asked what PCAN/IXXAT have over a CANable. Answer: isolation, no frame loss at full load, HW timestamps, error visibility, drivers, certification.
4. Owner: "architect an isolated debug tool that covers can, swd, jtag, and usbuart" useful for hobbyists and teams. Claude drew the two-isolated-domain architecture; asked barrier voltage, CAN needs, fab.
5. Owner: "60v, the best can there is for a small remote vehicle, jlcpcb assembly". Stage 1 napkin calcs: isolation via IEC 60664-1 calculator (4 mm rule), CAN FD 1M/5M with TDC, USB budget.
6. Owner approved. Stage 3 parts search: CANnectivity replaces candleLight, G473 replaces G474 (stock), ISO1042, ISO6741, B0505S module.
7. Owner approved. Stage 4: B0505S rejected (min load), VTref powering rejected (isolator current); SN6505B + transformer + LDO chosen.

## 2026-11-26: owner hands over the project

8. Owner connected the Mac folder `.../01 Hardware/Multiprotocol_Debugger`: "This is your project now... do a whole hardware planning and engineering, and then at the end, i need a kicad schematic and layout in this folder, with datasheets, calculations and design notes in xlxs. Remember this is meant to be used to avoid the need to borrow jlink, stlink, ixxat, pcan dongles."
9. Claude asked four questions. Answers: targets = STM32, ESP32, RISC-V, FPGA (all); debug plugs = Cortex-10, STDC14 (Tag-Connect via owner's STDC14 adapter); CAN plugs = JST-GH, screw terminal, DB9; pack up to 14S.
10. Because JTAG is needed day one and firmware cannot be bench-tested, Claude changed to two MCUs behind a CH334 hub (RP2040 free-dap + STM32G0B1 candleLight FD). Owner did not object.
11. Design workbook v1 written. Datasheet download blocked from both sandboxes.
12. Owner opened the Claude built-in browser: "get all the datasheets you need". 19 PDFs fetched via in-page `fetch()` + download into the project folder; owner added the ST one manually. st.com blocked.
13. Owner: "go". Pinouts cross-checked from PDFs (caught ISO1042 pin 11 = VCC2, not NC). Schematic generated: 190 parts, 111 nets, ERC 0 errors / 37 warnings in KiCad 10.0.6; KiCad netlist matched the database exactly.
14. Owner asked for a block diagram (signal and power) - drawn inline in chat.

## 2026-11-27: scope check

15. Owner: "will this really work as well as pcan and ixxat and jlink". Claude: no; listed gaps (speed, Segger software, JTAG maturity, Windows vendor tools, saturated buses, ruggedness).
16. Owner: "all that sounds like a software issue, is it something you can tackle with the hardware". Claude split gaps into software-fixable vs hardware limits; proposed AUX outputs and an MCU sync line.
17. Owner: "the goal is not to use PCAN IXXAT SEGGER software, its to do what they can"; use is DroneCAN/hobby/go-kart; "when would we need above 5Mbits". Claude: 5 Mbit/s covers it; found the real gap: DroneCAN GUI Tool on macOS needs SLCAN. SLCAN added as a firmware requirement.
18. Owner: "go ahead and take this project to the end, I want to see what you can do."

## 2026-11-27: layout

19. Owner's layout requirements (verbatim intent): bottom-layer labelled test points; compact like a MacBook dongle; debug, status and power LEDs; enclosure in mind; JLCPCB; 0402 minimum; rework friendly; single-sided if possible; "routing has to look aesthetically pleasing, things should be aligned"; schematic not human-readable is fine if functionally correct.
20. Claude asked about the DB9 (31 mm wide, forces ~18 mm case). Owner: keep DB9 on board.
21. Freerouting 2.6.0 obtained from the freerouting repo (needs Java 25, installed). Placement script written; candidate A finished, B and C were stopped.
22. Owner: "give me a layout preview before you start routing". Preview v1 delivered.
23. Owner marked up the preview (`images/owner_markup_alignment.png`): U3/SW6 collide, isolator below C42 is off the column of the one above; "make them line up". Placement v2: isolator columns at x = 42/56/70, collisions removed, alignment preference added to the auto-placer.
24. Owner: "start routing the critical nets. Make it look organized... all parallel traces same width apart except differentials, if a via has to be placed, it will be equidistant from surrounding nets". Wrote a lattice router (0.1 mm grid, 0.4 mm lattice, chamfers). r1: 32/36 critical nets, pairs not coupled, CAN pairs detoured.
25. Owner: "nah, do it right". Added pair router and plane fan-out, full run r2 + Freerouting rescue (timed out at ~20 unrouted). r2: ~85% connected, DRC 70 unconnected, 4 clearance, 14 edge. Reported honestly; stopped for direction.

## 2026-12-02

26. Owner created `WeymenKoo/PCB_design_toolkit`: "this will be used as a pilot project for an autonomous pcb development tool kit, so it needs every context for this". This folder is that context.
27. Owner (claude.ai project "EE skills"): "The repo is now yours"; wants a board that debugs ARM MCUs, reads and debugs CAN, and bridges UART to USB, optimised for EMC, cost and functionality. Then: "you make all the design decisions... I only give input for things affecting my account, my local files, my machines. I want a PCB layout preview at the end, and schematic PDF, all on the repo readme." No questions between requirements and final product.
28. Claude first wrote a from-scratch single-MCU brief, found this pilot already merged, discarded the brief unpushed (it repeated superseded decision 1).
29. Routing r3 in the cloud sandbox (KiCad 7.0.11): added `uncon.py`, `route_r3.py`; smaller vias, fan-out fallback, new order. 70 -> 54 unconnected (KiCad ratsnest). Tried and rejected: failure promotion between runs (54 -> 64) and placement variant d (74).
30. Schematic PDF regenerated for the 220-part design; netlist check still zero diffs. Layout preview and PDF linked from the repo README.

## 2026-12-03

31. Owner: "the goal of this pilot is to improve the PCB design tool... this project should be used to test and iterate on the tooling."
32. Placement variant e tried (RP2040 at the gateway): 78 unconnected, rejected. `diag_alone.py` showed most failing nets route when taken first, so the floorplan diagnosis was wrong; the router's lack of rip-up is the limit.
33. Owner: "continue, keep in mind there is no constraint on board size, just that it has to be around that big and you get full design freedom for this. Obviously consider the potential end user."
34. KiCadRoutingTools evaluated. First results looked better than they were: "2 unconnected" hid 58 shorts, because the router does not see tracks in a board re-saved by pcbnew 7. Found by adding a headless DRC (`drc7.py`). Pipeline rebuilt so router steps never read a re-saved board. Result r4: 13 unconnected, no clearance, isolation or keep-out violations (KiCad 7 DRC).
35. Owner: "continue". Halo around the RP2040 and planes-first order reached 6 open, then 3 on a 6 mm wider board. A close-up render showed why: plane vias sat inside the SMD pads (264 on r4). With that banned the honest result is r5: 12 open, 126 x 54 mm. A parallel sweep (width, halo, order) showed no trend and a run-to-run spread of about 4.
36. Owner: "continue". "Far" placement rule and a larger router search limit gave r6: 7 open. The router's own log was read for the first time and gave the two real causes (iteration limit; plane stubs blocking pad exits). A cleanup pass allowed to rip plane stubs made it worse (16) and was dropped.
37. Owner: "continue". Fan-out-first order gave r7: 3 open, rule-clean in the KiCad 7 check. Five follow-up variants did not beat it (decision 56). The fan-out tool escapes only 25 of U2's 45 requested pins in every variant, and warns about grid quantisation: U2's pad centres sit off the router's 0.1 mm grid.
38. Owner: "instead of focusing on the pilot board, focus on the kicad tool... the schematic is drawn not exactly the way I did before, meaning the tools failed and you got lost in the sauce. Revise the plan and make my tool good." Plan rewritten (`docs/ROADMAP.md`), pilot frozen, first toolkit piece built: `hwkit check-sch`.
