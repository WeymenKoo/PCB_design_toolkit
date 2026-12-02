import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); KICAD = _os.path.join(HERE, "..", "hardware", "kicad"); BUILD = _os.path.join(HERE, "..", "build"); _os.makedirs(BUILD, exist_ok=True)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
wb = Workbook()
F = Font(name="Arial", size=10); FB = Font(name="Arial", size=10, bold=True)
FH = Font(name="Arial", size=10, bold=True, color="FFFFFF"); FIN = Font(name="Arial", size=10, color="0000FF")
FT = Font(name="Arial", size=14, bold=True); HF = PatternFill("solid", fgColor="1F3864")
WR = Alignment(wrap_text=True, vertical="top")
def sheet(name, title, widths):
    ws = wb.create_sheet(name); ws["A1"] = title; ws["A1"].font = FT
    for i, w in enumerate(widths, 1): ws.column_dimensions[L(i)].width = w
    return ws
def table(ws, r, head, rows, inputs=()):
    for c, h in enumerate(head, 1):
        x = ws.cell(r, c, h); x.font = FH; x.fill = HF; x.alignment = WR
    for i, row in enumerate(rows, 1):
        for c, v in enumerate(row, 1):
            x = ws.cell(r + i, c, v); x.alignment = WR
            x.font = FIN if (c - 1) in inputs and not (isinstance(v, str) and v.startswith("=")) else F
    return r + len(rows) + 2
wb.remove(wb.active)

# ---------- Status
ws = sheet("Status", "Multiprotocol Debugger (MPD) - design workbook v1, 2026-11-26", [34, 16, 90])
r = table(ws, 3, ["Stage", "State", "Notes"], [
 ["0 Requirements", "Frozen", "See Requirements. Answers from owner on 2026-11-26."],
 ["1 Napkin calcs", "Done", "See Power, Isolation, Timing, Thermal."],
 ["2 SPICE", "Skipped", "Digital board. Only candidate is CAN termination/TVS; judged not worth a deck."],
 ["3 Component search", "Partly verified", "Active ICs checked against JLCPCB/LCSC/DigiKey on 2026-11-26. Passives, connectors, crystals, LDOs still 'to verify' in BoM."],
 ["4 Power and thermal", "Done (estimates flagged)", "Worst-case simultaneous load exceeds margin unless target feed is limited to 50 mA. See Power."],
 ["5 BoM consolidation", "Draft", "See BoM. One isolator part, one LDO family, one transformer, one ESD array."],
 ["6 Schematic", "Drawn, ERC 0 errors", "220 parts, 123 nets, 6 sheets after adding AUX lines, MCU sync, debug LEDs and bottom test points. Generated from gen/design.py; KiCad netlist export matches the database exactly. ERC last run on the 190-part version (0 errors, 37 warnings); rerun pending."],
 ["7 Layout", "In progress (r2)", "120 x 54 mm, 4 layers, single-sided assembly. Placement approved by owner (v2). Routing r2: ~85% connected; DRC: 70 unconnected, 14 edge, 4 clearance. See docs/04_status_and_open_items.md."],
 ["8 Independent review", "Not started", "Datasheet pin cross-check, failure-mode list, isolation hand checks."]])
ws.cell(r, 1, "Legend").font = FB
ws.cell(r + 1, 1, "Blue text = input you may change. Black = formula or fixed text. 'Estimate' in a source column means not from a datasheet.").font = F

