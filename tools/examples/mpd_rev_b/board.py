"""Multiprotocol debugger rev B: isolated JTAG/SWD/UART + 2 x CAN FD on one USB-C port.

Composed from two open, built designs (decision 2026-12-03, Weymen: "Compose from open designs"):
  - debug half: steppenprobe (Diego Herranz, CERN-OHL-1.2): FT2232HL, channel A MPSSE for JTAG/SWD, channel B UART,
    pin map identical to OpenOCD's tcl/interface/ftdi/steppenprobe.cfg, so stock OpenOCD drives it with no firmware.
  - CAN half: candleLight FD (Linux Automation, CERN-OHL-1.2): STM32G0B1, FDCAN1 PD0/PD1, FDCAN2 PB0/PB1,
    silent/enable PA15 and PB2, so candleLight_fw (gs_usb) and CANnectivity run unchanged.
  - kept from pilot 1 (multiprotocol_debugger, archive/toolkit-v0.1): CH334R hub, ISO6741 debug isolation,
    ISO1042 isolated CAN, hardware listen-only OR gate, SN6505B isolated supplies, connectors, switches.
Run from tools/:  python3 -m hwkit build examples/mpd_rev_b/board.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from hwkit.draft import Design, NC
from hwkit import blocks as B
from hwkit import kisym as K

HERE = os.path.dirname(os.path.abspath(__file__))
FP = dict(B.FP, sot235="Package_TO_SOT_SMD:SOT-23-5", soic16w="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", sot89="Package_TO_SOT_SMD:SOT-89-3",
          sod323="Diode_SMD:D_SOD-323", lqfp64="Package_QFP:LQFP-64_10x10mm_P0.5mm", fb="Inductor_SMD:L_0603_1608Metric",
          qsop16="Package_SO:QSOP-16_3.9x4.9mm_P0.635mm", jp="Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
          cortex10="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD", stdc14="Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Vertical_SMD",
          fly12="Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical", screw3="Connector_Phoenix_MC:PhoenixContact_MC_1,5_3-G-3.5_1x03_P3.50mm_Horizontal",
          xfmr="hwkit:Transformer_Wuerth_760390014", soic8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
RAILS = ("GND", "+3V3", "VBUS", "+1V8", "VTGT", "GND_TGT", "+3V3_TGT", "+5V_CAN", "GND_CAN")

# ---------------------------------------------------------------- project symbols (pin numbers from the named source)
# CH334R QSOP-16: KiCad library symbol Interface_USB:CH334R (KiCad 9 library, gitlab kicad-symbols), WCH datasheet not re-read.
K.box_symbol("hwkit:CH334R", "U", left=[(11, "DPU+", "bidirectional"), (10, "DMU-", "bidirectional"), None, (16, "XI", "passive"), (15, "XO", "passive"), None, (9, "~{RESET}/CDP", "input")],
             right=[(8, "DP1+", "bidirectional"), (7, "DM1-", "bidirectional"), (6, "DP2+", "bidirectional"), (5, "DM2-", "bidirectional"),
                    (4, "DP3+", "bidirectional"), (3, "DM3-", "bidirectional"), (2, "DP4+", "bidirectional"), (1, "DM4-", "bidirectional")],
             top=[(12, "V5", "power_in"), (13, "VDD33", "power_out")], bottom=[(14, "GND", "power_in")], width=25.4, footprint=FP["qsop16"],
             datasheet="https://www.wch-ic.com/download/file?id=327")
# SN6505B SOT-23-6: KiCad library symbol Power_Management:SN6505ADBV (1 D1, 2 VCC, 3 D2, 4 GND, 5 EN, 6 CLK); TI SLLSEP9 table 6-1.
K.box_symbol("hwkit:SN6505B", "U", left=[(5, "EN", "input"), (6, "CLK", "input")], right=[(1, "D1", "open_collector"), (3, "D2", "open_collector")],
             top=[(2, "VCC", "power_in")], bottom=[(4, "GND", "power_in")], footprint=FP["sot236"], datasheet="https://www.ti.com/lit/ds/symlink/sn6505b.pdf")
# Wurth 760390014 push-pull transformer, 1:1.3 centre-tapped both sides: pin map as pilot 1 (1-2-3 primary, 4-5-6 secondary).
K.box_symbol("hwkit:XFMR_760390014", "T", left=[(1, "P1", "passive"), (3, "P3", "passive")], right=[(6, "S6", "passive"), (4, "S4", "passive")],
             top=[(2, "PCT", "passive")], bottom=[(5, "SCT", "passive")], footprint=FP["xfmr"])
# ISO1042BDWR SOIC-16W: TI SLLSF09 pin table, read in pilot 1 (pin 11 is VCC2, corrected there).
K.box_symbol("hwkit:ISO1042", "U", left=[(3, "TXD", "input"), (5, "RXD", "output"), None, (4, "NC", "no_connect"), (6, "NC", "no_connect"), (7, "NC", "no_connect")],
             right=[(13, "CANH", "bidirectional"), (12, "CANL", "bidirectional"), None, (14, "NC", "no_connect")],
             top=[(1, "VCC1", "power_in"), ((11, 16), "VCC2", "power_in")], bottom=[((2, 8), "GND1", "power_in"), ((9, 10, 15), "GND2", "power_in")],
             width=30.48, footprint=FP["soic16w"], datasheet="https://www.ti.com/lit/ds/symlink/iso1042.pdf")
import hwkit.blocks.can_fd_port      # registers hwkit:DE9_CAN
# SN74LVC1G332 (3-input OR) SOT-23-6: 1 A, 2 GND, 3 B, 4 Y, 5 VCC, 6 C (TI SCES488 pin table; same as KiCad's symbol, whose
# input pins sit 2 um off the 1.27 mm grid and so never connect to a drawn wire).
K.box_symbol("hwkit:74LVC1G332", "U", left=[(1, "A", "input"), (3, "B", "input"), (6, "C", "input")], right=[None, (4, "Y", "output")],
             top=[(5, "VCC", "power_in")], bottom=[(2, "GND", "power_in")], footprint=FP["sot236"], datasheet="https://www.ti.com/lit/ds/symlink/sn74lvc1g332.pdf")
# 2 x 6 2.54 mm flying-lead header, pin map as pilot 1 (odd row signals, 2 and 8 ground).
K.box_symbol("hwkit:FLY12", "J", left=[(3, "TCK", "passive"), (4, "SWDIO", "passive"), (5, "TDI", "passive"), (6, "TDO", "passive"), (7, "NRST", "passive"),
                                       (9, "UTX", "passive"), (10, "URX", "passive"), (11, "AUX1", "passive"), (12, "AUX2", "passive")],
             top=[(1, "VTGT", "passive")], bottom=[((2, 8), "GND", "passive")], footprint="Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical")

LCSC = {"1G125": "C23654", "1G126": "", "1G08": "", "1G332": "C43368", "1G07": "C7829", "ISO6741": "C5216432", "2N7002": "C8545"}


def gate(sh, kind, a, oe_or_b, y, vcc="+3V3", gnd="GND", at=(0, 0), near=None):
    """Single-gate 74LVC1G in SOT-23-5. 125: 1 OE#, 2 A, 4 Y. 126: 1 OE, 2 A, 4 Y. 08: 1 A, 2 B, 4 Y (KiCad 74xGxx symbols)."""
    pins = {"1": oe_or_b, "2": a, "4": y, "3": gnd, "5": vcc}
    if kind == "1G08": pins = {"1": a, "2": oe_or_b, "4": y, "3": gnd, "5": vcc}
    U = sh.part("U", f"74xGxx:74LVC{kind}", f"SN74LVC{kind}DBVR", FP["sot235"], at=at, pins=pins, LCSC=LCSC[kind])
    sh.C("100n", vcc, gnd, at=(at[0] + 4, at[1] - 7), near=(U.ref[0], "VCC"))
    return U


