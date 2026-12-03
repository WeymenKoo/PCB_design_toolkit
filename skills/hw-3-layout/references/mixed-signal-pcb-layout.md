<!-- Merged from the standalone skill "mixed-signal-pcb-layout" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Mixed-signal PCB layout

Rules come from two measured open boards (ThunderScope Rev5.3, LibreVNA; see project note `Mixed-signal PCB layout references`) and from Ott, TI SLYT512 and ADI. Use with kicad-autolayout (it calls this in its constraint and placement stages) and hv-insulation (>50 V).

## Core principle
Current returns under its trace at high frequency. Every layout decision is about giving each signal an unbroken, close return path and keeping noisy return currents away from quiet circuits. Partition by placement, never by cutting the ground plane.

## 1. Stackup
- One solid GND layer next to every signal layer. Both reference boards: L2 solid GND, plus a second solid GND deeper in.
- 4-layer default: Sig+pour / GND / PWR islands + slow signals / Sig+pour.
- 6-layer default (ThunderScope): Sig / GND / PWR islands / slow signals + analog rail islands / GND / Sig. RF-heavy variant (LibreVNA): Sig+RF / GND / GND / routing+PWR / routing+PWR / GND.
- Put impedance-controlled signals on outer layers over L2 GND; compute width from the actual stackup (e.g. LibreVNA RF 0.35 mm on 0.21 mm prepreg).

## 2. Ground
- One ground net. No AGND/DGND split, no cut planes. Both reference boards have exactly one GND net.
- A converter's AGND and DGND pins both go to the same plane, right at the pins.
- Never route a signal across a gap, slot, or plane void. If a plane must be cut (isolation barrier, HV), nothing crosses it except through the isolator.
- Stitch: GND vias around every pour edge, along RF and fast traces, at every layer change of a fast signal (a GND via within ~1 mm of the signal via), and on a grid in open areas. Target: most vias on the board are GND (both references: ~85 %).
- One via size for the whole board unless current or HDI forces otherwise.

## 3. Floorplan (do before any routing)
1. Lay the board out in the schematic's signal order: input connector -> front end -> ADC -> digital -> host interface, left to right (ThunderScope: 4 AFE channels in a left column, ADC centre, FPGA right).
2. Zones: analog, digital, power conversion, connectors/IO. Switchers and their hot loops in a corner, far from the AFE and the reference/clock.
3. Converters (ADC/DAC) sit on the analog/digital boundary: analog pins face the analog zone, digital pins face the digital zone.
4. Clock source next to the ADC, short, away from IO and switchers.
5. Repeated channels placed as identical copies on a fixed pitch.
6. Prefer single-sided placement for RF and sensitive analog (LibreVNA: 572 top, 20 bottom).

## 4. Power
- Rails as islands (pours) on an inner layer, each under the section that uses it. Analog rails under the analog zone only.
- LDO or ferrite + cap filter where a digital rail feeds analog. Ferrites only with a damping plan (simulate or add series R) since they resonate with the caps.
- Decoupling: cap on the same side as the IC, via-in-pad or vias at the pad, smallest value closest. The loop pad -> via -> plane is what matters, not the trace length on top.

## 5. Routing discipline
- Analog traces only in the analog zone, on all layers. Digital traces only in the digital zone. This is what makes the single plane work.
- Fast digital edges (clocks, LVDS, SPI at speed) never run under or next to the AFE, the reference, or high-impedance nodes.
- Plane voids (anti-pads) under wide RF pads, SMA launches and high-impedance input nodes to cut parasitic capacitance (ThunderScope: 132 keepouts on L2/L3 under the front end; LibreVNA: 92 on L2).
- Guard ring driven at the node's potential around very high-impedance inputs (pA, 1 MOhm scope inputs).
- Diff pairs: same layer, length matched, no stubs, symmetric vias with GND return vias.

## 6. Rules setup
- Net classes assigned by net-name pattern in .kicad_pro (`*/ATTEN_*` -> FE_50Z, `/ADC/D*_P` -> LVDS_ADC, `*+*V*` -> PWR). This makes the schematic's net names configure the layout, so name nets for it.
- Classes worth having: 50 ohm SE, 100 ohm diff, LVDS/high-speed, sensitive analog (wider clearance), PWR, HV.

## 7. Audit an existing board
Run the project tool `claude/tools/kicad_pcb_scan.py board.kicad_pcb board.kicad_pro out/` (parses the file, no KiCad needed). It reports stackup, ground nets, via stats by net, zone fill by layer and net, net classes, and renders `fills.png` per copper layer. Look at the image.
Flag:
- more than one ground net, or any plane with a slot that a signal crosses
- a signal layer with no adjacent solid GND layer
- GND vias under ~50 % of all vias
- analog-rail islands outside the analog zone; switch-node copper near the AFE
- fast nets routed through the analog zone (check net class vs zone polygons)
- missing net classes for impedance-controlled nets
Report against the reference table, not against taste.

## Not covered here
SI/PI simulation, thermal, EMC test. Say so in every report.