# ---------- Requirements
ws = sheet("Requirements", "Requirements", [30, 44, 60])
table(ws, 3, ["Item", "Requirement", "Source / note"], [
 ["Purpose", "One USB tool replacing borrowed J-Link, ST-Link, IXXAT and PCAN dongles, with the common plugs on board", "Owner, 2026-11-26"],
 ["Debug targets", "STM32/Cortex-M (SWD), ESP32, RISC-V MCUs, FPGAs/CPLDs (JTAG)", "Owner. JTAG must work on day one."],
 ["Debug protocols", "CMSIS-DAP v2: SWD + JTAG, plus USB-UART", "Open protocol; works with OpenOCD, pyOCD, probe-rs, openFPGALoader"],
 ["Target logic voltage", "1.8 V to 5 V", "ISO6741 supply range 1.71-5.5 V. 1.2 V targets not supported."],
 ["CAN", "2 channels, CAN FD, 1 Mbit/s nominal, 5 Mbit/s data guaranteed", "ISO1042 limit is 5 Mbit/s. 8 Mbit/s dropped."],
 ["CAN host protocol", "gs_usb (SocketCAN on Linux, python-can, Cangaroo on Windows)", "Open protocol, no vendor driver"],
 ["Isolation", "USB, debug domain and CAN domain mutually isolated; functional isolation", "60 V DC class system; not a safety barrier until hipot tested"],
 ["Max voltage across barrier", "58.8 V (14S pack) nominal; designed at 72 V (+20%)", "Owner: up to 14S"],
 ["CAN bus fault", "Survive CANH/CANL short to pack: 58.8 V", "ISO1042 +/-70 V, margin 19% (below the 20% house rule; accepted, no TVS window exists)"],
 ["Debug connectors", "10-pin 1.27 mm Cortex, 14-pin STDC14, 2.54 mm flying-lead header", "Owner. Tag-Connect via owner's STDC14 cable."],
 ["CAN connectors", "CAN1: DB9 (CiA pinout) + 3-way terminal. CAN2: 2x JST-GH 4-pin + 3-way terminal", "Owner"],
 ["Power", "USB bus powered, <= 500 mA", "USB 2.0 default current"],
 ["Environment", "Bench and field, PD2 assumed; 4 mm rule also covers PD3", "Assumption"],
 ["Fab", "JLCPCB PCBA, 4-layer; specialty parts consigned from DigiKey", "Owner / house default"],
 ["Firmware", "No custom firmware project: each MCU runs existing open firmware", "Owner needs a working tool; firmware cannot be bench-tested by the designer"]])

# ---------- Decisions
ws = sheet("Decisions", "Decision log", [6, 34, 70, 50])
table(ws, 3, ["#", "Decision", "Why", "Source"], [
 [1, "Two MCUs behind a USB hub instead of one MCU", "JTAG is required on day one and the single-MCU plan needed a merged firmware nobody has written. Two proven firmwares remove that risk; each half also gets its own 12 Mbit/s link.", "Design review 2026-11-26"],
 [2, "Debug MCU: RP2040 running free-dap", "CMSIS-DAP with SWD and JTAG plus VCP; UF2 drag-and-drop updates. Author states JTAG is less tested than SWD.", "github.com/ataradov/free-dap (platform/rp2040)"],
 [3, "CAN MCU: STM32G0B1CBT6, pin-compatible with candleLight FD", "Dual CAN FD. Runs candleLight FD firmware or CANnectivity (Zephyr board candlelightfd, dual variant).", "github.com/linux-automation/candleLightFD; Zephyr boards/others/candlelightfd"],
 [4, "Hub: CH334R (QSOP-16)", "USB 2.0 HS 4-port hub. Changed from CH334F because the R variant has a reviewed KiCad library symbol and needs no configuration pins. Stock still to check.", "WCH CH334DS1; LCSC C4154405"],
 [5, "Isolators after the MCUs, two separate isolated domains", "A single USB isolator ties CAN ground to debug ground; fails when the debugged MCU sits on pack potential and CAN on chassis.", "Architecture review"],
 [6, "Debug isolation: 3x ISO6741 (DW-16)", "1.71-5.5 V both sides so it doubles as level shifter; 50 Mbit/s; >8 mm creepage.", "TI SLLSFJ6"],
 [7, "CAN: 2x ISO1042 (isolated transceiver)", "+/-70 V bus fault, 5 Mbit/s CAN FD, 152 ns typ loop delay.", "TI SLLSF09"],
 [8, "Isolated supplies: SN6505B + 1:1.3 transformer + LDO, one per domain", "B0505S-class module rises above 5.5 V at light load (min load 20 mA; idle load 5.6 mA) and is through-hole.", "Mornsun B0505S-1WR3L; TI SLLSEP9 Table 9-3"],
 [9, "SWDIO split into OUT, IN and DIR across the barrier", "Tri-state information must cross the barrier; a resistor/keeper trick is marginal at 1.8 V. Needs a small board-config patch to free-dap (DIR on GP10).", "Analysis; open item O-3"],
 [10, "Target-side supply: slide switch TARGET (from VTref) / PROBE (isolated, about 3.0 V after a series Schottky)", "Isolators draw up to 17 mA from VTref, which fails on boards with a series resistor in VTref. The whole debug domain is limited to about 65 mA by a two-transistor limiter ahead of the LDO (10 ohm, 0.65 V). Tracking regulator rejected as untestable complexity.", "TI SLLSFJ6 supply tables; limiter = 0.65 V / 10 ohm"],
 [11, "Hardware listen-only: TXD gated by OR of MCU enable and a slide switch", "Guarantees the tool cannot disturb a vehicle bus, and holds TXD recessive before firmware starts.", "Design feature"],
 [12, "No TVS fitted on CAN lines (footprint only)", "A TVS needs standoff > 58.8 V and clamp < 70 V; no such part exists. ISO1042 has its own bus ESD rating.", "Failure-mode check 'clamp sets the ceiling'"],
 [13, "Termination by slide switch, split 60.4 + 60.4 ohm with 4.7 nF 100 V", "No firmware dependency.", "Design choice"],
 [14, "One 4 mm isolation rule on all barriers", "IEC 60664-1 worst case 2.5 mm, x1.2 fab tolerance = 3.0 mm.", "Isolation sheet"],
 [15, "CAN FD clock 60 MHz from 8 MHz crystal", "Matches candleLight FD firmware configuration: 12 tq at 5 Mbit/s.", "Zephyr candlelightfd.dtsi"],
 [16, "SWDIO drive enable is active low (GP10 low = probe drives), pulled high", "Isolator outputs default high when the USB side is unpowered, so active-low keeps the target-side buffer off by default and during RP2040 boot.", "ISO6741 default-high outputs"],
 [17, "Target-side outputs go high-impedance when the USB side is unpowered", "Third isolator carries a USB-off signal that pulls EN2 of the other two low through a 2N7002. A probe left plugged into a live target does not drive it.", "ISO6741 EN2 pin"],
 [18, "Pull-ups on nRESET, UART TX and SWDIO enable at the RP2040", "RP2040 pins reset to input with pull-down; without pull-ups the target would be held in reset while the probe boots or is unflashed.", "RP2040 datasheet GPIO reset state"],
 [19, "SWDIO return goes to GP12 through 470 ohm and also directly to GP9", "GP12 path keeps stock free-dap reads working; GP9 allows a cleaner firmware variant.", "Design choice"]])