def led(sh, net_k, at, colour, rail="+3V3", r="1k"):
    """Active-low LED: rail - R - LED - pin."""
    rr = sh.R(r, rail, net_k + "_A", at=at)
    sh.two("D", "Device:LED", colour, net_k, net_k + "_A", at=rr[2].go(0, 3), dir="up", fp=FP["led"])


def led_pwr(sh, rail, gnd, at, colour="green", r="1k"):
    """Power LED: rail - R - LED - ground."""
    rr = sh.R(r, rail, "LED_" + rail.strip("+") + "_A", at=at)
    sh.two("D", "Device:LED", colour, gnd, "LED_" + rail.strip("+") + "_A", at=rr[2].go(0, 3), dir="up", fp=FP["led"])


def tp(sh, net, at): return sh.part("TP", "Connector:TestPoint", net, FP["tp"], at=at, pins={"1": net})


# ---------------------------------------------------------------- sheets
def usb_hub(sh):
    B.usb_c_device(sh, x=12, y=28, ports=False)
    U = sh.part("U", "hwkit:CH334R", "CH334R", FP["qsop16"], at=(62, 32), LCSC="C4154405",
                pins={"DPU+": "USB_D_P", "DMU-": "USB_D_N", "DP1+": "FT_USB_P", "DM1-": "FT_USB_N", "DP2+": "ST_USB_P", "DM2-": "ST_USB_N",
                      "DP3+": NC, "DM3-": NC, "DP4+": NC, "DM4-": NC, "V5": "VBUS", "VDD33": "HUB_3V3", "GND": "GND", "XI": "HUB_XI", "XO": "HUB_XO", "~{RESET}/CDP": NC})
    sh.C("2.2u", "VBUS", "GND", at=(52, 18), fp=FP["c0603"], near=("U", "V5")); sh.C("100n", "VBUS", "GND", at=(55, 18), near=("U", "V5"))
    sh.C("1u", "HUB_3V3", "GND", at=(72, 20), near=("U", "VDD33")); sh.C("100n", "HUB_3V3", "GND", at=(75, 20), near=("U", "VDD33"))
    tp(sh, "HUB_3V3", (78, 20))
    sh.part("Y", "Device:Crystal_GND24", "12MHz", FP["xtal"], at=(46, 42), rot=90, LCSC="C9002", MPN="X322512MSB4SI",
            pins={"1": "HUB_XI", "3": "HUB_XO", "2": "GND", "4": "GND"}, near=("U", "XI"))
    for net, row in (("FT_USB_P", 0), ("FT_USB_N", 1), ("ST_USB_P", 2), ("ST_USB_N", 3)):
        sh.port(net, U["DP1+" if row == 0 else "DM1-" if row == 1 else "DP2+" if row == 2 else "DM2-"], "bidirectional", stub=8)
    B.ldo_3v3(sh, x=30, y=66)
    for i in range(4): sh.part("H", "Mechanical:MountingHole", "M2", B.FP["m2"], at=(90 + 5 * i, 50))
    for i in range(3): sh.part("FID", "Mechanical:Fiducial", "Fiducial", B.FP["fid"], at=(90 + 5 * i, 56))
    sh.text("USB 2.0 high speed in, CH334R 4-port MTT hub: port 1 debug (FT2232H), port 2 CAN (STM32G0B1), 3 and 4 unused.", (6, 8), 1.5)
    sh.text("Mechanical: 4 x M2 holes, 3 fiducials", (88, 46))