# ---------- Power
ws = sheet("Power", "Power budget (USB 5 V)", [44, 12, 8, 60])
r = table(ws, 3, ["Input", "Value", "Unit", "Source"], [
 ["VBUS nominal", 5.0, "V", "USB 2.0"], ["VBUS minimum at device", 4.4, "V", "USB 2.0 worst case behind a bus-powered hub"],
 ["VBUS maximum", 5.25, "V", "USB 2.0"], ["Transformer ratio (sec/pri)", 1.3, "", "WE 760390014"],
 ["Rectifier forward drop", 0.4, "V", "Schottky, estimate"], ["Push-pull stage efficiency", 0.85, "", "Estimate"],
 ["LDO dropout at load", 0.3, "V", "Estimate, to verify against chosen LDO"], ["USB current limit", 500, "mA", "USB 2.0"],
 ["Hub CH334F supply current", 85, "mA", "LCSC attribute table, max"],
 ["RP2040 + flash", 55, "mA", "Estimate"], ["STM32G0B1", 15, "mA", "Estimate"],
 ["ISO6741 x3, USB side, 10 Mbit/s max", 17.4, "mA", "TI SLLSFJ6: 5.8 mA max each"],
 ["ISO1042 x2 logic side, dominant max", 7.0, "mA", "TI SLLSF09: 3.5 mA max each"], ["LEDs and gates", 10, "mA", "Estimate"],
 ["ISO1042 ICC2 dominant, max", 73.4, "mA", "TI SLLSF09"], ["ISO1042 ICC2 recessive, max", 4.1, "mA", "TI SLLSF09"],
 ["CAN channels", 2, "", ""], ["Realistic dominant duty while transmitting", 0.5, "", "Estimate"],
 ["Bus short-circuit current per channel", 100, "mA", "TI SLLSF09 IOS"],
 ["ISO6741 x3, target side, 10 Mbit/s max", 17.4, "mA", "TI SLLSFJ6"], ["Target feed available (65 mA limiter minus isolators)", 47.6, "mA", "0.65 V / 10 ohm limiter, minus 17.4 mA"],
 ["CAN domain rail", 5.0, "V", ""], ["Debug domain rail", 3.3, "V", ""], ["ISO1042 VCC2 rising UVLO, max", 4.45, "V", "TI SLLSF09"]], inputs=(1,))