def debug_if(sh):
    x, y = 46, 58
    U = sh.part("U", "Interface_USB:FT2232HL", "FT2232HL", FP["lqfp64"], at=(x, y), LCSC="C27882",
                pins={"VREGIN": "+3V3", "VREGOUT": "+1V8", "VCORE": "+1V8", "VCCIO": "+3V3", "VPHY": "FT_VPHY", "VPLL": "FT_VPLL", "GND": "GND", "AGND": "GND", "TEST": "GND",
                      "DM": "FT_USB_N", "DP": "FT_USB_P", "REF": "FT_REF", "~{RESET}": "FT_RESET_B", "OSCI": "FT_OSCI", "OSCO": "FT_OSCO",
                      "EECS": NC, "EECLK": NC, "EEDATA": NC,
                      "ADBUS0": "DBG_TCK", "ADBUS1": "DBG_TDI", "ADBUS2": "DBG_DI", "ADBUS3": "DBG_TMS", "ADBUS4": "FT_LED_ACT_B", "ADBUS5": "DBG_SWD_EN",
                      "ADBUS6": "DBG_SWDIO_OE_B", "ADBUS7": "DBG_SRST", "ACBUS0": NC, "ACBUS1": "DBG_AUX1", "ACBUS2": "DBG_AUX2", "ACBUS3": NC, "ACBUS4": NC,
                      "ACBUS5": "DBG_GPIO_C", "ACBUS6": "DBG_GPIO_D", "ACBUS7": NC, "BDBUS0": "DBG_UTX", "BDBUS1": "DBG_URX", "BDBUS2": "DBG_RTS_B", "BDBUS3": "DBG_CTS_B",
                      "BDBUS4": NC, "BDBUS5": NC, "BDBUS6": NC, "BDBUS7": NC, "BCBUS0": NC, "BCBUS1": NC, "BCBUS2": NC, "BCBUS3": "FT_LED_RX_B", "BCBUS4": "FT_LED_TX_B",
                      "BCBUS5": NC, "BCBUS6": NC, "BCBUS7": NC, "~{PWREN}": "FT_LED_USB_B", "~{SUSPEND}": NC})
    top = y - 30
    for rail, names in (("+1V8", ("VCORE",)), ("+3V3", ("VCCIO",))):
        ps = sorted((p for p in U.pins if p.name in names), key=lambda p: p.c[0]); yy = ps[0].g[1] - 1.5
        for p in ps: sh.wire(rail, p, (p.g[0], yy))
        sh.wire(rail, (ps[0].g[0], yy), (ps[-1].g[0], yy)); sh.power(rail, (ps[0].g[0] + 0.5, yy))
    # supplies along the top: ferrite-filtered PHY and PLL, then core and I/O decoupling
    for net, cx in (("FT_VPHY", x - 22), ("FT_VPLL", x - 14)):
        sh.part("FB", "Device:FerriteBead", "BLM18KG121TN1D", FP["fb"], at=(cx, top - 6), rot=90, LCSC="C85831", pins={"1": "+3V3", "2": net})
        sh.C("4.7u", net, "GND", at=(cx + 3, top - 1), fp=FP["c0603"], near=("U", net[3:])); sh.C("100n", net, "GND", at=(cx + 6, top - 1), near=("U", net[3:]))
    for i, (val, fp, rail, pin) in enumerate((("4.7u", "c0603", "+1V8", "VREGOUT"), ("100n", "c0402", "+1V8", "VCORE"), ("100n", "c0402", "+1V8", "VCORE"), ("100n", "c0402", "+1V8", "VCORE"),
                                               ("4.7u", "c0603", "+3V3", "VREGIN"), ("100n", "c0402", "+3V3", "VREGIN"),
                                               ("100n", "c0402", "+3V3", "VCCIO"), ("100n", "c0402", "+3V3", "VCCIO"), ("100n", "c0402", "+3V3", "VCCIO"), ("100n", "c0402", "+3V3", "VCCIO"))):
        sh.C(val, rail, "GND", at=(x - 4 + 4 * i, top - 1), fp=FP[fp], near=("U", pin))
    # USB, reference, reset, crystal, EEPROM on the left
    sh.port("FT_USB_N", U["DM"], "bidirectional", stub=10); sh.port("FT_USB_P", U["DP"], "bidirectional", stub=10)
    sh.R("12k 1%", "FT_REF", "GND", at=U["REF"].go(-6, 0), LCSC="C22790", near=("U", "REF"))
    sh.R("10k", "FT_RESET_B", "+3V3", at=U["~{RESET}"].go(-9, 0), dir="left")
    sh.part("Y", "Device:Crystal_GND24", "12MHz", FP["xtal"], at=(x - 20, U["OSCI"].g[1] + 2), rot=90, LCSC="C9002", MPN="X322512MSB4SI",
            pins={"1": "FT_OSCI", "3": "FT_OSCO", "2": "GND", "4": "GND"}, near=("U", "OSCI"))
    sh.C("27p", "FT_OSCI", "GND", at=(x - 28, U["OSCI"].g[1] - 3), LCSC="C1656", near=("Y", "1")); sh.C("27p", "FT_OSCO", "GND", at=(x - 26, U["OSCO"].g[1] + 3), LCSC="C1656", near=("Y", "3"))
    # channel A: JTAG/SWD (MPSSE). Pulls and SWD_EN LED as steppenprobe.
    rx = x + 18
    sh.R("10k", "DBG_SWD_EN", "GND", at=(rx + 26, U["ADBUS5"].g[1] - 1))
    sh.R("10k", "+3V3", "DBG_SWDIO_OE_B", at=(rx + 30, U["ADBUS6"].g[1] - 6))
    sh.R("100k", "DBG_SRST", "GND", at=(rx + 22, U["ADBUS7"].g[1] + 1))
    rl = sh.R("1k", "DBG_SWD_EN", "LED_SWD_A", at=(rx + 34, U["ADBUS5"].g[1] - 1))
    sh.two("D", "Device:LED", "blue", "GND", "LED_SWD_A", at=rl[2].go(0, 3), dir="up", fp=FP["led"])
    # SWD/JTAG steering on the probe side (so only one buffer is needed on the target side):
    #   TMSX  = SWD_EN ? TDI(DO) : TMS        TMS_OE_B = SWD_EN AND SWDIO_OE_B (JTAG: always driven)
    #   DI    = SWD_EN ? SWDIO return : TDO return
    gx = x + 62
    gate(sh, "1G125", "DBG_TMS", "DBG_SWD_EN", "DBG_TMSX", at=(gx, y - 26))
    gate(sh, "1G126", "DBG_TDI", "DBG_SWD_EN", "DBG_TMSX", at=(gx, y - 14))
    gate(sh, "1G08", "DBG_SWD_EN", "DBG_SWDIO_OE_B", "DBG_TMS_OE_B", at=(gx, y - 2))
    gate(sh, "1G125", "DBG_TDO_RET", "DBG_SWD_EN", "DBG_DI", at=(gx, y + 10))
    gate(sh, "1G126", "DBG_SWDIO_RET", "DBG_SWD_EN", "DBG_DI", at=(gx, y + 22))
    # channel B: UART, RX taken from the target's UART TX or from SWO (TDO pin)
    sw = sh.part("SW", "Switch:SW_SPDT", "RX: UART / SWO", FP["spdt"], at=(gx, y + 32), pins={"B": "DBG_URX", "A": "DBG_URX_RET", "C": "DBG_TDO_RET"})
    sh.R("100k", "+3V3", "DBG_URX", at=(gx - 8, y + 28))
    for net, row in (("FT_LED_ACT_B", 0), ("FT_LED_RX_B", 1), ("FT_LED_TX_B", 2), ("FT_LED_USB_B", 3)):
        led(sh, net, (x + 22 + 4 * row, y + 30), ("green", "yellow", "red", "green")[row])
    for n, i in (("DBG_GPIO_C", 0), ("DBG_GPIO_D", 1), ("DBG_RTS_B", 2), ("DBG_CTS_B", 3)): tp(sh, n, (x + 30 + 3 * i, U["ACBUS5"].g[1] + 3 * i))
    # ports to the isolation sheet, all on the right
    for net, shape in (("DBG_TCK", "output"), ("DBG_TDI", "output"), ("DBG_SRST", "output"), ("DBG_AUX1", "output"), ("DBG_AUX2", "output"), ("DBG_UTX", "output")):
        sh.port(net, U[{"DBG_TCK": "ADBUS0", "DBG_TDI": "ADBUS1", "DBG_SRST": "ADBUS7", "DBG_AUX1": "ACBUS1", "DBG_AUX2": "ACBUS2", "DBG_UTX": "BDBUS0"}[net]], shape, stub=6)
    sh.text("Pin map = OpenOCD interface/ftdi/steppenprobe.cfg (ADBUS0 TCK, 1 TDI/DO, 2 TDO/DI, 3 TMS, 4 LED, 5 SWD_EN, 6 SWDIO_OE, 7 SRST).", (6, 6), 1.5)
    sh.text("Stock OpenOCD drives it: openocd -f interface/ftdi/steppenprobe.cfg [-c 'transport select swd'] -f target/...", (6, 9), 1.5)
    sh.text("No EEPROM: enumerates as 0403:6010 dual UART; MPSSE needs none (FTDI DS_FT2232H sec. 4.2), as on steppenprobe.", (6, 12), 1.27)
    return U