# input rows 4..27 ; names
n = {k: f"$B${4+i}" for i, k in enumerate(["vn","vmin","vmax","ratio","vf","eta","drop","ilim","hub","rp","g0","iso1","can1","led","dom","rec","ch","duty","flt","iso2","tfeed","vcan","vdbg","uvlo"])}
r = table(ws, r, ["Result", "Value", "Unit", "How"], [
 ["Secondary voltage, VBUS min", f"={n['ratio']}*{n['vmin']}-{n['vf']}", "V", "ratio x VBUS - Vf"],
 ["Secondary voltage, VBUS nominal", f"={n['ratio']}*{n['vn']}-{n['vf']}", "V", ""],
 ["Secondary voltage, VBUS max", f"={n['ratio']}*{n['vmax']}-{n['vf']}", "V", ""],
 ["CAN LDO headroom at VBUS min", f"=B{r+1}-{n['vcan']}", "V", "must be >= dropout"],
 ["CAN LDO headroom check", f'=IF(B{r+4}>={n["drop"]},"OK","FAIL")', "", ""],
 ["3.3 V USB-side rail load", f"={n['rp']}+{n['g0']}+{n['iso1']}+{n['can1']}+{n['led']}", "mA", "sum of loads above"],
 ["CAN domain load, worst (all dominant)", f"={n['ch']}*{n['dom']}", "mA", ""],
 ["CAN domain load, realistic", f"={n['ch']}*({n['duty']}*{n['dom']}+(1-{n['duty']})*{n['rec']})", "mA", ""],
 ["CAN domain load, both buses shorted", f"={n['ch']}*{n['flt']}", "mA", ""],
 ["Debug domain load, PROBE position", f"={n['iso2']}+{n['tfeed']}", "mA", ""],
 ["VBUS current for CAN domain, worst", f"=B{r+2}*B{r+7}/{n['eta']}/{n['vn']}", "mA", "Vsec x I / eta / VBUS"],
 ["VBUS current for CAN domain, realistic", f"=B{r+2}*B{r+8}/{n['eta']}/{n['vn']}", "mA", ""],
 ["VBUS current for CAN domain, fault", f"=B{r+2}*B{r+9}/{n['eta']}/{n['vn']}", "mA", ""],
 ["VBUS current for debug domain", f"=B{r+2}*B{r+10}/{n['eta']}/{n['vn']}", "mA", ""],
 ["TOTAL worst case", f"={n['hub']}+B{r+6}+B{r+11}+B{r+14}", "mA", "hub + 3V3 rail + CAN worst + debug"],
 ["TOTAL realistic", f"={n['hub']}+B{r+6}+B{r+12}+B{r+14}", "mA", ""],
 ["TOTAL with both buses shorted", f"={n['hub']}+B{r+6}+B{r+13}+B{r+14}", "mA", "transient: TXD dominant timeout ends it"],
 ["Margin to USB limit, worst case", f"={n['ilim']}-B{r+15}", "mA", "negative = over budget"],
 ["Margin to USB limit, realistic", f"={n['ilim']}-B{r+16}", "mA", ""]])
for row in ws.iter_rows(min_row=r-21, max_row=r, min_col=2, max_col=2):
    for c in row: c.number_format = "0.00" if c.row < r-15 else "0"

# ---------- Isolation
ws = sheet("Isolation", "Isolation coordination (IEC 60664-1 method, TI SLUAAR5)", [30, 12, 12, 10, 10, 10, 12, 44])
r = table(ws, 3, ["Barrier", "Grade", "Working V", "PD", "CL mm", "CR mm", "Rule mm", "Note"], [
 ["USB <-> debug", "functional", 72, 2, 0.5, 1.28, 1.3, "FR-4 assumed group IIIb (CTI unconfirmed)"],
 ["USB <-> CAN", "functional", 72, 2, 0.5, 1.28, 1.3, ""],
 ["Debug <-> CAN", "functional", 144, 2, 0.5, 1.55, 1.6, "worst case: domains at opposite potentials"],
 ["USB <-> either, reinforced", "reinforced", 72, 2, 0.5, 2.55, 2.6, "only if pack exceeds 60 V DC"],
 ["Debug <-> CAN, outdoor", "functional", 144, 3, 0.8, 2.45, 2.5, "PD3, group IIIa"]], inputs=(2, 3))