def debug_iso(sh, rx_ports):
    """Three ISO6741 (3 forward, 1 reverse each): 9 signals to the target, 3 back. Side 2 runs at the target's voltage,
    so the isolators are also the level shifters (1.71 to 5.5 V, TI SLLSFJ6)."""
    rows = (("DBG_TCK", "DBG_TDI", "DBG_TMSX", "DBG_TDO_RET", "T_TCK_ISO", "T_TDI_ISO", "T_TMSX", "T_TDO", "T_EN"),
            ("DBG_TMS_OE_B", "DBG_SRST", "DBG_UTX", "DBG_SWDIO_RET", "T_TMS_OE_B", "T_SRST", "T_UTX_ISO", "T_SWDIO", "T_EN"),
            ("GND", "DBG_AUX1", "DBG_AUX2", "DBG_URX_RET", "T_USB_OFF", "T_AUX1_ISO", "T_AUX2_ISO", "T_URX", "VTGT"))
    for i, (a, b, c, outd, oa, ob, oc, ind, en2) in enumerate(rows):
        yy = 22 + 30 * i
        U = sh.part("U", "Isolator:ISO6741", "ISO6741DWR", FP["soic16w"], at=(36, yy), LCSC=LCSC["ISO6741"],
                    pins={"V_{CC1}": "+3V3", "GND1": "GND", "EN1": "+3V3", "INA": a, "INB": b, "INC": c, "OUTD": outd,
                          "V_{CC2}": "VTGT", "GND2": "GND_TGT", "EN2": en2, "OUTA": oa, "OUTB": ob, "OUTC": oc, "IND": ind})
        sh.C("100n", "+3V3", "GND", at=(28, yy - 10), near=("U", "V_{CC1}")); sh.C("100n", "VTGT", "GND_TGT", at=(44, yy - 10), near=("U", "V_{CC2}"))
        e1 = U["EN1"]; sh.wire("+3V3", e1, e1.go(-1, 0), e1.go(-1, 2)); sh.power("+3V3", e1.go(-1, 2))
        if en2 == "VTGT": e2 = U["EN2"]; sh.wire("VTGT", e2, e2.go(1, 0), e2.go(1, 2)); sh.power("VTGT", e2.go(1, 2))
        if a == "GND": ia = U["INA"]; sh.wire("GND", ia, ia.go(-1, 0), ia.go(-1, -1)); sh.power("GND", ia.go(-1, -1))
        for net in (a, b, c, outd):
            if net in rx_ports: sh.port(net, U[{a: "INA", b: "INB", c: "INC", outd: "OUTD"}[net]], "input" if net != outd else "output", stub=6)
    sh.text("Barrier: 4 mm creepage and clearance between GND and GND_TGT domains (IEC 60664-1, pilot 1 isolation sheet).", (6, 6), 1.5)
    # USB-off detect: when the probe side is unpowered the isolator outputs default high; T_USB_OFF turns Q on and
    # pulls EN2 of the signal isolators low, so an unplugged probe never drives a live target.
    sh.part("Q", "Transistor_FET:2N7002", "2N7002", FP["sot23"], at=(50, 98), LCSC=LCSC["2N7002"], pins={"G": "T_USB_OFF", "S": "GND_TGT", "D": "T_EN"})
    sh.R("100k", "VTGT", "T_EN", at=(56, 90))
    # target-side drivers
    gate(sh, "1G125", "T_TMSX", "T_TMS_OE_B", "T_SWDIO_DRV", vcc="VTGT", gnd="GND_TGT", at=(68, 40))
    sh.R("100k", "VTGT", "T_TMS_OE_B", at=(62, 46))
    sh.R("47", "T_SWDIO_DRV", "T_SWDIO", at=(76, 40), dir="right")
    sh.part("Q", "Transistor_FET:2N7002", "2N7002", FP["sot23"], at=(70, 56), LCSC=LCSC["2N7002"], pins={"G": "T_SRST", "S": "GND_TGT", "D": "T_NRST"})
    sh.R("100k", "T_SRST", "GND_TGT", at=(64, 58)); sh.R("10k", "VTGT", "T_NRST", at=(76, 50))
    sh.part("SW", "Switch:SW_Push", "TARGET RESET", FP["tact"], at=(82, 60), pins={"1": "T_NRST", "2": "GND_TGT"})
    for a, b, i in (("T_TCK_ISO", "T_TCK", 0), ("T_TDI_ISO", "T_TDI", 1), ("T_UTX_ISO", "T_UTX", 2)):
        sh.R("47", a, b, at=(56, 14 + 4 * i + (14 if i == 2 else 0)), dir="right")
    sh.R("1k", "T_AUX1_ISO", "T_AUX1", at=(62, 78), dir="right"); sh.R("1k", "T_AUX2_ISO", "T_AUX2", at=(62, 82), dir="right")
    for n, rail, i in (("T_SWDIO", "VTGT", 0), ("T_URX", "VTGT", 1), ("T_TDO", "GND_TGT", 2), ("T_TCK", "GND_TGT", 3)):
        if rail == "VTGT": sh.R("100k", rail, n, at=(90 + 4 * i, 20))
        else: sh.R("100k", n, rail, at=(90 + 4 * i, 24))
    # ESD on every target pin (USBLC6-2SC6 used as a 4-line clamp to VTGT)
    for i, (a, b) in enumerate((("T_TCK", "T_SWDIO"), ("T_TDI", "T_TDO"), ("T_NRST", "T_UTX"), ("T_URX", NC))):
        sh.part("U", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP["sot236"], at=(108, 30 + 12 * i), LCSC="C7519",
                pins={"1": a, "6": a, "3": b, "4": b, "2": "GND_TGT", "5": "VTGT"})
    # target supply: from the target (VTref) or from the probe's isolated, current-limited 3.0 V
    sh.part("SW", "Switch:SW_SPDT", "VTGT: TARGET / PROBE", FP["spdt"], at=(96, 100), pins={"B": "VTGT", "A": "VTGT_PROBE", "C": NC})
    sh.two("D", "Device:D_Schottky", "B5819WS", "VTGT_PROBE", "+3V3_TGT", at=(104, 98), dir="right", fp=FP["sod323"], LCSC="C22624")
    sh.C("1u", "VTGT", "GND_TGT", at=(112, 86)); sh.C("100n", "VTGT", "GND_TGT", at=(108, 86)); sh.C("100n", "VTGT", "GND_TGT", at=(104, 86))
    led_pwr(sh, "VTGT", "GND_TGT", (96, 86))
    # KiCad's Arm and ST connector symbols (pin numbers = Arm Cortex 10-pin and ST STDC14 standards), mirrored so signals face the circuit
    cx = {1: "VTGT", 2: "T_SWDIO", 3: "GND_TGT", 4: "T_TCK", 5: "GND_TGT", 6: "T_TDO", 7: NC, 8: "T_TDI", 9: "GND_TGT", 10: "T_NRST"}
    Js = [sh.part("J", "Connector:Conn_ARM_JTAG_SWD_10", "Cortex Debug 10", FP["cortex10"], at=(144, 22), mirror="y", pins={str(k): v for k, v in cx.items()})]
    st = {1: NC, 2: NC, 9: NC, 13: "T_UTX", 14: "T_URX", 3: "VTGT", 4: "T_SWDIO", 5: "GND_TGT", 6: "T_TCK", 7: "GND_TGT", 8: "T_TDO", 10: "T_TDI", 11: "GND_TGT", 12: "T_NRST"}
    Js.append(sh.part("J", "Connector:Conn_ST_STDC14", "STDC14 (Tag-Connect TC2070)", FP["stdc14"], at=(144, 52), mirror="y", pins={str(k): v for k, v in st.items()}))
    fl = {1: "VTGT", 2: "GND_TGT", 3: "T_TCK", 4: "T_SWDIO", 5: "T_TDI", 6: "T_TDO", 7: "T_NRST", 8: "GND_TGT", 9: "T_UTX", 10: "T_URX", 11: "T_AUX1", 12: "T_AUX2"}
    Js.append(sh.part("J", "hwkit:FLY12", "Flying leads 2.54", FP["fly12"], at=(146, 82), pins={str(k): v for k, v in fl.items()}))
    for J in Js:          # three connectors in parallel: joined by name, as a person draws a connector field
        for p in J.pins:
            if p.net not in (NC, None) and p.net not in RAILS: sh.label(p.net, p, stub=3, island=True)
    for i, n in enumerate(("VTGT", "GND_TGT", "T_TCK", "T_SWDIO", "T_NRST")): tp(sh, n, (118 + 5 * i, 96))
    sh.text("Target side: everything right of the isolators is on GND_TGT and runs at VTGT (1.8 to 5 V).", (60, 108), 1.5)