r = table(ws, r, ["Item", "Value", "Unit", "", "", "", "", "Source"], [
 ["Largest calculated rule", f"=MAX(G4:G8)", "mm", "", "", "", "", "calculator output above; impulse = peak + 1200 V (estimate)"],
 ["Fab etch tolerance factor", 1.2, "", "", "", "", "", "JLCPCB +/-20%"],
 ["Rule with tolerance", f"=B{r+1}*B{r+2}", "mm", "", "", "", "", ""],
 ["Board rule chosen", 4.0, "mm", "", "", "", "", "all three barriers, all layers"],
 ["Check", f'=IF(B{r+4}>=B{r+3},"OK","FAIL")', "", "", "", "", "", ""],
 ["ISO6741 / ISO1042 DW-16 package creepage", 8.0, "mm", "", "", "", "", "TI datasheets (>8 mm)"],
 ["Transformer isolation", 2500, "V", "", "", "", "", "WE 760390014 test voltage; winding creepage to verify (open item O-5)"],
 ["Routine hipot for functional isolation", f"=2*72+1000", "V", "", "", "", "", "TI SLUP419: 2 x Vworking + 1000 V"]], inputs=(1,))
ws.cell(r, 1, "Hand checks DRC cannot see: DB9 shell and screws, standoffs, transformer bodies, switch bodies straddling a gap, antipads on inner layers.").font = F

# ---------- Timing
ws = sheet("Timing", "CAN FD and SWD timing", [44, 12, 8, 60])
r = table(ws, 3, ["Input", "Value", "Unit", "Source"], [
 ["FDCAN kernel clock", 60, "MHz", "candleLight FD firmware config (8 MHz HSE, PLL)"],
 ["Nominal bitrate", 1, "Mbit/s", ""], ["Data bitrate", 5, "Mbit/s", "ISO1042 limit"],
 ["ISO1042 loop delay, max", 215, "ns", "TI SLLSF09"],
 ["Isolator delay at 3.3 V, max", 18, "ns", "TI SLLSFJ6"], ["Isolator delay at 1.8 V, max", 24, "ns", "TI SLLSFJ6"],
 ["Target clock-to-out", 30, "ns", "Estimate; target and cable dependent"], ["Probe setup", 5, "ns", "Estimate"]], inputs=(1,))
table(ws, r, ["Result", "Value", "Unit", "How"], [
 ["Time quanta per nominal bit", "=B4/B5", "tq", "integer required"],
 ["Time quanta per data bit", "=B4/B6", "tq", "integer required; 12 tq allows 75% sample point (8+1 / 3)"],
 ["Data bit time", "=1000/B6", "ns", ""],
 ["Transmitter delay compensation", '=IF(B7>B' + str(r+3) + '*0.5,"REQUIRED","optional")', "", "loop delay vs half a data bit"],
 ["SWD max clock at 3.3 V", "=1000/(2*(2*B8+B10+B11))", "MHz", "half period >= iso + target + iso + setup"],
 ["SWD max clock at 1.8 V", "=1000/(2*(2*B9+B10+B11))", "MHz", ""],
 ["Default SWD/JTAG clock to use", 4, "MHz", "free-dap default is 1 MHz; raise per target"]])
for c in ("B"+str(r+5), "B"+str(r+6)): ws[c].number_format = "0.0"

# ---------- Thermal
ws = sheet("Thermal", "Thermal checks", [44, 12, 8, 60])
r = table(ws, 3, ["Input", "Value", "Unit", "Source"], [
 ["Ambient", 50, "C", "Assumption (closed case in the sun)"], ["Copper penalty vs datasheet board", 1.5, "", "Estimate until layout exists"],
 ["ISO1042 DW RthJA", 69.9, "C/W", "TI SLLSF09"], ["SOT-223 LDO RthJA", 60, "C/W", "Estimate; verify against chosen LDO"],
 ["Bus load power (2 V into 60 ohm)", "=2*2/60", "W", "delivered to the bus, not dissipated"]], inputs=(1,))