def can_mcu(sh):
    U = B.stm32g0b1_core(sh, x=52, y=34,
                         use={"PD0": "CAN1_RX", "PD1": "CAN1_TX", "PB0": "CAN2_RX", "PB1": "CAN2_TX", "PA15": "CAN1_EN_B", "PB2": "CAN2_EN_B",
                              "PA11": "ST_USB_N", "PA12": "ST_USB_P", "PA3": "LED_RX_B", "PA4": "LED_TX_B", "PA5": "LED_STAT_B"},
                         leds=(("PA3", "LED_RX_B", "green"), ("PA4", "LED_TX_B", "red"), ("PA5", "LED_STAT_B", "blue")))
    for net, pin, shape in (("CAN1_RX", "PD0", "input"), ("CAN1_TX", "PD1", "output")): sh.port(net, U[pin], shape, stub=4)
    for net, pin, shape in (("CAN2_RX", "PB0", "input"), ("CAN2_TX", "PB1", "output"), ("CAN2_EN_B", "PB2", "output"), ("CAN1_EN_B", "PA15", "output")):
        sh.port(net, U[pin], shape, stub=10)
    sh.port("ST_USB_N", U["PA11"], "bidirectional", stub=10); sh.port("ST_USB_P", U["PA12"], "bidirectional", stub=10)
    for i, n in enumerate(("CAN1_TX", "CAN1_RX", "CAN2_TX", "CAN2_RX")): tp(sh, n, (72 + 4 * i, 48))
    sh.text("candleLight FD pin map (Zephyr boards/others/candlelightfd): FDCAN1 PD0/PD1, FDCAN2 PB0/PB1, EN PA15/PB2 active low, LEDs PA3/PA4.", (6, 8), 1.5)