table(ws, r, ["Result", "Value", "Unit", "How"], [
 ["ISO1042 dissipation, continuous dominant", "=Power!B18/1000*Power!B25-B8", "W", "ICC2 x VCC2 - bus power"],
 ["ISO1042 junction temperature", f"=B4+B{r+1}*B6*B5", "C", "limit 150 C"],
 ["CAN 5 V LDO dissipation, worst", f"=(Power!B32-Power!B25)*Power!B36/1000", "W", "(Vsec max - 5 V) x I"],
 ["CAN 5 V LDO junction temperature", f"=B4+B{r+3}*B7*B5", "C", "limit 125 C"],
 ["Debug 3.3 V LDO dissipation", f"=(Power!B32-Power!B26)*Power!B39/1000", "W", ""],
 ["Debug 3.3 V LDO junction temperature", f"=B4+B{r+5}*B7*B5", "C", "limit 125 C"],
 ["USB-side 3.3 V LDO dissipation", f"=(Power!B6-3.3)*Power!B35/1000", "W", "(VBUS max - 3.3 V) x I"],
 ["USB-side 3.3 V LDO junction temperature", f"=B4+B{r+7}*B7*B5", "C", "limit 125 C"]])
for row in ws.iter_rows(min_row=r+1, max_row=r+8, min_col=2, max_col=2):
    for c in row: c.number_format = "0.00" if c.row % 2 == (r+1) % 2 else "0"

# ---------- PinMap
ws = sheet("PinMap", "Pin maps and connector pinouts", [22, 22, 30, 60])
r = table(ws, 3, ["Device", "Pin", "Signal", "Source / note"], [
 ["RP2040 (debug)", "GP0", "UART TX -> target RX", "free-dap platform/rp2040/hal_config.h"],
 ["RP2040", "GP1", "UART RX <- target TX", "free-dap"], ["RP2040", "GP2", "VCP status LED", "free-dap"],
 ["RP2040", "GP9", "SWDIO return (optional input)", "Not used by stock free-dap"], ["RP2040", "GP10", "SWDIO_OE_N (low = probe drives)", "NOT in stock free-dap: board-config patch, open item O-3"],
 ["RP2040", "GP11", "SWCLK / TCK", "free-dap"], ["RP2040", "GP12", "SWDIO / TMS", "free-dap"],
 ["RP2040", "GP13", "TDI", "free-dap"], ["RP2040", "GP14", "TDO / SWO", "free-dap"],
 ["RP2040", "GP15", "nRESET", "free-dap"], ["RP2040", "GP25", "DAP status LED", "free-dap"],
 ["STM32G0B1 (CAN)", "PA11 / PA12", "USB DM / DP", "Zephyr candlelightfd.dtsi"],
 ["STM32G0B1", "PD0 / PD1", "FDCAN1 RX / TX", "Zephyr candlelightfd.dtsi"],
 ["STM32G0B1", "PB0 / PB1", "FDCAN2 RX / TX", "Zephyr candlelightfd_stm32g0b1xx_dual.dts"],
 ["STM32G0B1", "PA15", "CAN1 enable, active low", "Zephyr candlelightfd.dtsi (TJA1051 S pin there; here OR-gate input)"],
 ["STM32G0B1", "PB2", "CAN2 enable, active low", "Zephyr dual dts"],
 ["STM32G0B1", "PA3 / PA4", "LED RX / LED TX, active low", "Zephyr candlelightfd.dtsi"],
 ["STM32G0B1", "PF0 / PF1", "8 MHz crystal", "Zephyr: HSE 8 MHz"],
 ["STM32G0B1", "PA14-BOOT0", "BOOT button", "Empty chip boots to USB DFU without it"]])