def can_iso(sh):
    for n in (1, 2):
        c = f"CAN{n}_"; y0 = 10 + 46 * (n - 1)
        gate_ = sh.part("U", "hwkit:74LVC1G332", "SN74LVC1G332DBVR", FP["sot236"], at=(24, y0 + 14), LCSC=LCSC["1G332"],
                        pins={"1": c + "TX", "3": c + "EN_B", "6": c + "SILENT", "4": c + "TXD_G", "5": "+3V3", "2": "GND"})
        sh.C("100n", "+3V3", "GND", at=(18, y0 + 6), near=("U", "VCC"))
        sh.port(c + "TX", gate_["1"], "input", stub=6); sh.port(c + "EN_B", gate_["3"], "input", stub=4)
        sh.R("10k", "+3V3", c + "EN_B", at=(20, y0 + 31))      # disabled (recessive) until firmware drives EN_B low
        sh.part("SW", "Switch:SW_SPDT", f"CAN{n}: LISTEN / NORMAL", FP["spdt"], at=(12, y0 + 26), pins={"B": c + "SILENT", "A": "+3V3", "C": "GND"})
        sh.R("100k", "+3V3", c + "SILENT", at=(20, y0 + 22))
        sh.part("JP", "Jumper:SolderJumper_2_Open", "force enable", FP["jp"], at=(14, y0 + 34), pins={"A": c + "EN_B", "B": "GND"})
        U = sh.part("U", "hwkit:ISO1042", "ISO1042BDWR", FP["soic16w"], at=(48, y0 + 16), LCSC="C2671499",
                    pins={"TXD": c + "TXD_G", "RXD": c + "RX", "VCC1": "+3V3", "GND1": "GND", "VCC2": "+5V_CAN", "GND2": "GND_CAN", "CANH": c + "H", "CANL": c + "L",
                          "4": NC, "6": NC, "7": NC, "14": NC})
        sh.wire(c + "TXD_G", gate_["4"], (U["TXD"].g[0] - 4, gate_["4"].g[1]), (U["TXD"].g[0] - 4, U["TXD"].g[1]), U["TXD"])
        rxe = sh.wire(c + "RX", U["RXD"], U["RXD"].go(-2, 0), U["RXD"].go(-2, 23), (8, U["RXD"].g[1] + 23))
        sh.port(c + "RX", (8, U["RXD"].g[1] + 23), "output", stub=0, dir="left")
        sh.C("100n", "+3V3", "GND", at=(40, y0 + 4), near=("U", "VCC1")); sh.C("100n", "+5V_CAN", "GND_CAN", at=(58, y0 + 4), near=("U", "VCC2"))
        sh.C("2.2u", "+5V_CAN", "GND_CAN", at=(62, y0 + 4), fp=FP["c0603"], near=("U", "VCC2"))
        sh.R("60.4", c + "H", c + "TM", at=(74, y0 + 12), fp=FP["r0805"]); sh.R("60.4", c + "TM", c + "TSW", at=(74, y0 + 18), fp=FP["r0805"])
        sh.C("4.7n 100V", c + "TM", "GND_CAN", at=(80, y0 + 16), fp=FP["c0603"])
        sh.part("SW", "Switch:SW_SPDT", f"CAN{n}: TERM ON / OFF", FP["spdt"], at=(80, y0 + 28), pins={"B": c + "TSW", "A": c + "L", "C": NC})
        sh.part("D", "Power_Protection:NUP2105L", "TVS (not fitted)", FP["sot23"], at=(92, y0 + 22), dnp=True, pins={"1": c + "H", "2": c + "L", "3": "GND_CAN"})
        tp(sh, c + "H", (100, y0 + 8)); tp(sh, c + "L", (104, y0 + 8))
        sh.part("J", "Connector_Generic:Conn_01x03", f"CAN{n} screw", FP["screw3"], at=(150, y0 + 12), pins={"Pin_1": c + "H", "Pin_2": c + "L", "Pin_3": "GND_CAN"})
    sh.part("J", "hwkit:DE9_CAN", "CAN1 DE-9 (CiA 303-1)", FP["de9"], at=(126, 18),
            pins={"CAN_H": "CAN1_H", "CAN_L": "CAN1_L", "3": "GND_CAN", "6": "GND_CAN", "SHELL": "CAN_SHIELD", "1": NC, "4": NC, "5": NC, "8": NC, "9": NC})
    sh.R("1M", "CAN_SHIELD", "GND_CAN", at=(118, 34)); sh.C("4.7n 100V", "CAN_SHIELD", "GND_CAN", at=(122, 34), fp=FP["c0603"])
    for i in range(2):
        sh.part("J", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "CAN2 JST-GH (DroneCAN)", FP["jstgh4"], at=(126 + 14 * i, 66), LCSC="C20584968", MPN="SM04B-GHS-TB",
                pins={"Pin_1": NC, "Pin_2": "CAN2_H", "Pin_3": "CAN2_L", "Pin_4": "GND_CAN", "MountPin": "GND_CAN"})
    led_pwr(sh, "+5V_CAN", "GND_CAN", (110, 92), r="2.2k")
    tp(sh, "+5V_CAN", (120, 92)); tp(sh, "GND_CAN", (124, 92))
    sh.text("Listen-only in hardware: TXD = OR(MCU TX, EN_B, switch). Recessive until firmware enables the channel; the switch overrides firmware.", (6, 106), 1.5)
    sh.text("ISO1042: bus pins +-70 V (covers a 14S pack, 58.8 V), 5 Mbit/s. TVS footprint only: no part has standoff > 58.8 V and clamp < 70 V.", (6, 110), 1.5)


def iso_pwr(sh):
    def pp(y0, pa, pb, sa, sb, vsec, gnd):
        U = sh.part("U", "hwkit:SN6505B", "SN6505BDBVR", FP["sot236"], at=(18, y0), LCSC="C74518", pins={"VCC": "VBUS", "GND": "GND", "EN": "VBUS", "CLK": "GND", "D1": pa, "D2": pb})
        sh.C("2.2u", "VBUS", "GND", at=(10, y0 - 8), fp=FP["c0603"], near=("U", "VCC")); sh.C("100n", "VBUS", "GND", at=(13, y0 - 8), near=("U", "VCC"))
        sh.part("T", "hwkit:XFMR_760390014", "760390014", FP["xfmr"], at=(38, y0), MPN="Wurth 760390014",
                pins={"P1": pa, "PCT": "VBUS", "P3": pb, "S6": sa, "SCT": gnd, "S4": sb})
        sh.two("D", "Device:D_Schottky", "B5819WS", vsec, sa, at=(52, y0 - 4), dir="left", fp=FP["sod323"], LCSC="C22624")
        sh.two("D", "Device:D_Schottky", "B5819WS", vsec, sb, at=(52, y0 + 4), dir="left", fp=FP["sod323"], LCSC="C22624")
        sh.C("10u 25V", vsec, gnd, at=(58, y0 - 2), fp=FP["c0805"]); sh.C("100n", vsec, gnd, at=(61, y0 - 2))
        tp(sh, vsec, (64, y0 - 4))
    pp(20, "PP1_A", "PP1_B", "SEC1_A", "SEC1_B", "VSEC_CAN", "GND_CAN")
    U = sh.part("U", "Regulator_Linear:AMS1117-3.3", "LDL1117S50R", FP["sot223"], at=(80, 20), LCSC="C970558", pins={"VI": "VSEC_CAN", "VO": "+5V_CAN", "GND": "GND_CAN"})
    sh.C("10u", "+5V_CAN", "GND_CAN", at=(90, 22), fp=FP["c0805"]); sh.C("100n", "+5V_CAN", "GND_CAN", at=(94, 22))
    pp(56, "PP2_A", "PP2_B", "SEC2_A", "SEC2_B", "VSEC_TGT", "GND_TGT")
    # current limit for the probe-powered target rail: 0.65 V / 13 ohm = 50 mA (was 10 ohm / 65 mA in rev A, cut for the USB budget)
    sh.R("13", "VSEC_TGT", "LIM_E", at=(72, 50), dir="right", fp=FP["r0805"])
    sh.part("Q", "Transistor_BJT:MMBT3906", "MMBT3906", FP["sot23"], at=(76, 60), pins={"E": "VSEC_TGT", "B": "LIM_E", "C": "LIM_B"})
    sh.part("Q", "Transistor_BJT:BCX53", "BCX53-16", FP["sot89"], at=(86, 52), rot=90, pins={"E": "LIM_E", "B": "LIM_B", "C": "VLIM_TGT"})
    sh.R("2.2k", "LIM_B", "GND_TGT", at=(84, 60)); sh.C("1u", "VLIM_TGT", "GND_TGT", at=(94, 58), fp=FP["c0603"])
    sh.part("U", "Regulator_Linear:AMS1117-3.3", "LDL1117S33R", FP["sot223"], at=(100, 56), LCSC="C435835", pins={"VI": "VLIM_TGT", "VO": "+3V3_TGT", "GND": "GND_TGT"})
    sh.C("10u", "+3V3_TGT", "GND_TGT", at=(104, 44), fp=FP["c0805"]); sh.C("100n", "+3V3_TGT", "GND_TGT", at=(108, 44))
    tp(sh, "+3V3_TGT", (98, 44))
    sh.text("Two isolated supplies: SN6505B push-pull + Wurth 760390014 (1:1.3) + Schottky full-wave + LDO. CAN domain 5 V, debug domain 3.3 V (about 3.0 V at the target after the diode).", (6, 6), 1.5)
    sh.text("SN6505B CLK to GND = internal oscillator (TI SLLSEP9). Transformer is a DigiKey consigned part.", (6, 76), 1.27)