r = table(ws, r, ["Connector", "Pin", "Signal", "Source / note"], [
 ["Cortex 10-pin 1.27", "1", "VTref", "Arm Cortex debug connector"], ["Cortex 10-pin", "2", "SWDIO / TMS", ""],
 ["Cortex 10-pin", "3, 5, 9", "GND (9 = GNDDetect)", ""], ["Cortex 10-pin", "4", "SWCLK / TCK", ""],
 ["Cortex 10-pin", "6", "SWO / TDO", ""], ["Cortex 10-pin", "7", "KEY (no pin)", ""],
 ["Cortex 10-pin", "8", "TDI", ""], ["Cortex 10-pin", "10", "nRESET", ""],
 ["STDC14", "1, 2", "NC", "ST UM2448 / UM2861"], ["STDC14", "3..12", "same as Cortex pins 1..10", "pin 9 is JRCLK/NC, not a key"],
 ["STDC14", "13", "T_VCP_RX = target RX (probe drives)", "ST UM2861 Table 7: 'Target RX used for VCP'"],
 ["STDC14", "14", "T_VCP_TX = target TX (probe reads)", "ST UM2861 Table 7"],
 ["DB9 male (CAN1)", "2 / 7", "CAN_L / CAN_H", "CiA 303-1"], ["DB9", "3, 6", "CAN GND", "CiA 303-1"],
 ["JST-GH 4-pin (CAN2)", "1", "VCC - not connected", "DroneCAN/Pixhawk connector standard"],
 ["JST-GH", "2 / 3 / 4", "CAN_H / CAN_L / GND", "DroneCAN/Pixhawk connector standard"],
 ["Terminal 3-way", "1 / 2 / 3", "CAN_H / CAN_L / GND", "Design choice"]])

# ---------- BoM
import sys; sys.path.insert(0, HERE)
import design as DD
from collections import OrderedDict
grp = OrderedDict()
for p in DD.PARTS.values():
    if p["ref"].startswith(("TP", "H")) or p["lib"].startswith("Jumper"): continue
    grp.setdefault((p["mpn"], p["value"], p["fp"].split(":")[-1], p["lcsc"], p["dnp"]), []).append(p["ref"])
NOTE = {"C2671499": "LCSC 40, DigiKey ~4000 on 2026-11-26: consign", "C9002": "JLCPCB Basic, ~505k on 2026-11-26", "C435835": "JLCPCB ~43k on 2026-11-26", "C22624": "JLCPCB ~586k on 2026-11-26",
        "C2847904": "LCSC 1.4k-3.1k on 2026-11-26", "C74518": "LCSC ~11k on 2026-11-26", "C4154405": "stock not checked", "C8545": "number from memory: verify"}
rows = []
for (mpn, val, fp, lcsc, dnp), refs in grp.items():
    st = "Not fitted" if dnp else ("Listed" if lcsc else "To source")
    note = NOTE.get(lcsc, "")
    if mpn.startswith("Wurth"): st, note = "Consign", "Farnell/RS stock on 2026-11-26; custom footprint from WE land pattern"
    rows.append([", ".join(refs), len(refs), mpn, val, fp, lcsc, st, note])
ws = sheet("BoM", "Bill of materials - generated from the schematic database (gen/design.py)", [36, 5, 22, 20, 34, 12, 11, 44])
table(ws, 3, ["Refs", "Qty", "MPN", "Value", "Footprint", "LCSC / JLC #", "Status", "Note"], rows)
ws.cell(len(rows) + 6, 1, "Listed = part number seen on JLCPCB or LCSC; stock checked only where the note says so. To source = no JLCPCB number chosen yet. Test points, mounting holes and solder jumpers are omitted.").font = F