def build():
    d = Design("mpd_rev_b", "Multiprotocol debugger rev B", rails=RAILS, rev="B", date="2026-12-03",
               company="Weymen Koo. Drawn by Claude (AI-generated, not yet reviewed)")
    top = d.sheet(1, "1 Top", paper="A4")
    s2 = d.sheet(2, "2 USB hub and power"); s3 = d.sheet(3, "3 Debug interface", paper="A3"); s4 = d.sheet(4, "4 Debug isolation and target", paper="A3")
    s5 = d.sheet(5, "5 CAN MCU"); s6 = d.sheet(6, "6 CAN isolation and connectors", paper="A3"); s7 = d.sheet(7, "7 Isolated power")
    usb_hub(s2); debug_if(s3)
    debug_iso(s4, rx_ports={"DBG_TCK", "DBG_TDI", "DBG_TMSX", "DBG_TDO_RET", "DBG_TMS_OE_B", "DBG_SRST", "DBG_UTX", "DBG_SWDIO_RET", "DBG_AUX1", "DBG_AUX2", "DBG_URX_RET"})
    # sheet 3 ports for the steered signals (drawn at the gate outputs/inputs)
    for net, shape in (("DBG_TMSX", "output"), ("DBG_TMS_OE_B", "output"), ("DBG_TDO_RET", "input"), ("DBG_SWDIO_RET", "input"), ("DBG_URX_RET", "input")):
        pin = next(p for q in s3.parts for p in q.pins if p.net == net and q.ref.startswith(("U", "SW")) and q.lib != "Interface_USB:FT2232HL")
        s3.port(net, pin, shape, stub=4)
    can_mcu(s5); can_iso(s6); iso_pwr(s7)

    ORDER = ["FT_USB_P", "FT_USB_N", "ST_USB_P", "ST_USB_N", "DBG_TCK", "DBG_TDI", "DBG_TMSX", "DBG_TMS_OE_B", "DBG_SRST", "DBG_UTX", "DBG_AUX1", "DBG_AUX2",
             "DBG_TDO_RET", "DBG_SWDIO_RET", "DBG_URX_RET", "CAN1_TX", "CAN1_EN_B", "CAN1_RX", "CAN2_TX", "CAN2_EN_B", "CAN2_RX"]
    def ports(sh): return sorted(((p["net"], p["shape"]) for p in sh.ports), key=lambda t: ORDER.index(t[0]))
    def sym(sh, at, w, side_of):
        ps = ports(sh); L = [p for p in ps if side_of(p) == "left"]; R = [p for p in ps if side_of(p) == "right"]
        pins = [(n, s, "left", 2 + 2 * i) for i, (n, s) in enumerate(L)] + [(n, s, "right", 2 + 2 * i) for i, (n, s) in enumerate(R)]
        return top.child(sh, at=at, size=(w, 2 * max(len(L), len(R), 1) + 2), pins=pins)
    sym(s2, (6, 14), 16, lambda p: "right")
    sym(s3, (36, 10), 18, lambda p: "left" if p[0].startswith("FT_USB") else "right")
    sym(s4, (72, 10), 18, lambda p: "left")
    sym(s5, (36, 46), 16, lambda p: "left" if p[0].startswith("ST_USB") else "right")
    sym(s6, (72, 46), 18, lambda p: "left")
    sym(s7, (6, 46), 16, lambda p: "right")
    top.text("Multiprotocol debugger rev B", (6, 4), 3.0)
    top.text("USB-C -> CH334R hub -> FT2232HL (JTAG/SWD/UART, OpenOCD) -> 3 x ISO6741 -> target (1.8 to 5 V)", (6, 7), 1.5)
    top.text("                     -> STM32G0B1 (gs_usb, 2 x CAN FD)  -> 2 x ISO1042 -> CAN (+-70 V bus)", (6, 9.5), 1.5)
    for sh in d.sheets: sh.finish()
    return d


if __name__ == "__main__":
    d = build(); out = os.path.join(HERE, "hardware"); d.write(out)
    for sh in d.sheets:
        print(f"{sh.name}: {len(sh.parts)} parts, unrouted {sh.unrouted[:6]}{'...' if len(sh.unrouted) > 6 else ''} ({len(sh.unrouted)})")