# ---------- Datasheets
ws = sheet("Datasheets", "Datasheets in ../datasheets (saved 2026-11-26)", [34, 44, 60])
table(ws, 3, ["Part / document", "File", "Source"], [
 ["ISO1042", "ISO1042_TI_SLLSF09.pdf", "ti.com"], ["ISO6741", "ISO6741_TI_SLLSFJ6.pdf", "ti.com"],
 ["SN6505B", "SN6505B_TI_SLLSEP9.pdf", "ti.com"], ["SN74LVC1G125", "SN74LVC1G125_TI.pdf", "ti.com"],
 ["SN74LVC1G07", "SN74LVC1G07_TI.pdf", "ti.com"], ["SN74LVC1G332", "SN74LVC1G332_TI.pdf", "ti.com"],
 ["Insulation method (IEC 60664-1)", "TI_SLUAAR5_insulation_IEC60664.pdf", "ti.com"],
 ["Clearance and creepage", "TI_SLUP419_clearance_creepage.pdf", "ti.com"],
 ["RP2040", "RP2040_datasheet.pdf", "raspberrypi.com"], ["RP2040 hardware design guide", "RP2040_hardware_design_guide.pdf", "raspberrypi.com"],
 ["STM32G0B1", "DS_stm32g0b1cb.pdf", "st.com, added by owner"], ["STM32G0B1 (LCSC copy)", "STM32G0B1CBT6_datasheet.pdf", "lcsc.com C2847904"],
 ["USBLC6-2SC6", "USBLC6-2SC6_ST.pdf", "lcsc.com C7519"], ["W25Q64JVSSIQ", "W25Q64JVSSIQ_Winbond.pdf", "lcsc.com C179171"],
 ["USB-C receptacle TYPE-C-31-M-12", "USB-C_TYPE-C-31-M-12_HRO.pdf", "lcsc.com C165948"],
 ["CH334 / CH335 hub", "CH334_CH335_WCH_DS1.pdf", "wch-ic.com"], ["Transformer 760390014", "WE_760390014_transformer.pdf", "we-online.com"],
 ["LDL1117", "LDL1117_ST.pdf", "lcsc.com C435835"], ["B5819WS", "B5819WS_CJ.pdf", "lcsc.com C22624"],
 ["12 MHz crystal X322512MSB4SI", "X322512MSB4SI_12MHz_YXC.pdf", "lcsc.com C9002"],
 ["MISSING: ST UM2448 (STDC14)", "", "st.com blocked; pinout taken from UM2861 text"],
 ["MISSING: connectors, switches, crystals", "", "after those parts are fixed in the BoM"]])

# ---------- Open items
ws = sheet("OpenItems", "Open items and risks", [7, 60, 14, 60])
table(ws, 3, ["ID", "Item", "Severity", "Plan"], [
 ["O-1", "free-dap JTAG is described by its author as less tested than SWD", "High", "First bring-up test: JTAG scan chain on an ESP32 and an FPGA. Fallback firmware: any RP2040 probe firmware, UF2 swap."],
 ["O-2", "candleLight FD dual-channel firmware upstream status unclear", "Medium", "Second option is CANnectivity (Zephyr board candlelightfd dual). Confirm one builds before ordering boards."],
 ["O-3", "SWDIO_DIR needs a free-dap board-config patch (GP10)", "High", "Write patch and build UF2 before ordering; without it SWD does not work through the isolators."],
 ["O-4", "Worst-case USB current margin is thin", "Medium", "See Power sheet. Target feed limited to 50 mA."],
 ["O-5", "Transformer current rating and winding creepage not read from the WE datasheet", "Medium", "Read datasheet; confirm >= 150 mA secondary and creepage >= 4 mm or accept functional."],
 ["O-6", "Pin cross-check status", "Medium", "Read from PDF: ISO1042 DW-16 (all 16), SN6505B, 74LVC1G332, LDL1117 SOT-223, WE 760390014. CH334R: pins 1 and 16 read, rest per KiCad library. Still to read: BCX53 SOT-89, USBLC6, 74LVC1G125/07, STM32 and RP2040 against library symbols."],
 ["O-11", "ERC warnings to clear", "Low", "Custom transformer footprint not created yet; two other footprint links unresolved in KiCad 10; symbols embedded from KiCad 7 libraries."],
 ["O-12", "Parts without a JLCPCB number", "Medium", "See BoM status To source: 8 MHz crystal, BCX53, MMBT3906, connectors, switches, passives."],
 ["O-13", "Limiter and Schottky put VTGT at about 3.0 V in PROBE position", "Low", "Fine for most 3.3 V targets; document on the silkscreen."],
 ["O-7", "LDO part not verified (dropout, stock)", "Medium", "Stage 3 pass on remaining parts."],
 ["O-8", "Bus-fault margin 19% at 58.8 V", "Low", "Accepted for 14S. Do not use on 16S packs."],
 ["O-9", "KiCad files are generated in v7 format and upgraded by KiCad 10 on first save", "Low", "ERC and DRC run in KiCad 10 on the owner's Mac."],
 ["O-10", "Designer cannot bench-test; first article is the test", "High", "Bring-up plan before first power-on; order 5 boards, populate consigned parts on 2 first."]])

for s in wb.worksheets:
    s.freeze_panes = "A4"
    for row in s.iter_rows():
        for c in row:
            if c.font is None or c.font.name != "Arial": c.font = F
wb.save(_os.path.join(HERE, "..", "docs", "MPD_design_workbook.xlsx"))
