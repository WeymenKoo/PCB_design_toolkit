"""One-port debugger rev D: ARM 20-pin JTAG/SWD, UART/ESP32, CAN FD and switched power out; one USB-C; isolated to 60 V.

Plan (Weymen, 2026-12-04): https://claude.ai/artifact/K27H3Wt4ZDrReNoXcN9x8i ; rev C: https://claude.ai/artifact/MGTUejGxWduuw3UMfSAnxc ; rev D: fixes from the external rev C review (2026-12-05)
  USB-C -> ADuM3160 (full-speed USB isolator) -> TUSB2036 hub (self-powered, 2 ports, no EEPROM)
     port 1: RP2040 + GD25Q16 running Raspberry Pi debugprobe (CMSIS-DAP v2 + CDC UART), PROBE_IO_OEN pin map
     port 2: STM32G431RBT6 running CANnectivity (Zephyr, gs_usb), FDCAN1 on PB8/PB9 as Zephyr's mks_canable_v20
  Supplies: tool supply SN6505B + Wurth 750315371 (always fitted); target supply TRACO TEA 1-0505E (optional, hand-soldered)
  feeding a TPS2553 100 mA budget limiter, then TPS22950C switches (+3V3_OUT, +5V_OUT) enabled by the RP2040 interlock.
  Domain A = laptop ground (GND). Domain B = target ground (GND_T): probe, CAN and powered output share it.
Pin numbers of project symbols come from the datasheets listed beside each symbol (read 2026-12-04 through WebFetch).
Run from tools/:  python3 -m hwkit build examples/one_port_debugger/board.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from hwkit.draft import Design, NC
from hwkit import blocks as B
from hwkit import kisym as K

HERE = os.path.dirname(os.path.abspath(__file__))
FP = dict(B.FP, soic16w="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", lqfp32="Package_QFP:LQFP-32_7x7mm_P0.8mm", lqfp64="Package_QFP:LQFP-64_10x10mm_P0.5mm",
          qfn56="Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", sot235="Package_TO_SOT_SMD:SOT-23-5", sc70_6="Package_TO_SOT_SMD:SOT-363_SC-70-6",
          vssop8="Package_SO:VSSOP-8_2.3x2mm_P0.5mm", sod323="Diode_SMD:D_SOD-323", fb="Inductor_SMD:L_0603_1608Metric",
          jp2="Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", jp3="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
          usbc="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
          stdc14="Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Horizontal", esp6="Connector_PinHeader_1.27mm:PinHeader_2x03_P1.27mm_Horizontal",
          hobby7="Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Horizontal", jstgh6="Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
          term3="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MPT-0,5-3-2.54_1x03_P2.54mm_Horizontal",
          sip7="Converter_DCDC:Converter_DCDC_TRACO_TEA1-xxxx_THT", xfmr="hwkit:Transformer_Wuerth_750315371", slide="Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN", slide2="Button_Switch_SMD:SW_DPDT_CK_JS202011JCQN", r1206="Resistor_SMD:R_1206_3216Metric",
          idc20="Connector_IDC:IDC-Header_2x10_P2.54mm_Horizontal", h2x2="Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Horizontal",
          h2x3="Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Horizontal", xtal_abm8="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", xtal_hc49="Crystal:Crystal_SMD_HC49-SD")
RAILS = ("GND", "VBUS", "GND_T", "+5V_T", "+3V3_T", "+1V1_T", "+5V_TGT_RAW", "+5V_TGT", "+3V3_TGT", "VTREF", "+3V3_OUT", "+5V_OUT")

# ---------------------------------------------------------------- project symbols (pin numbers from the named datasheet)
# ADuM3160BRWZ SOIC-16W, ADI datasheet pin table: 1 VBUS1, 2/8 GND1, 3 VDD1, 4 PDEN, 5 SPU, 6 UD-, 7 UD+, 9/15 GND2, 10 DD+, 11 DD-, 12 PIN, 13 SPD, 14 VDD2, 16 VBUS2.
K.box_symbol("hwkit:ADuM3160", "U", left=[(7, "UD+", "bidirectional"), (6, "UD-", "bidirectional"), None, (4, "PDEN", "input"), (5, "SPU", "input"), None, (3, "VDD1", "power_out")],
             right=[(10, "DD+", "bidirectional"), (11, "DD-", "bidirectional"), None, (12, "PIN", "input"), (13, "SPD", "input"), None, (14, "VDD2", "power_out")],
             top=[(1, "VBUS1", "power_in"), None, None, (16, "VBUS2", "power_in")], bottom=[((2, 8), "GND1", "power_in"), None, None, ((9, 15), "GND2", "power_in")], width=30.48,
             footprint=FP["soic16w"], datasheet="https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf")
# TCAN1042HGVDR SOIC-8, TI SLLSES7D: 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB (high = standby).
K.box_symbol("hwkit:TCAN1042V", "U", left=[(1, "TXD", "input"), (4, "RXD", "output"), (8, "STB", "input")], right=[(7, "CANH", "bidirectional"), (6, "CANL", "bidirectional")],
             top=[(3, "VCC", "power_in"), (5, "VIO", "power_in")], bottom=[(2, "GND", "power_in")], footprint=FP["soic8"], datasheet="https://www.ti.com/lit/gpn/tcan1042hgv")
# C&K JS202011JCQN DPDT slide: poles 2 and 5 are common; slide to the A side joins 2-1 and 5-4.
K.box_symbol("hwkit:SW_DPDT", "SW", left=[(2, "1C", "passive"), None, (5, "2C", "passive")], right=[(1, "1A", "passive"), (3, "1B", "passive"), (4, "2A", "passive"), (6, "2B", "passive")],
             width=15.24, footprint="Button_Switch_SMD:SW_DPDT_CK_JS202011JCQN", datasheet="https://www.ckswitches.com/media/1422/js.pdf")
# TPS2553DBVR SOT-23-6 (DBV), TI SLVS841: 1 IN, 2 GND, 3 EN (active high), 4 FAULT (open drain), 5 ILIM, 6 OUT. Auto-retry current limit.
K.box_symbol("hwkit:TPS2553", "U", left=[(1, "IN", "power_in"), (3, "EN", "input"), (5, "ILIM", "passive")], right=[(6, "OUT", "power_out"), (4, "~{FAULT}", "open_collector")],
             bottom=[(2, "GND", "power_in")], footprint="Package_TO_SOT_SMD:SOT-23-6", datasheet="https://www.ti.com/lit/gpn/tps2553")
# TPS22950CDDCR SOT-23-6 (DDC), TI SLVSFJ2B: 1 ON, 2 VIN, 3 GND, 4 ILIM, 5 VOUT, 6 FLT (open drain, low on thermal shutdown or reverse block).
K.box_symbol("hwkit:TPS22950", "U", left=[(2, "VIN", "power_in"), (1, "ON", "input"), (4, "ILIM", "passive")], right=[(5, "VOUT", "power_out"), (6, "~{FLT}", "open_collector")],
             bottom=[(3, "GND", "power_in")], footprint=FP["sot236"], datasheet="https://www.ti.com/lit/gpn/tps22950")
# ARM 20-pin JTAG/SWD, SEGGER J-Link pinout (kb.segger.com/20-pin_J-Link_Connector): 1 VTref (in), 2 NC, 3 nTRST, 5 TDI, 7 TMS,
# 9 TCK, 11 RTCK, 13 TDO, 15 nRESET, 17 DBGRQ (NC), 19 5V-Supply (out), even 4-12 GND, 14/16/18/20 reserved (grounded here).
K.box_symbol("hwkit:ARM_JTAG_20_SEGGER", "J", left=[(3, "~{nTRST}", "output"), (5, "TDI", "output"), (7, "TMS/SWDIO", "bidirectional"), (9, "TCK/SWCLK", "output"),
             (11, "RTCK", "input"), (13, "TDO/SWO", "input"), (15, "~{nRESET}", "bidirectional"), (17, "DBGRQ", "passive")],
             top=[None, None, (1, "VTREF", "input"), (2, "NC", "no_connect"), (19, "5V", "power_out")], bottom=[((4, 6, 8, 10, 12, 14, 16, 18, 20), "GND", "power_in")], width=30.48,
             footprint="Connector_IDC:IDC-Header_2x10_P2.54mm_Horizontal", datasheet="https://kb.segger.com/20-pin_J-Link_Connector")
# TPD4E1U06DCKR SC-70-6, TI SLVSBQ9D: 1 D1+, 2 GND, 3 D2+, 4 D2-, 5 NC, 6 D1- (four independent clamped lines, no VCC pin).
K.box_symbol("hwkit:TPD4E1U06", "U", left=[(1, "IO1", "passive"), (6, "IO2", "passive"), (3, "IO3", "passive"), (4, "IO4", "passive")], right=[None, (5, "NC", "no_connect")],
             bottom=[(2, "GND", "power_in")], footprint=FP["sc70_6"], datasheet="https://www.ti.com/lit/gpn/tpd4e1u06")
# GD25Q16ETIGR SOP-8, GigaDevice rev 1.1: 1 CS#, 2 SO/IO1, 3 WP#/IO2, 4 VSS, 5 SI/IO0, 6 SCLK, 7 HOLD#/IO3, 8 VCC.
K.box_symbol("hwkit:GD25Q16E", "U", left=[(1, "~{CS}", "input"), (6, "SCLK", "input"), (5, "SI/IO0", "bidirectional"), (2, "SO/IO1", "bidirectional"),
                                          (3, "~{WP}/IO2", "bidirectional"), (7, "~{HOLD}/IO3", "bidirectional")],
             top=[(8, "VCC", "power_in")], bottom=[(4, "VSS", "power_in")], footprint=FP["soic8"], datasheet="https://www.gigadevice.com.cn/Public/Uploads/uploadfile/files/20230209/DS-00427-GD25Q16E-Rev1.4.pdf")
# SN6505B SOT-23-6, TI SLLSEP9I: 1 D1, 2 VCC, 3 D2, 4 GND, 5 EN, 6 CLK.
K.box_symbol("hwkit:SN6505B", "U", left=[(5, "EN", "input"), (6, "CLK", "input")], right=[(1, "D1", "open_collector"), (3, "D2", "open_collector")],
             top=[(2, "VCC", "power_in")], bottom=[(4, "GND", "power_in")], footprint=FP["sot236"], datasheet="https://www.ti.com/lit/ds/symlink/sn6505b.pdf")
# Wurth 750315371, 1:1.1 push-pull, centre-tapped both sides. Pin map INFERRED from the drawing labels (1-2-3 primary, 4-5-6 secondary): check before layout.
K.box_symbol("hwkit:XFMR_750315371", "T", left=[(1, "P1", "passive"), (3, "P3", "passive")], right=[(6, "S6", "passive"), (4, "S4", "passive")],
             top=[(2, "PCT", "passive")], bottom=[(5, "SCT", "passive")], footprint=FP["xfmr"],
             datasheet="https://www.we-online.com/components/products/datasheet/750315371.pdf")
# TRACO TEA 1-0505E, SIP-7 body with pins 1, 2, 4, 6 (TEA 1E datasheet rev 2024-09-25): 1 +Vin, 2 -Vin, 4 -Vout, 6 +Vout. 1 W, 5 V 200 mA, min load 20 mA.
K.box_symbol("hwkit:TEA1-0505E", "PS", left=[(1, "+VIN", "power_in"), (2, "-VIN", "power_in")], right=[(6, "+VOUT", "power_out"), (4, "-VOUT", "power_out")],
             footprint=FP["sip7"], datasheet="https://tracopower.com/tea1e-datasheet")

# UMH3N (ROHM, SOT-363): two NPN digital transistors with bias resistors. 1 E1, 2 B1, 6 C1, 3 C2, 4 E2, 5 B2 (KiCad's two-unit symbol drawn as one box).
K.box_symbol("hwkit:UMH3N", "Q", left=[(2, "B1", "input"), None, (5, "B2", "input")], right=[(6, "C1", "open_collector"), None, (3, "C2", "open_collector")],
             bottom=[(1, "E1", "passive"), (4, "E2", "passive")], footprint="Package_TO_SOT_SMD:SOT-363_SC-70-6", datasheet="https://fscdn.rohm.com/en/products/databook/datasheet/discrete/transistor/digital/umh3ntn-e.pdf")

# RP2040 and STM32G431RBT6 redrawn as one box each, pins grouped the way the sheet reads (supplies with their capacitors
# on the left, then clock, reset, USB, flash, SWD; GPIO on the right). Pin numbers copied from KiCad's own symbols.
def _mcu_box(lib_id, base, left, right, bottom, fp, ds):
    lib = {p["name"]: p for p in K.pins(K.libsym(base))}; num = lambda n: tuple(sorted({p["number"] for p in K.pins(K.libsym(base)) if p["name"] == n}, key=int))
    def row(e):
        if e is None: return None
        name, t = e; n = num(name); return (n if len(n) > 1 else n[0], name, t)
    K.box_symbol(lib_id, "U", left=[row(e) for e in left], right=[row(e) for e in right], bottom=[row(e) for e in bottom], width=30.48, footprint=fp, datasheet=ds)


P, I, B_, O = "power_in", "input", "bidirectional", "power_out"
_mcu_box("hwkit:RP2040", "MCU_RaspberryPi:RP2040",
         [("IOVDD", P), ("USB_VDD", P), ("ADC_AVDD", P), ("VREG_IN", P), None, ("VREG_VOUT", O), ("DVDD", P), None, ("XIN", I), ("XOUT", "output"), None,
          ("RUN", I), ("TESTEN", I), None, ("USB_DP", B_), ("USB_DM", B_), None, ("QSPI_SS", B_), ("QSPI_SCLK", "output"), ("QSPI_SD0", B_), ("QSPI_SD1", B_),
          ("QSPI_SD2", B_), ("QSPI_SD3", B_), None, ("SWCLK", I), ("SWD", B_)],
         [(f"GPIO{i}", B_) for i in range(26)] + [("GPIO26_ADC0", B_), ("GPIO27_ADC1", B_), ("GPIO28_ADC2", B_), ("GPIO29_ADC3", B_)],
         [("GND", P)], FP["qfn56"], "https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf")
_G4_USED = ["PB8", "PB9", "PB4", None, "PA15", "PA0", "PA1"]
_G4_ALL = [p["name"] for p in sorted(K.pins(K.libsym("MCU_ST_STM32G4:STM32G431RBTx")), key=lambda p: int(p["number"])) if p["name"][:2] in ("PA", "PB", "PC", "PD")]
_mcu_box("hwkit:STM32G431RBT6", "MCU_ST_STM32G4:STM32G431RBTx",
         [("VDD", P), ("VBAT", P), ("VDDA", P), ("VREF+", P), None, ("PF0", I), ("PF1", "output"), None, ("PG10", I), None, ("PA13", B_), ("PA14", B_), None,
          ("PA11", B_), ("PA12", B_)],
         [(n, B_) if n else None for n in _G4_USED] + [None] + [(n, B_) for n in sorted((n for n in _G4_ALL if n not in _G4_USED + ["PA11", "PA12", "PA13", "PA14"]),
                                                                                       key=lambda n: (n[:2], int(n[2:])))],
         [("VSS", P), None, None, ("VSSA", P)], FP["lqfp64"], "https://www.st.com/resource/en/datasheet/stm32g431rb.pdf")

LCSC = dict(adum="C284149", hub="C43665", rp="C2040", flash="C2904431", g431="C431633", tcan="C124014", ldo="C404027", load="C7587833", t1="C7843", t2="C15741",
            umh3n="C123008", tpd="C194628", usblc6="C7519", nup="C14486", usbc="C3025063", gh4="C189895", gh6="C133065", sn6505="C74518", tea="C5204793",
            schottky="C22624", limit="C55266")




# ---------------------------------------------------------------- drawing helpers (Henkel / Nguyen benchmark: almanac/04)
def tp(sh, net, at): return sh.part("TP", "Connector:TestPoint", net, FP["tp"], at=at, pins={"1": net})


def caps(sh, net, gnd, start, vals, step=4, dir=-1, first=3, tail=2, test=False, port=True):
    """Supply rail drawn as a horizontal line from `start` (a pin end or a point already on the rail) with the
    decoupling capacitors hanging from it as rungs, each to its own ground port, and the rail's power port at the far end."""
    x0, y = start.g if hasattr(start, "g") else start
    if test: tp(sh, net, (x0 + dir * 2, y)); first = max(first, 4)      # test point on the rail, its text clear of the port name
    xs = [x0 + dir * (first + step * i) for i in range(len(vals))]
    for xi, v in zip(xs, vals):
        sh.C(v, net, gnd, at=(xi, y), fp=FP["c0603"] if v in ("4.7u", "10u") or "V" in v else FP["c0402"])
    rail = net in RAILS and port
    end = (xs[-1] + dir * tail, y) if rail else (xs[-1], y)
    sh.wire(net, start, end)
    if rail: sh.power(net, end)
    return end


def bus(sh, pins, net, x):
    """Tie pins on one side of a part to a vertical bus at column x. Returns the bus's top and bottom points."""
    ys = sorted(p.g[1] for p in pins)
    for p in pins: sh.wire(net, p, (x, p.g[1]))
    if len(ys) > 1: sh.wire(net, (x, ys[0]), (x, ys[-1]))
    return (x, ys[0]), (x, ys[-1])


def up(sh, pin, n, net=None):
    """Short riser from a top pin; returns its end."""
    e = (pin.g[0], pin.g[1] - n); sh.wire(net or pin.net, pin, e); return e


def down(sh, pin, n, net=None):
    e = (pin.g[0], pin.g[1] + n); sh.wire(net or pin.net, pin, e); return e


def led(sh, net, at, colour, gnd="GND_T", r="1k"):
    """Active-high LED drawn as a vertical rung: label - R - LED - ground."""
    rr = sh.R(r, net, net + "_A", at=at)
    sh.two("D", "Device:LED", colour, gnd, net + "_A", at=rr[2].go(0, 3), dir="up", fp=FP["led"])
    return rr


def ground_pair(sh, a, b, net, drop=1):
    """Two neighbouring ground pins joined under the part with one ground port (two names would collide)."""
    ya = max(a.g[1], b.g[1]) + drop; sh.wire(net, a, (a.g[0], ya), (b.g[0], ya), b); mid = ((a.g[0] + b.g[0]) / 2, ya)
    sh.power(net, mid); return mid


def tie(sh, pins, net, x, to):
    """Pins of one rail on one side of a part: bus at column x, then a wire to `to` where the rail's port sits."""
    top, bot = bus(sh, pins, net, x); gnd = "GND" in net; s = bot if gnd else top
    if s != tuple(to): sh.wire(net, s, (to[0], s[1]), to) if s[1] != to[1] else sh.wire(net, s, to)
    sh.power(net, to); return to


# ---------------------------------------------------------------- [2] USB input and isolator (A4)
def usb_iso(sh):
    sh.frame(0, 0, 40, 46, "USB-C input and ESD")
    J = sh.part("J", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", FP["usbc"], at=(8, 22), LCSC=LCSC["usbc"], MPN="GCT USB4105-GF-A-060",
                pins={"VBUS": "VBUS", "GND": "GND", "CC1": "USB_CC1", "CC2": "USB_CC2", "D+": "USB_D_P", "D-": "USB_D_N", "SBU1": NC, "SBU2": NC, "SHIELD": "USB_SHIELD"})
    sh.wire("VBUS", J["A4"], (16, 16), (16, 7)); caps(sh, "VBUS", "GND", (16, 7), ["1u"], dir=1, first=4, tail=7); sh.flag("VBUS", (18, 7))
    sh.wire("USB_CC1", J["A5"], (18, 18), (18, 12), (21, 12)); r = sh.R("5.1k", "USB_CC1", "GND", at=(21, 12), dir="right"); sh.wire("GND", r[2], (25, 12), (25, 13)); sh.power("GND", (25, 13))
    sh.wire("USB_CC2", J["B5"], (19, 19), (19, 15), (21, 15)); r = sh.R("5.1k", "USB_CC2", "GND", at=(21, 15), dir="right"); sh.wire("GND", r[2], (25, 15), (25, 16)); sh.power("GND", (25, 16))
    sh.wire("USB_D_N", J["B7"], (15, 22), (15, 21)); sh.wire("USB_D_N", J["A7"], (15, 21), (36, 21))
    sh.wire("USB_D_P", J["A6"], (16, 23), (16, 29), (36, 29)); sh.wire("USB_D_P", J["B6"], (16, 24))
    E = sh.part("U", "hwkit:USBLC6-2SC6", "USBLC6", FP["sot236"], at=(28, 25), LCSC=LCSC["usblc6"], MPN="USBLC6-2SC6", _text=(15.0, -4.5),
                pins={"1": "USB_D_N", "6": "USB_D_N", "3": "USB_D_P", "4": "USB_D_P", "VBUS": "VBUS", "GND": "GND"})
    sh.label("USB_D_N", (36, 21), dir="left"); sh.label("USB_D_P", (36, 29), dir="left")
    s1 = J["S1"]; sh.wire("USB_SHIELD", s1, (5, 32), (11, 32))
    sh.R("1M", "USB_SHIELD", "GND", at=(5, 32)); sh.C("4.7n", "USB_SHIELD", "GND", at=(11, 32), fp=FP["c0603"])
    tp(sh, "VBUS", (22, 7))
    sh.note("DESIGN", "CC1/CC2 5.1k to GND: USB-C sink, 5 V and 500 mA only. VBUS total on the laptop side: 1 uF here + 100 nF + 4.7 uF + 100 nF at the SN6505B, under the USB 10 uF limit.", (2, 39), w=36)

    sh.frame(44, 0, 104, 46, "Full-speed USB isolator (ADuM3160, rated 2.5 kV rms)")
    U = sh.part("U", "hwkit:ADuM3160", "ADuM3160", FP["soic16w"], at=(74, 24), LCSC=LCSC["adum"], MPN="ADUM3160BRWZ-RL", _text=(0, -14.2),
                pins={"UD+": "ISO_UD_P", "UD-": "ISO_UD_N", "PDEN": "ISO_VDD1", "SPU": "ISO_VDD1", "VDD1": "ISO_VDD1", "VBUS1": "VBUS", "GND1": "GND",
                      "DD+": "ISO_DD_P", "DD-": "ISO_DD_N", "PIN": "ISO_VDD2", "SPD": "ISO_VDD2", "VDD2": "ISO_VDD2", "VBUS2": "+5V_T", "GND2": "GND_T"})
    sh.label("USB_D_P", (48, 21), dir="left"); sh.R("24 1%", "USB_D_P", "ISO_UD_P", at=(54, 21), dir="right"); sh.wire("USB_D_P", (48, 21), (54, 21))
    sh.wire("ISO_UD_P", (57, 21), U["UD+"])
    sh.label("USB_D_N", (48, 26), dir="left"); sh.R("24 1%", "USB_D_N", "ISO_UD_N", at=(54, 26), dir="right"); sh.wire("USB_D_N", (48, 26), (54, 26))
    sh.wire("ISO_UD_N", (57, 26), (62, 26), (62, 22), U["UD-"])
    a, b = bus(sh, [U["PDEN"], U["SPU"], U["VDD1"]], "ISO_VDD1", 65); sh.wire("ISO_VDD1", b, (65, 31)); caps(sh, "ISO_VDD1", "GND", (65, 31), ["100n"], dir=-1, first=2)
    caps(sh, "VBUS", "GND", up(sh, U["VBUS1"], 6), ["100n"], dir=-1, first=5)
    caps(sh, "+5V_T", "GND_T", up(sh, U["VBUS2"], 6), ["100n", "1u"], dir=1, first=3, tail=8)
    a, b = bus(sh, [U["PIN"], U["SPD"], U["VDD2"]], "ISO_VDD2", 83); sh.wire("ISO_VDD2", b, (83, 31)); caps(sh, "ISO_VDD2", "GND_T", (83, 31), ["100n"], dir=1, first=2)
    sh.R("24 1%", "ISO_DD_P", "HUB_UP_P", at=(88, 21), dir="right"); sh.wire("ISO_DD_P", U["DD+"], (88, 21))
    sh.R("24 1%", "ISO_DD_N", "HUB_UP_N", at=(88, 26), dir="right"); sh.wire("ISO_DD_N", U["DD-"], (86, 22), (86, 26), (88, 26))
    sh.port("HUB_UP_P", (91, 21), "bidirectional", stub=2, dir="right"); sh.port("HUB_UP_N", (91, 26), "bidirectional", stub=2, dir="right")
    tp(sh, "+5V_T", (86, 13))
    sh.note("DESIGN", "SPU and SPD high: full speed (12 Mb/s) on both sides. 24 ohm 1 % in series on both sides (ADI). VBUS2 is the tool's isolated 5 V.", (48, 37), w=52)


# ---------------------------------------------------------------- [3] USB hub (A4)
K.crystal_gnd_bottom()


def xtal(sh, val, n1, n3, at, **kw):
    return sh.part("Y", "hwkit:Crystal_GND24_B", val, FP["xtal_abm8"], at=at, pins={"1": n1, "3": n3, "2": "GND_T", "4": "GND_T"}, **kw)


def hub(sh):
    sh.frame(0, 0, 78, 52, "Bus-powered USB 2.0 hub, 2 ports (TUSB2036)")
    H = sh.part("U", "Interface_USB:TUSB2036", "TUSB2036", FP["lqfp32"], at=(50, 26), LCSC=LCSC["hub"], MPN="TUSB2036VFR", _text=(14.0, -39.6),
                pins={"DP0": "HUB_DP0", "DM0": "HUB_DM0", "VCC": "+3V3_T", "GND": "GND_T", "~{RESET}": "HUB_RST_B", "EECLK": NC, "EEDATA/~{GANGED}": "+3V3_T",
                      "~{BUSPWR}": "GND_T", "~{OCPROT}/~{PWRSW}": "+3V3_T", "NPINT0": "+3V3_T", "NPINT1": "+3V3_T", "~{NP3}": "+3V3_T", "~{EXTMEM}": "+3V3_T",
                      "DP0PUR": "HUB_DP0PUR", "XTAL1/CLK48": "HUB_X1", "XTAL2": "HUB_X2", "MODE": "GND_T", "SUSPND": NC,
                      "~{PWRON1}": NC, "~{PWRON2}": NC, "~{PWRON3}": NC, "~{OVRCUR1}": "+3V3_T", "~{OVRCUR2}": "+3V3_T", "~{OVRCUR3}": "+3V3_T",
                      "DP1": "HUB_DP1", "DM1": "HUB_DM1", "DP2": "HUB_DP2", "DM2": "HUB_DM2", "DP3": NC, "DM3": NC})
    pn = lambda n: next(p for p in H.pins if p.number == n)
    e1 = up(sh, pn("3"), 3); e2 = up(sh, pn("25"), 3); sh.wire("+3V3_T", e1, e2); caps(sh, "+3V3_T", "GND_T", e1, ["100n", "100n", "4.7u"], dir=-1, first=5)
    ground_pair(sh, pn("7"), pn("28"), "GND_T")
    # upstream port: series resistors, 1.5k pull-up through DP0PUR, power-on reset
    sh.port("HUB_UP_P", (6, 19), "bidirectional", stub=0, dir="left"); sh.port("HUB_UP_N", (6, 23), "bidirectional", stub=0, dir="left")
    sh.wire("HUB_UP_P", (6, 19), (12, 19)); sh.R("27", "HUB_UP_P", "HUB_DP0", at=(12, 19), dir="right"); sh.wire("HUB_DP0", (15, 19), H["DP0"])
    sh.wire("HUB_UP_N", (6, 23), (12, 23)); sh.R("27", "HUB_UP_N", "HUB_DM0", at=(12, 23), dir="right"); sh.wire("HUB_DM0", (15, 23), (18, 23), (18, 20), H["DM0"])
    sh.R("1.5k", "HUB_DP0PUR", "HUB_DP0", at=(34, 16), dir="down", _text=(-4.5, -1.0)); sh.wire("HUB_DP0PUR", H["DP0PUR"], (38, 17), (38, 16), (34, 16))
    sh.R("10k", "+3V3_T", "HUB_RST_B", at=(28, 11), dir="down"); sh.C("1u", "HUB_RST_B", "GND_T", at=(24, 14), dir="down")
    sh.wire("HUB_RST_B", H["~{RESET}"], (24, 14))
    # configuration straps
    yb = H["~{BUSPWR}"].g[1]; sh.wire("GND_T", H["~{BUSPWR}"], (34, yb), (34, yb + 1)); sh.power("GND_T", (34, yb + 1))
    bus(sh, [H["~{OCPROT}/~{PWRSW}"], H["~{NP3}"], H["NPINT0"], H["NPINT1"], H["EEDATA/~{GANGED}"], H["~{EXTMEM}"]], "+3V3_T", 38)   # one strap bus, fed from the left below BUSPWR
    sh.wire("+3V3_T", (38, 30), (35, 30), (35, 28)); sh.power("+3V3_T", (35, 28))
    sh.wire("GND_T", H["MODE"], (35, 36), (35, 34), (32, 34), (32, 35)); sh.power("GND_T", (32, 35))
    # 6 MHz crystal, 1.5k drive resistor on XTAL2 (TI)
    Y = sh.two("Y", "Device:Crystal", "6MHz 20pF", "HUB_X1", "HUB_X2R", (22, 43), "right", FP["xtal_hc49"], _text=(1.9, -6.0))   # no 6 MHz crystal in 3225
    sh.wire("HUB_X1", H["XTAL1/CLK48"], (20, 37), (20, 43), Y["1"])
    sh.R("1.5k", "HUB_X2", "HUB_X2R", at=(30, 39), dir="down"); sh.wire("HUB_X2", H["XTAL2"], (30, 38), (30, 39))
    sh.wire("HUB_X2R", (30, 42), (30, 43), Y["2"])
    sh.C("27p", "HUB_X1", "GND_T", at=(20, 43), dir="down", _text=(-4.5, -1.0)); sh.C("27p", "HUB_X2R", "GND_T", at=(28, 43), dir="down")
    # downstream ports: 27 ohm series, pairs spread so no text touches a line
    tie(sh, [H["~{OVRCUR1}"], H["~{OVRCUR2}"], H["~{OVRCUR3}"]], "+3V3_T", 62, (62, 30))
    for p, n, port, y, jog in (("DP1", "HUB_DP1", "DBG_USB_P", 15, 62), ("DM1", "HUB_DM1", "DBG_USB_N", 19, None),
                               ("DP2", "HUB_DP2", "CAN_USB_P", 22, None), ("DM2", "HUB_DM2", "CAN_USB_N", 26, 62)):
        sh.wire(n, H[p], (jog, H[p].g[1]), (jog, y), (67, y)) if jog else sh.wire(n, H[p], (67, y))
        sh.label(n, (jog or 61, y), stub=0, dir="left")
        sh.R("27", n, port, at=(67, y), dir="right"); sh.port(port, (70, y), "bidirectional", stub=1, dir="right")

    sh.frame(82, 0, 106, 26, "Downstream pull-downs")
    for i, n in enumerate(("HUB_DP1", "HUB_DM1", "HUB_DP2", "HUB_DM2")):
        x, y = 93 + 10 * (i % 2), 6 + 9 * (i // 2); sh.R("15k", n, "GND_T", at=(x, y), dir="down"); sh.wire(n, (x, y), (x - 8, y)); sh.label(n, (x - 8, y), stub=0, dir="left")
    y = sh.note("DESIGN", "Straps: bus-powered (BUSPWR low: all power comes from host VBUS through the isolator), no overcurrent reporting (OCPROT high; both ports are on-board MCUs), 2 ports (NP3 high), NPINT = 11 (both ports permanently attached), no EEPROM (EXTMEM high).", (82, 29), w=24)
    sh.note("VERIFY", "EEDATA/GANGED level and the 6 MHz crystal part (TI application figure).", (82, y + 2), w=24)


# ---------------------------------------------------------------- [4] Isolated supplies (A4)
def supplies(sh):
    sh.frame(0, 0, 66, 25, "Tool supply: isolated 5 V push-pull (SN6505B)")
    U = sh.part("U", "hwkit:SN6505B", "SN6505B", FP["sot236"], at=(16, 14), LCSC=LCSC["sn6505"], MPN="SN6505BDBVR", _text=(-6.35, -10.0),
                pins={"VCC": "VBUS", "EN": "VBUS", "CLK": "GND", "GND": "GND", "D1": "PP_A", "D2": "PP_B"})
    T = sh.part("T", "hwkit:XFMR_750315371", "750315371", FP["xfmr"], at=(32, 14), MPN="Wurth 750315371", _text=(-6.35, -10.0),
                pins={"P1": "PP_A", "PCT": "VBUS", "P3": "PP_B", "S6": "SEC_A", "SCT": "GND_T", "S4": "SEC_B"})
    sh.wire("VBUS", U["EN"], (10, 13), (10, 5)); sh.power("VBUS", (10, 5))
    sh.wire("VBUS", (10, 7), (32, 7), T["PCT"]); sh.wire("VBUS", U["VCC"], (16, 7))
    sh.C("4.7u", "VBUS", "GND", at=(20, 7), fp=FP["c0603"]); sh.C("100n", "VBUS", "GND", at=(24, 7))
    sh.wire("GND", U["CLK"], (8, 14), (8, 15)); sh.power("GND", (8, 15))
    sh.wire("PP_A", U["D1"], T["P1"]); sh.wire("PP_B", U["D2"], T["P3"])
    sh.wire("SEC_A", T["S6"], (38, 13), (38, 9), (40, 9)); sh.wire("SEC_B", T["S4"], (39, 14), (39, 17), (40, 17))
    sh.two("D", "Device:D_Schottky", "B5819WS", "+5V_T", "SEC_A", at=(43, 9), dir="left", fp=FP["sod323"], LCSC=LCSC["schottky"])
    sh.two("D", "Device:D_Schottky", "B5819WS", "+5V_T", "SEC_B", at=(43, 17), dir="left", fp=FP["sod323"], LCSC=LCSC["schottky"])
    sh.wire("+5V_T", (43, 9), (46, 9)); sh.wire("+5V_T", (43, 17), (46, 17), (46, 9))
    caps(sh, "+5V_T", "GND_T", (46, 9), ["10u", "100n"], dir=1, tail=5, test=True)
    sh.note("VERIFY", "Transformer pin map inferred from the Wurth drawing labels.", (2, 19), w=30)
    sh.note("DESIGN", "TI SN6505B table: 750315371 for 5 V to 5 V, 1 A.", (34, 19), w=30)

    sh.frame(70, 0, 106, 25, "Tool 3.3 V (TLV75533)")
    L = sh.part("U", "Regulator_Linear:TLV75533PDBV", "TLV75533", FP["sot235"], at=(88, 12), LCSC=LCSC["ldo"], MPN="TLV75533PDBVR", _text=(0, -8.0),
                pins={"IN": "+5V_T", "EN": "+5V_T", "GND": "GND_T", "OUT": "+3V3_T", "NC": NC})
    a, b = bus(sh, [L["IN"], L["EN"]], "+5V_T", 83); sh.wire("+5V_T", a, (83, 7)); caps(sh, "+5V_T", "GND_T", (83, 7), ["1u"], dir=-1, first=6, tail=3)
    caps(sh, "+3V3_T", "GND_T", L["OUT"], ["1u"], dir=1, tail=3, test=True)
    sh.note("DESIGN", "Hub, RP2040, STM32G431, translator A sides: about 100 mA.", (72, 19), w=32)

    sh.frame(0, 27, 66, 52, "Target supply: isolated 5 V module, optional (TEA 1-0505E)")
    M = sh.part("PS", "hwkit:TEA1-0505E", "TEA 1-0505E", FP["sip7"], at=(18, 38), LCSC=LCSC["tea"], MPN="TRACO TEA 1-0505E", _text=(0, -9.5),
                pins={"+VIN": "VBUS", "-VIN": "GND", "+VOUT": "+5V_TGT_RAW", "-VOUT": "GND_T"})
    sh.wire("VBUS", M["+VIN"], (8, 37), (8, 35)); sh.power("VBUS", (8, 35))
    sh.wire("GND", M["-VIN"], (10, 38), (10, 39)); sh.power("GND", (10, 39))
    sh.wire("GND_T", M["-VOUT"], (26, 38), (26, 39)); sh.power("GND_T", (26, 39))
    sh.wire("+5V_TGT_RAW", M["+VOUT"], (28, 37)); caps(sh, "+5V_TGT_RAW", "GND_T", (28, 37), ["4.7u"], dir=1, test=True, port=False)
    sh.R("240", "+5V_TGT_RAW", "GND_T", at=(36, 37), fp=FP["r1206"]); sh.wire("+5V_TGT_RAW", (32, 37), (40, 37)); sh.power("+5V_TGT_RAW", (40, 37))
    sh.note("DESIGN", "Hand-soldered from DigiKey, leave off for a probe-only build. 1 W, 200 mA. TRACO: minimum load 10 % of Iout (20 mA): 240 ohm 1206 gives 20.8 mA, 104 mW.", (2, 45), w=36)
    sh.note("VERIFY", "Unregulated: measure +5V_TGT_RAW at 20 and 120 mA vs TPS2553 VIN 6.5 V max. TEA input C counts to the USB 10 uF.", (40, 45), w=24)

    sh.frame(70, 27, 106, 52, "Target 3.3 V (TLV75533)")
    L2 = sh.part("U", "Regulator_Linear:TLV75533PDBV", "TLV75533", FP["sot235"], at=(88, 39), LCSC=LCSC["ldo"], MPN="TLV75533PDBVR", _text=(0, -8.0),
                 pins={"IN": "+5V_TGT", "EN": "+5V_TGT", "GND": "GND_T", "OUT": "+3V3_TGT", "NC": NC})
    a, b = bus(sh, [L2["IN"], L2["EN"]], "+5V_TGT", 83); sh.wire("+5V_TGT", a, (83, 34)); caps(sh, "+5V_TGT", "GND_T", (83, 34), ["1u"], dir=-1, first=6, tail=3)
    caps(sh, "+3V3_TGT", "GND_T", L2["OUT"], ["1u"], dir=1, tail=3, test=True)
    sh.note("DESIGN", "Fed after the 100 mA limiter; feeds the switched +3V3_OUT.", (72, 45), w=32)


# ---------------------------------------------------------------- [5] Powered output (A4)
def power_out(sh):
    sh.frame(0, 0, 50, 30, "Target budget: 100 mA for both outputs (TPS2553)")
    U = sh.part("U", "hwkit:TPS2553", "TPS2553", FP["sot236"], at=(26, 13), LCSC=LCSC["limit"], MPN="TPS2553DBVR", _text=(0, -10.0),
                pins={"IN": "+5V_TGT_RAW", "EN": "+5V_TGT_RAW", "ILIM": "ILIM0", "GND": "GND_T", "OUT": "+5V_TGT", "~{FAULT}": NC})
    sh.wire("+5V_TGT_RAW", U["IN"], (20, 12), (20, 7)); caps(sh, "+5V_TGT_RAW", "GND_T", (20, 7), ["1u"], dir=-1, first=4, tail=4)
    sh.wire("+5V_TGT_RAW", U["EN"], (17, 13), (17, 7))
    sh.R("210k 1%", "ILIM0", "GND_T", at=(19, 14), dir="down"); sh.wire("ILIM0", U["ILIM"], (19, 14))
    sh.wire("+5V_TGT", U["OUT"], (33, 12), (33, 7)); caps(sh, "+5V_TGT", "GND_T", (33, 7), ["1u"], dir=1, tail=4)
    sh.note("VERIFY", "210k: 110 / 130 / 150 mA min / typ / max (TPS2553 datasheet table), so 100 mA is always available. At the 150 mA corner the USB draw nears 500 mA: check the budget. DigiKey restock 14 Dec 2026.", (2, 21), w=46)

    sh.frame(0, 34, 50, 62, "Power-out request switch and LED")
    S = sh.part("SW", "Switch:SW_SPDT", "POWER OUT", FP["slide"], at=(12, 44), MPN="C&K JS102011SAQN", pins={"A": "+3V3_T", "B": "PWR_REQ", "C": "GND_T"})
    sh.wire("+3V3_T", S["A"], (16, 43), (16, 41)); sh.power("+3V3_T", (16, 41))
    sh.wire("GND_T", S["C"], (16, 45), (16, 46)); sh.power("GND_T", (16, 46))
    sh.port("PWR_REQ", S["B"], "output", stub=5)
    led(sh, "PWR_EN", (38, 40), "green")
    sh.note("DESIGN", "The switch only asks. The RP2040 drives PWR_EN when VTREF reads under 0.3 V; the LED shows PWR_EN.", (2, 54), w=46)

    sh.frame(54, 0, 128, 62, "Output switches, reverse blocking (TPS22950C)")
    for i, (vin, vout, flt) in enumerate((("+3V3_TGT", "+3V3_OUT", "PWR_FLT3_B"), ("+5V_TGT", "+5V_OUT", "PWR_FLT5_B"))):
        y = 13 + 19 * i
        U = sh.part("U", "hwkit:TPS22950", "TPS22950C", FP["sot236"], at=(88, y), LCSC=LCSC["load"], MPN="TPS22950CDDCR", _text=(0, -10.0),
                    pins={"VIN": vin, "ON": "PWR_EN", "ILIM": f"ILIM{i + 1}", "GND": "GND_T", "VOUT": vout, "~{FLT}": flt})
        sh.wire(vin, U["VIN"], (82, y - 1), (82, y - 6)); caps(sh, vin, "GND_T", (82, y - 6), ["1u"], dir=-1, first=4, tail=4)
        sh.label("PWR_EN", U["ON"])
        sh.R("2.21k 1%", f"ILIM{i + 1}", "GND_T", at=(81, y + 1), dir="down"); sh.wire(f"ILIM{i + 1}", U["ILIM"], (81, y + 1))
        sh.wire(vout, U["VOUT"], (95, y - 1), (95, y - 6)); caps(sh, vout, "GND_T", (95, y - 6), ["1u"], dir=1, tail=4, test=True)
        sh.R("100k", "+3V3_T", flt, at=(110, y - 3), dir="down"); sh.wire(flt, U["~{FLT}"], (114, y)); tp(sh, flt, (114, y))
    sh.port("PWR_EN", (58, 46), "input", stub=0, dir="left"); sh.wire("PWR_EN", (58, 46), (64, 46))
    sh.R("100k", "PWR_EN", "GND_T", at=(64, 46), dir="down")
    sh.note("DESIGN", "PWR_EN pulled low: off while the RP2040 boots. 0.5 A here is a short-circuit limit only; the 100 mA limiter is the budget. Reverse blocking: a target above 3.3 V cannot back-feed.", (56, 55), w=70)

    sh.frame(0, 66, 128, 79, "USB current budget from VBUS (estimate from datasheet typicals, measure at bring-up)")
    y = sh.note("DESIGN", "Idle, target power off: ADuM3160 side 1 ~5 mA; SN6505 tool supply ~150 mA (3V3_T ~100 mA through the LDO plus CAN recessive, at ~80 %); TEA with R401 ~40 mA. Total ~200 mA, also before enumeration: USB allows 100 mA unconfigured, hosts tolerate it as with most probes.", (2, 68), w=124)
    sh.note("DESIGN", "Full: + 100 mA target load at 5 V through the TEA (~130 mA more at ~78 %), + CAN dominant ~60 mA on 5V_T (~75 mA more). Worst ~400 mA; at the 150 mA limiter corner ~470 mA. Inside 500 mA, little margin: measure before raising the budget.", (2, y + 1), w=124)


# ---------------------------------------------------------------- [6] Debug MCU (A3)
DBG = {"GPIO0": "DBG_NTRST", "GPIO1": "DBG_RST_B", "GPIO2": "PWR_EN", "GPIO4": "DBG_TX", "GPIO5": "DBG_RX", "GPIO9": "DBG_RTS", "GPIO10": "DBG_DTR", "GPIO11": "PWR_REQ",
       "GPIO12": "DBG_SWDIOEN", "GPIO13": "DBG_SWCLK", "GPIO14": "DBG_SWDO", "GPIO15": "DBG_SWDI", "GPIO16": "DBG_TDI", "GPIO17": "DBG_SWO",
       "GPIO18": "LED_USB", "GPIO19": "LED_DAP", "GPIO20": "LED_RUN", "GPIO21": "LED_RX", "GPIO22": "LED_TX", "GPIO26_ADC0": "VTREF_SENSE"}
SHAPE = {"DBG_RX": "input", "DBG_SWDI": "bidirectional", "DBG_SWO": "input", "PWR_REQ": "input", "VTREF_SENSE": "input"}


def debug_mcu(sh):
    sh.frame(14, 0, 86, 67, "Debug MCU: RP2040, debugprobe fork (JTAG + SWO)")
    pins = {"IOVDD": "+3V3_T", "USB_VDD": "+3V3_T", "ADC_AVDD": "+3V3_T", "VREG_IN": "+3V3_T", "VREG_VOUT": "+1V1_T", "DVDD": "+1V1_T", "GND": "GND_T",
            "TESTEN": "GND_T", "XIN": "RP_XIN", "XOUT": "RP_XOUT", "RUN": "RP_RUN", "SWCLK": "RP_SWCLK", "SWD": "RP_SWDIO", "USB_DM": "RP_USB_N", "USB_DP": "RP_USB_P",
            "QSPI_SS": "QSPI_SS", "QSPI_SCLK": "QSPI_SCLK", "QSPI_SD0": "QSPI_SD0", "QSPI_SD1": "QSPI_SD1", "QSPI_SD2": "QSPI_SD2", "QSPI_SD3": "QSPI_SD3"}
    for p in K.pins(K.libsym("MCU_RaspberryPi:RP2040")):
        if p["name"].startswith("GPIO"): pins[p["name"]] = DBG.get(p["name"], NC)
    U = sh.part("U", "hwkit:RP2040", "RP2040", FP["qfn56"], at=(62, 40), LCSC=LCSC["rp"], MPN="RP2040", _text=(0, -43.5), pins=pins)
    t, b = bus(sh, [U["IOVDD"], U["USB_VDD"], U["ADC_AVDD"], U["VREG_IN"]], "+3V3_T", 53); sh.wire("+3V3_T", t, (53, 6))
    caps(sh, "+3V3_T", "GND_T", (53, 6), ["100n"] * 7 + ["4.7u"], dir=-1, first=5, tail=3)
    t, b = bus(sh, [U["VREG_VOUT"], U["DVDD"]], "+1V1_T", 53); sh.wire("+1V1_T", t, (51, t[1]), (51, 13))
    caps(sh, "+1V1_T", "GND_T", (51, 13), ["100n", "100n", "1u"], dir=-1, first=5, tail=3)
    sh.wire("GND_T", U["TESTEN"], (49, U["TESTEN"].g[1])); sh.power("GND_T", (49, U["TESTEN"].g[1]))
    for p in U.pins:
        if p.out == (1, 0) and p.net in DBG.values() and not p.net.startswith("LED"):
            sh.port(p.net, p, SHAPE.get(p.net, "output"), stub=6)
    sh.note("DESIGN", "debugprobe board file: PROBE_IO_OEN, PROBE_PIN_OFFSET 12 (GP12 SWDIOEN, GP13 SWCLK/TCK, GP14 SWDO drives TMS/SWDIO through the LVC1T45 (DIR high), GP15 SWDI reads it back); GP16 TDI, GP17 TDO/SWO, GP0 nTRST, GP1 nRESET; UART1 GP4/GP5; RTS GP9, DTR GP10; GP11 power request in, GP2 power enable out (only with VTREF < 0.3 V); GP26 VTREF sense; GP18-22 LEDs.", (16, 59), w=68)

    sh.frame(90, 0, 150, 16, "12 MHz crystal")
    Y = xtal(sh, "12MHz", "RP_XIN", "RP_XOUT_R", (118, 8))
    sh.label("RP_XIN", (100, 5), stub=0, dir="left"); sh.wire("RP_XIN", (100, 5), (114, 5), (114, 8), Y["1"])
    sh.C("15p", "RP_XIN", "GND_T", at=(114, 8), dir="down", _text=(-4.5, -1.0))
    sh.R("1k", "RP_XOUT", "RP_XOUT_R", at=(130, 5), dir="left"); sh.wire("RP_XOUT", (130, 5), (140, 5)); sh.label("RP_XOUT", (140, 5), stub=0, dir="right")
    sh.wire("RP_XOUT_R", (127, 5), (122, 5), (122, 8), Y["3"]); sh.C("15p", "RP_XOUT_R", "GND_T", at=(122, 8), dir="down")

    sh.frame(90, 20, 150, 44, "QSPI flash 16 Mbit (GD25Q16E)")
    F = sh.part("U", "hwkit:GD25Q16E", "GD25Q16E", FP["soic8"], at=(114, 32), LCSC=LCSC["flash"], MPN="GD25Q16ETIGR", _text=(-8.9, -13.5),
                pins={"~{CS}": "QSPI_SS", "SCLK": "QSPI_SCLK", "SI/IO0": "QSPI_SD0", "SO/IO1": "QSPI_SD1", "~{WP}/IO2": "QSPI_SD2", "~{HOLD}/IO3": "QSPI_SD3",
                      "VCC": "+3V3_T", "VSS": "GND_T"})
    caps(sh, "+3V3_T", "GND_T", up(sh, F["VCC"], 3), ["100n"], dir=1, first=4, tail=4)
    sh.note("VERIFY", "GD25Q16E ships with QE = 0: boot2 must set it (write status 01h + 2 bytes).", (124, 32), w=24)

    sh.frame(90, 48, 120, 67, "BOOTSEL")
    sh.label("QSPI_SS", (93, 55), stub=0, dir="left"); sh.wire("QSPI_SS", (93, 55), (106, 55))
    sh.R("10k", "+3V3_T", "QSPI_SS", at=(103, 52), dir="down")
    sh.R("1k", "QSPI_SS", "BOOTSEL", at=(106, 55), dir="right")
    sh.part("SW", "Switch:SW_Push", "BOOTSEL", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", at=(113, 55), MPN="XKB TS-1187A-B-A-B", LCSC="C318884",
            pins={"1": "BOOTSEL", "2": "GND_T"})
    sh.wire("GND_T", (115, 55), (117, 55), (117, 56)); sh.power("GND_T", (117, 56))
    sh.note("DESIGN", "Hold at plug-in: USB boot ROM (UF2).", (92, 60), w=26)

    sh.frame(124, 48, 150, 67, "Reset and SWD")
    sh.label("RP_RUN", (127, 53), stub=0, dir="left"); sh.wire("RP_RUN", (127, 53), (144, 53))
    sh.R("10k", "+3V3_T", "RP_RUN", at=(140, 50), dir="down"); sh.C("100n", "RP_RUN", "GND_T", at=(144, 53), dir="down")
    tp(sh, "RP_RUN", (136, 53))
    for i, n in enumerate(("RP_SWCLK", "RP_SWDIO")):
        y = 58 + 4 * i; sh.label(n, (127, y), stub=0, dir="left"); sh.wire(n, (127, y), (138, y)); tp(sh, n, (138, y))

    sh.frame(14, 71, 52, 87, "USB to hub port 1")
    for i, (a, b) in enumerate((("RP_USB_P", "DBG_USB_P"), ("RP_USB_N", "DBG_USB_N"))):
        y = 75 + 5 * i; sh.label(a, (17, y), stub=0, dir="left"); sh.wire(a, (17, y), (28, y)); sh.R("27", a, b, at=(28, y), dir="right")
        sh.port(b, (31, y), "bidirectional", stub=3, dir="right")

    sh.frame(56, 71, 150, 87, "Status LEDs (debugprobe)")
    for i, (net, col) in enumerate((("LED_USB", "green"), ("LED_DAP", "blue"), ("LED_RUN", "yellow-green"), ("LED_RX", "green"), ("LED_TX", "red"))):
        x = 70 + 17 * i; led(sh, net, (x, 74), col); sh.wire(net, (x, 74), (x - 9, 74)); sh.label(net, (x - 9, 74), stub=0, dir="left")


# ---------------------------------------------------------------- [7] Target interface (A3)
def translator(sh, lib, val, at, pins, mpn, lcsc):
    pins.update({"VCCA": "+3V3_T", "VCCB": "VTREF", "GND": "GND_T"})
    U = sh.part("U", lib, val, FP["vssop8"] if "2T45" in val else FP["sot236"], at=at, LCSC=lcsc, MPN=mpn, _text=(8.9, 12.0 if "2T45" in val else 9.5), pins=pins)
    caps(sh, "+3V3_T", "GND_T", up(sh, U["VCCA"], 3), ["100n"], dir=-1, first=4, tail=3)
    caps(sh, "VTREF", "GND_T", up(sh, U["VCCB"], 5), ["100n"], dir=1, first=4, tail=3)
    return U


def target_if(sh):
    sh.frame(14, 0, 64, 83, "Level translators: 3.3 V tool side, VTREF (target) side")
    x = 40
    U1 = translator(sh, "Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45", (x, 14), {"A1": "DBG_SWCLK", "A2": "DBG_TX", "B1": "T_SWCLK_B", "B2": "T_TX_B", "DIR": "+3V3_T"}, "SN74LVC2T45DCUR", LCSC["t2"])
    sh.wire("+3V3_T", U1["DIR"], (34, 17)); sh.power("+3V3_T", (34, 17))
    U2 = translator(sh, "Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45", (x, 32), {"A1": "DBG_RX", "A2": "DBG_SWO", "B1": "T_RX_B", "B2": "T_SWO_B", "DIR": "GND_T"}, "SN74LVC2T45DCUR", LCSC["t2"])
    sh.wire("GND_T", U2["DIR"], (34, 35), (34, 36)); sh.power("GND_T", (34, 36))
    U3 = translator(sh, "Logic_LevelTranslator:SN74LVC1T45DBV", "SN74LVC1T45", (x, 50), {"A": "DBG_SWDI", "B": "T_SWDIO_B", "DIR": "DBG_SWDIOEN"}, "SN74LVC1T45DBVR", LCSC["t1"])
    U4 = translator(sh, "Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45", (x, 68), {"A1": "DBG_TDI", "A2": "DBG_NTRST", "B1": "T_TDI_B", "B2": "T_NTRST_B", "DIR": "+3V3_T"}, "SN74LVC2T45DCUR", LCSC["t2"])
    sh.wire("+3V3_T", U4["DIR"], (34, 71)); sh.power("+3V3_T", (34, 71))
    for U, nets in ((U1, ("DBG_SWCLK", "DBG_TX")), (U2, ("DBG_RX", "DBG_SWO")), (U3, ("DBG_SWDI",)), (U4, ("DBG_TDI", "DBG_NTRST"))):
        for n in nets:
            p = next(p for p in U.pins if p.net == n); sh.port(n, p, {"DBG_RX": "output", "DBG_SWO": "output", "DBG_SWDI": "bidirectional"}.get(n, "input"), stub=10)
    sh.port("DBG_SWDO", (26, 47), "input", stub=0, dir="left"); sh.wire("DBG_SWDO", (26, 47), (29, 47)); sh.R("1k", "DBG_SWDO", "DBG_SWDI", at=(29, 47), dir="right")
    sh.wire("DBG_SWDI", (32, 47), (33, 47), (33, 50))
    sh.port("DBG_SWDIOEN", U3["DIR"], "input", stub=10); sh.R("100k", "DBG_SWDIOEN", "GND_T", at=(34, 52), dir="down", _text=(-4.5, -1.0))
    for U, pairs in ((U1, (("B1", "T_SWCLK_B", "T_SWCLK", 0), ("B2", "T_TX_B", "T_TX", 6))), (U2, (("B1", "T_RX_B", "T_RX", 0), ("B2", "T_SWO_B", "T_SWO", 6))), (U3, (("B", "T_SWDIO_B", "T_SWDIO", 0),)), (U4, (("B1", "T_TDI_B", "T_TDI", 0), ("B2", "T_NTRST_B", "T_NTRST", 6)))):
        for pin, a, b, dx in pairs:
            y = U[pin].g[1]; sh.wire(a, U[pin], (46 + dx, y)); sh.R("47", a, b, at=(46 + dx, y), dir="right"); sh.port(b, (49 + dx, y), {"T_SWDIO": "bidirectional", "T_RX": "input", "T_SWO": "input"}.get(b, "output"), stub=9 - dx, dir="right")
    sh.note("DESIGN", "A side 3.3 V, B side VTREF (1.65 to 5.5 V). VTREF = 0: every B output Hi-Z (partial power-down). SWDO reaches SWDIO through 1k, so it never fights the translator. JTAG: SWDIOEN held high, so SWDIO drives TMS; SWO is TDO.", (16, 76), w=46)

    sh.frame(68, 0, 112, 26, "Target reset: open collector, non-inverting (UMH3N)")
    Q = sh.part("Q", "hwkit:UMH3N", "UMH3N", FP["sc70_6"], at=(88, 12), LCSC=LCSC["umh3n"], MPN="UMH3NTN", _text=(0, -9.0),
                pins={"B1": "DBG_RST_B", "E1": "GND_T", "C1": "RST_INV", "B2": "RST_INV", "E2": "GND_T", "C2": "T_NRST_Q"})
    sh.port("DBG_RST_B", Q["B1"], "input", stub=7); sh.R("10k", "+3V3_T", "DBG_RST_B", at=(80, 8), dir="down")
    sh.label("RST_INV", Q["B2"])
    sh.wire("RST_INV", Q["C1"], (106, 11)); sh.R("10k", "+3V3_T", "RST_INV", at=(95, 8), dir="down"); sh.label("RST_INV", (106, 11), stub=0, dir="right")
    sh.wire("T_NRST_Q", Q["C2"], (96, 13)); sh.R("100", "T_NRST_Q", "T_NRST", at=(96, 13), dir="right"); sh.port("T_NRST", (99, 13), "output", stub=2, dir="right")
    ground_pair(sh, Q["E1"], Q["E2"], "GND_T")
    sh.note("DESIGN", "GP1 low pulls NRST low. Safe for 1.8 to 5 V targets.", (72, 19), w=38)

    sh.frame(68, 30, 112, 65, "ESP32 auto-boot (Espressif dev-board circuit)")
    E = sh.part("Q", "hwkit:UMH3N", "UMH3N", FP["sc70_6"], at=(90, 40), LCSC=LCSC["umh3n"], MPN="UMH3NTN", _text=(0, -9.0),
                pins={"B1": "DBG_DTR", "E1": "DBG_RTS", "C1": "T_ESP_EN", "B2": "DBG_RTS", "E2": "DBG_DTR", "C2": "T_ESP_IO0"})
    sh.port("DBG_DTR", E["B1"], "input", stub=9); sh.port("DBG_RTS", E["B2"], "input", stub=9)
    sh.wire("DBG_RTS", E["E1"], (89, 45), (84, 45)); sh.label("DBG_RTS", (84, 45), stub=0, dir="left")
    sh.wire("DBG_DTR", E["E2"], (91, 47), (84, 47)); sh.label("DBG_DTR", (84, 47), stub=0, dir="left")
    sh.port("T_ESP_EN", E["C1"], "output", stub=4); sh.port("T_ESP_IO0", E["C2"], "output", stub=4)
    sh.note("DESIGN", "DTR/RTS from the CDC UART (GP10/GP9): EN and IO0 sequence for the ESP32 ROM loader.", (72, 51), w=38)

    sh.frame(116, 0, 150, 47, "Target-side pull resistors")
    for i, (n, up_) in enumerate((("T_SWCLK", False), ("T_SWDIO", True), ("T_RX", True), ("T_SWO", True), ("T_TDI", True), ("T_NTRST", True))):
        x, y = 128 + 14 * (i % 2), 6 + 13 * (i // 2)
        if up_: sh.R("100k", "VTREF", n, at=(x, y), dir="down"); sh.wire(n, (x, y + 3), (x - 9, y + 3)); sh.label(n, (x - 9, y + 3), stub=0, dir="left")
        else: sh.R("100k", n, "GND_T", at=(x, y + 3), dir="down"); sh.wire(n, (x, y + 3), (x - 9, y + 3)); sh.label(n, (x - 9, y + 3), stub=0, dir="left")

    sh.frame(116, 51, 150, 83, "VTREF sense, 1:2 to GP26")
    sh.R("100k", "VTREF", "VTREF_SENSE", at=(140, 56), dir="down"); sh.R("100k", "VTREF_SENSE", "GND_T", at=(140, 59), dir="down")
    sh.wire("VTREF_SENSE", (140, 59), (131, 59)); sh.port("VTREF_SENSE", (131, 59), "output", stub=0, dir="left")
    sh.note("DESIGN", "VTREF is only ever read: no LED, no supply on it. 200k also discharges it when no target is plugged in.", (118, 66), w=30)
# ---------------------------------------------------------------- [8] Target connectors (A3)
def connectors(sh):
    sh.frame(0, 0, 40, 64, "ESD at the target connectors (TPD4E1U06)")
    groups = (("T_SWCLK", "T_SWDIO", "T_TDI", "T_SWO"), ("T_NRST", "T_NTRST", "T_TX", "T_RX"), ("T_ESP_EN", "T_ESP_IO0", NC, NC))
    for i, lines in enumerate(groups):
        E = sh.part("U", "hwkit:TPD4E1U06", "TPD4E1U06", FP["sc70_6"], at=(28, 9 + 17 * i), LCSC=LCSC["tpd"], MPN="TPD4E1U06DCKR", _text=(0, -9.0),
                    pins={"IO1": lines[0], "IO2": lines[1], "IO3": lines[2], "IO4": lines[3], "GND": "GND_T", "NC": NC})
        for k, n in enumerate(("IO1", "IO2", "IO3", "IO4")):
            if lines[k] is NC: continue
            sh.port(lines[k], E[n], "bidirectional" if lines[k] == "T_SWDIO" else ("output" if lines[k] in ("T_RX", "T_SWO") else "input"), stub=12)
    sh.note("DESIGN", "One clamp per line, at the connectors; no VCC pin, so a dead target is never back-powered.", (2, 57), w=36)

    sh.frame(0, 68, 40, 98, "Test points (bottom side)")
    for i, n in enumerate(("T_SWCLK", "T_SWDIO", "T_TDI", "T_SWO", "T_NRST", "T_NTRST", "T_TX", "T_RX")):
        x0, y = (4, 73 + 5 * i) if i < 4 else (22, 73 + 5 * (i - 4))
        sh.label(n, (x0, y), stub=0, dir="left"); sh.wire(n, (x0, y), (x0 + 12, y)); tp(sh, n, (x0 + 12, y))
    tv = tp(sh, "VTREF", (16, 93)); sh.wire("VTREF", tv["1"], (12, 93), (12, 91)); sh.power("VTREF", (12, 91)); tp(sh, "GND_T", (32, 93))

    sh.frame(44, 0, 104, 58, "J801: ARM 20-pin JTAG / SWD, SEGGER J-Link pinout")
    J = sh.part("J", "hwkit:ARM_JTAG_20_SEGGER", "ARM 20-pin", FP["idc20"], at=(84, 24), MPN="2x10 2.54 mm shrouded, right angle (DigiKey)", _text=(24.0, -11.0),
                pins={"~{nTRST}": "T_NTRST", "TDI": "T_TDI", "TMS/SWDIO": "T_SWDIO", "TCK/SWCLK": "T_SWCLK", "RTCK": NC, "TDO/SWO": "T_SWO", "~{nRESET}": "T_NRST",
                      "DBGRQ": NC, "VTREF": "VTREF", "NC": NC, "5V": "J801_5V", "GND": "GND_T"})
    for n in ("~{nTRST}", "TDI", "TMS/SWDIO", "TCK/SWCLK", "TDO/SWO", "~{nRESET}"): sh.label(J[n].net, J[n])
    p0, p1 = J["5V"].g; jp = sh.part("JP", "Jumper:SolderJumper_2_Open", "PIN19 5V", FP["jp2"], at=(p0 + 4, p1 - 3), _text=(0, -4.4), pins={"A": "J801_5V", "B": "+5V_OUT"})
    sh.wire("J801_5V", J["5V"], (p0, p1 - 3), jp["A"]); sh.wire("+5V_OUT", jp["B"], (p0 + 8, p1 - 3), (p0 + 8, p1 - 5)); sh.power("+5V_OUT", (p0 + 8, p1 - 5))
    sh.note("DESIGN", "Strict SEGGER pinout: pin 1 VTREF is sensed only, pin 19 is the switched 5 V out only with JP801 closed (default open; 100 mA shared budget, a J-Link gives 300 mA). RTCK and DBGRQ unconnected: RTCK is a target output, never grounded on the probe side. 14/16/18/20 reserved by SEGGER, grounded here.", (46, 44), w=56)
    sh.note("VERIFY", "Original ARM pinout has DBGACK on pin 19: close JP801 only for SEGGER-pinout targets that take 5 V there.", (46, 53), w=56)

    sh.frame(44, 62, 104, 98, "J802: UART and ESP32 boot, 2x3 2.54 mm")
    U = sh.part("J", "Connector_Generic:Conn_02x03_Odd_Even", "UART 2x3", FP["h2x3"], at=(76, 76), MPN="2x3 2.54 mm right angle (DigiKey)", _text=(1.3, -7.5),
                pins={"Pin_1": "VTREF", "Pin_2": "GND_T", "Pin_3": "T_TX", "Pin_4": "T_RX", "Pin_5": "T_ESP_EN", "Pin_6": "T_ESP_IO0"})
    sh.wire("VTREF", U["Pin_1"], (70, 75), (70, 72)); sh.power("VTREF", (70, 72))
    sh.wire("GND_T", U["Pin_2"], (88, 75), (88, 80)); sh.power("GND_T", (88, 80))
    for n in ("Pin_3", "Pin_5", "Pin_4", "Pin_6"): sh.label(U[n].net, U[n])
    sh.note("DESIGN", "1 VTREF (sensed), 2 GND, 3 TX (probe out), 4 RX (probe in), 5 ESP_EN, 6 ESP_IO0. UART levels follow VTREF.", (46, 86), w=56)

    sh.frame(108, 0, 150, 40, "J803: power out, 2x2 2.54 mm")
    P = sh.part("J", "Connector_Generic:Conn_02x02_Odd_Even", "POWER 2x2", FP["h2x2"], at=(128, 16), MPN="2x2 2.54 mm right angle (DigiKey)", _text=(1.3, -5.0),
                pins={"Pin_1": "+5V_OUT", "Pin_2": "GND_T", "Pin_3": "+3V3_OUT", "Pin_4": "GND_T"})
    sh.wire("+5V_OUT", P["Pin_1"], (120, 16), (120, 12)); sh.power("+5V_OUT", (120, 12))
    sh.wire("+3V3_OUT", P["Pin_3"], (113, 17), (113, 12)); sh.power("+3V3_OUT", (113, 12))
    tie(sh, [P["Pin_2"], P["Pin_4"]], "GND_T", 136, (136, 19))
    sh.note("DESIGN", "1 +5V_OUT, 2 GND, 3 +3V3_OUT, 4 GND. Both switched by PWR_EN, 100 mA total.", (110, 26), w=38)
# ---------------------------------------------------------------- [9] CAN MCU (A3)
CANP = {"PB8": "CAN_RX", "PB9": "CAN_TX", "PB4": "CAN_STB", "PA11": "G4_USB_N", "PA12": "G4_USB_P", "PA15": "LED_CAN_RX", "PA0": "LED_CAN_TX", "PA1": "LED_CAN_ST",
        "PF0": "G4_OSC_IN", "PF1": "G4_OSC_OUT", "PA13": "G4_SWDIO", "PA14": "G4_SWCLK", "PG10": "G4_NRST"}


def can_mcu(sh):
    sh.frame(14, 0, 90, 80, "CAN MCU: STM32G431 running CANnectivity (gs_usb)")
    pins = {"VDD": "+3V3_T", "VDDA": "+3V3_T", "VREF+": "+3V3_T", "VBAT": "+3V3_T", "VSS": "GND_T", "VSSA": "GND_T"}
    for p in K.pins(K.libsym("MCU_ST_STM32G4:STM32G431RBTx")):
        if p["name"] not in pins: pins[p["name"]] = CANP.get(p["name"], NC)
    U = sh.part("U", "hwkit:STM32G431RBT6", "STM32G431", FP["lqfp64"], at=(62, 40), LCSC=LCSC["g431"], MPN="STM32G431RBT6", _text=(0, -65.5), pins=pins)
    t, b = bus(sh, [U["VDD"], U["VBAT"], U["VDDA"], U["VREF+"]], "+3V3_T", 51); sh.wire("+3V3_T", t, (51, 8))
    caps(sh, "+3V3_T", "GND_T", (51, 8), ["100n"] * 4 + ["4.7u", "100n", "1u", "100n"], dir=-1, first=4, tail=2)
    ground_pair(sh, U["VSS"], U["VSSA"], "GND_T")
    for n, shape in (("PB8", "input"), ("PB9", "output"), ("PB4", "output")): sh.port(CANP[n], U[n], shape, stub=6)
    sh.note("DESIGN", "CANnectivity (Zephyr) board definition from mks_canable_v20: FDCAN1 RX PB8, TX PB9; USB PA11/PA12 clocked from HSI48 with CRS, so the crystal is for the CAN clock only. PB4 drives transceiver standby.", (16, 70), w=72)

    sh.frame(94, 0, 150, 16, "8 MHz crystal (FDCAN clock)")
    Y = xtal(sh, "8MHz", "G4_OSC_IN", "G4_OSC_OUT", (122, 8))
    sh.label("G4_OSC_IN", (109, 5), stub=0, dir="left"); sh.wire("G4_OSC_IN", (109, 5), (118, 5), (118, 8), Y["1"])
    sh.C("15p", "G4_OSC_IN", "GND_T", at=(118, 8), dir="down", _text=(-4.5, -1.0))
    sh.wire("G4_OSC_OUT", Y["3"], (126, 8), (126, 5), (135, 5)); sh.label("G4_OSC_OUT", (135, 5), stub=0, dir="right")
    sh.C("15p", "G4_OSC_OUT", "GND_T", at=(126, 8), dir="down")

    sh.frame(94, 20, 150, 44, "Reset and SWD (bottom-side test points)")
    sh.label("G4_NRST", (112, 25), stub=0, dir="left"); sh.wire("G4_NRST", (112, 25), (140, 25))
    tp(sh, "G4_NRST", (132, 25)); sh.C("100n", "G4_NRST", "GND_T", at=(140, 25), dir="down")
    for i, n in enumerate(("G4_SWDIO", "G4_SWCLK")):
        y = 31 + 4 * i; sh.label(n, (112, y), stub=0, dir="left"); sh.wire(n, (112, y), (132, y)); tp(sh, n, (132, y))
    sh.note("DESIGN", "NRST has an internal pull-up; 100 nF filters it. Program over SWD or USB DFU.", (96, 39), w=52)

    sh.frame(94, 48, 150, 60, "USB to hub port 2")
    for i, (a, b) in enumerate((("G4_USB_P", "CAN_USB_P"), ("G4_USB_N", "CAN_USB_N"))):
        y = 52 + 4 * i; sh.label(a, (108, y), stub=0, dir="left"); sh.wire(a, (108, y), (118, y)); sh.R("0", a, b, at=(118, y), dir="right")
        sh.port(b, (121, y), "bidirectional", stub=3, dir="right")

    sh.frame(94, 64, 150, 80, "Status LEDs (CANnectivity)")
    for i, (net, col) in enumerate((("LED_CAN_RX", "green"), ("LED_CAN_TX", "red"), ("LED_CAN_ST", "blue"))):
        x = 110 + 16 * i; led(sh, net, (x, 67), col); sh.wire(net, (x, 67), (x - 9, 67)); sh.label(net, (x - 9, 67), stub=0, dir="left")


# ---------------------------------------------------------------- [10] CAN bus (A3)
def can_bus(sh):
    sh.frame(0, 0, 52, 34, "CAN FD transceiver, bus pins ±70 V (TCAN1042HGV)")
    T = sh.part("U", "hwkit:TCAN1042V", "TCAN1042HGV", FP["soic8"], at=(30, 16), LCSC=LCSC["tcan"], MPN="TCAN1042HGVDR", _text=(11.0, 7.0),
                pins={"TXD": "CAN_TX", "RXD": "CAN_RX", "STB": "CAN_STB", "CANH": "CANH", "CANL": "CANL", "VCC": "+5V_T", "VIO": "+3V3_T", "GND": "GND_T"})
    caps(sh, "+5V_T", "GND_T", up(sh, T["VCC"], 4), ["100n", "4.7u"], dir=-1, first=4, tail=3)
    caps(sh, "+3V3_T", "GND_T", up(sh, T["VIO"], 4), ["100n"], dir=1, first=4, tail=3)
    sh.port("CAN_TX", T["TXD"], "input", stub=8); sh.port("CAN_RX", T["RXD"], "output", stub=8)
    sh.port("CAN_STB", (10, 17), "input", stub=0, dir="left"); sh.wire("CAN_STB", (10, 17), T["STB"])
    sh.R("10k", "CAN_STB", "GND_T", at=(16, 17), dir="down")
    sh.note("DESIGN", "STB pulled low: the transceiver is active until firmware asks for standby. VCC from the isolated 5 V rail, VIO 3.3 V.", (2, 25), w=48)

    sh.frame(56, 0, 100, 34, "Split termination 120 Ω, switchable (both legs)")
    S = sh.part("SW", "hwkit:SW_DPDT", "TERM", FP["slide2"], at=(68, 12), MPN="C&K JS202011JCQN", _text=(0, -9.0),
                pins={"1C": "CANH", "2C": "CANL", "1A": "CAN_TH", "2A": "CAN_TL", "1B": NC, "2B": NC})
    sh.label("CANH", S["1C"]); sh.label("CANL", S["2C"])
    sh.wire("CAN_TH", S["1A"], (76, S["1A"].g[1]), (76, 5), (80, 5))
    sh.R("60.4", "CAN_TH", "CAN_TM", at=(80, 5), dir="down", fp=FP["r0805"])
    sh.R("60.4", "CAN_TM", "CAN_TL", at=(80, 10), dir="down", fp=FP["r0805"])
    sh.wire("CAN_TM", (80, 8), (80, 9), (80, 10)); sh.wire("CAN_TM", (80, 9), (88, 9)); sh.C("4.7n 100V", "CAN_TM", "GND_T", at=(88, 9), dir="down", fp=FP["c0603"])
    sh.wire("CAN_TL", S["2A"], (80, 13))
    sh.note("DESIGN", "Two 60.4 Ω with 4.7 nF to GND_T: common-mode filter. Slide to B (off) removes all of it from the bus, both legs open. Off when the bus is already terminated at both ends.", (58, 22), w=40)

    sh.frame(0, 38, 52, 76, "Bus protection and test points")
    D = sh.part("D", "Power_Protection:NUP2105L", "NUP2105L", FP["sot23"], at=(14, 48), LCSC=LCSC["nup"], dnp=True, _text=(8.0, 1.0),
                pins={"1": "CANH", "2": "CANL", "3": "GND_T"})
    sh.wire("CANH", D["1"], (13, 43), (8, 43)); sh.label("CANH", (8, 43), stub=0, dir="left")
    sh.wire("CANL", D["2"], (15, 43), (20, 43)); sh.label("CANL", (20, 43), stub=0, dir="right")
    for i, n in enumerate(("CANH", "CANL")):
        y = 43 + 4 * i; sh.label(n, (30, y), stub=0, dir="left"); sh.wire(n, (30, y), (40, y)); tp(sh, n, (40, y))
    sh.note("VERIFY", "NUP2105L clamps at 24 V: DNP on 48 V builds. The TCAN1042HGV bus pins alone survive ±70 V.", (2, 60), w=48)

    sh.frame(56, 38, 100, 76, "J1001: CAN 2x2 2.54 mm; J1002 JST-GH 4 optional")
    C = sh.part("J", "Connector_Generic:Conn_02x02_Odd_Even", "CAN 2x2", FP["h2x2"], at=(76, 46), MPN="2x2 2.54 mm right angle (DigiKey)", _text=(1.3, -6.5),
                pins={"Pin_1": "CANH", "Pin_2": "CANL", "Pin_3": "GND_T", "Pin_4": "GND_T"})
    sh.label("CANH", C["Pin_1"], island=True); sh.label("CANL", C["Pin_2"], island=True)
    sh.wire("GND_T", C["Pin_3"], (70, 47), (70, 49)); sh.power("GND_T", (70, 49))
    sh.wire("GND_T", C["Pin_4"], (82, 47), (82, 49)); sh.power("GND_T", (82, 49))
    G = sh.part("J", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "JST-GH 4 (DNP)", FP["jstgh4"], at=(88, 58), LCSC=LCSC["gh4"], MPN="JST SM04B-GHS-TB",
                dnp=True, _text=(12.5, -1.0), pins={"Pin_1": "GH4_5V", "Pin_2": "CANH", "Pin_3": "CANL", "Pin_4": "GND_T", "MountPin": "GND_T"})
    sh.label("CANH", G["Pin_2"], island=True); sh.label("CANL", G["Pin_3"], island=True)
    jp = sh.part("JP", "Jumper:SolderJumper_2_Open", "5V", FP["jp2"], at=(72, 57), _text=(0, -4.4), pins={"A": "+5V_OUT", "B": "GH4_5V"})
    sh.wire("GH4_5V", jp["B"], G["Pin_1"]); sh.wire("+5V_OUT", jp["A"], (66, 57), (66, 55)); sh.power("+5V_OUT", (66, 55))
    sh.note("DESIGN", "1 CANH, 2 CANL, 3-4 GND; no bus power. JST-GH 4 (DroneCAN) fitted only for locking field cables; 5 V only with its jumper closed.", (58, 67), w=40)
ORDER = ["HUB_UP_P", "HUB_UP_N", "DBG_USB_P", "DBG_USB_N", "CAN_USB_P", "CAN_USB_N",
         "DBG_SWCLK", "DBG_SWDO", "DBG_SWDI", "DBG_SWDIOEN", "DBG_TX", "DBG_RX", "DBG_SWO", "DBG_RST_B", "DBG_DTR", "DBG_RTS", "DBG_TDI", "DBG_NTRST", "VTREF_SENSE", "PWR_REQ", "PWR_EN",
         "T_SWCLK", "T_SWDIO", "T_TDI", "T_TX", "T_SWO", "T_NRST", "T_NTRST", "T_RX", "T_ESP_EN", "T_ESP_IO0", "CAN_RX", "CAN_TX", "CAN_STB"]


def top_sheet(top, S):
    """[1] Top: the block diagram. Sheet symbols wired port to port, signal left to right, then the ground legend and the mechanical parts."""
    def sym(sh, at, w, left=()):
        ps = sorted(((p["net"], p["shape"]) for p in sh.ports), key=lambda t: ORDER.index(t[0]))
        L = [p for p in ps if p[0] in left]; R = [p for p in ps if p[0] not in left]
        pins = [(n, s, "left", 2 + 2 * i) for i, (n, s) in enumerate(L)] + [(n, s, "right", 2 + 2 * i) for i, (n, s) in enumerate(R)]
        return top.child(sh, at=at, size=(w, 2 * max(len(L), len(R), 1) + 2), pins=pins)
    top.frame(0, 0, 150, 64, "Block diagram: one USB-C in; isolated ARM 20-pin JTAG/SWD, UART, CAN FD and power out")
    sym(S[2], (4, 6), 18)
    s3 = sym(S[3], (32, 6), 18, left=("HUB_UP_P", "HUB_UP_N"))
    sym(S[6], (62, 6), 20, left=("DBG_USB_P", "DBG_USB_N"))
    sym(S[7], (96, 6), 20, left=[n for n in ORDER if n.startswith("DBG_") or n == "VTREF_SENSE"])
    sym(S[8], (128, 6), 18, left=[n for n in ORDER if n.startswith("T_")])
    s9 = sym(S[9], (62, 44), 20, left=("CAN_USB_P", "CAN_USB_N"))
    sym(S[10], (96, 44), 20, left=("CAN_RX", "CAN_TX", "CAN_STB"))
    sym(S[4], (4, 44), 18)
    s5 = sym(S[5], (32, 44), 18)
    for net, col in (("CAN_USB_P", 60), ("CAN_USB_N", 58)):          # drawn by hand: down the gap between the hub and the MCUs
        a = next(p for p in s3.pins if p.net == net); b = next(p for p in s9.pins if p.net == net)
        top.wire(net, a, (col, a.g[1]), (col, b.g[1]), b)
    for sy in top.syms:
        for p in sy.pins:
            if p.net in ("PWR_REQ", "PWR_EN"): top.label(p.net, p)
    top.note("DESIGN", "PWR_REQ and PWR_EN join [5] to [6] by name: the RP2040 reads the switch and enables power-out only when VTREF is under 0.3 V.", (4, 54), w=46)

    top.frame(0, 68, 74, 84, "Grounds")
    top.power("GND", (8, 71)); top.text("GND: laptop side (USB-C, upstream of the ADuM3160 and the SN6505B transformer)", (12, 72), 1.5)
    top.power("GND_T", (8, 76)); top.text("GND_T: isolated tool and target side, tied to the target's ground", (12, 77), 1.5)

    top.frame(78, 68, 150, 84, "Mechanical: M2 holes (case), fiducials")
    for i in range(4): top.part("H", "Mechanical:MountingHole", "M2", FP["m2"], at=(86 + 8 * i, 74), _text=(0, 5.0))
    for i in range(3): top.part("FID", "Mechanical:Fiducial", "Fiducial", FP["fid"], at=(120 + 8 * i, 74), _text=(0, 5.0))

# Part numbers, JLCPCB fashion: Manufacturer + original MPN + LCSC (JLCPCB) number on every BoM part.
# Looked up on jlcpcb.com/parts 2026-12-05. Passives and LEDs: JLCPCB stock only (DigiKey carries the value, not
# always this MPN). Headers: hand-fitted from DigiKey (his rule), JLCPCB number given for completeness.
SAM, FH, UNI, YAG, KENTO = "Samsung Electro-Mechanics", "FH (Guangdong Fenghua)", "UNI-ROYAL", "YAGEO", "Hubei KENTO Elec"
BY_VALUE = {
    ("100n", "C_0402_1005Metric"): (SAM, "CL05B104KO5NNNC", "C1525"), ("1u", "C_0402_1005Metric"): (SAM, "CL05A105KA5NQNC", "C52923"),
    ("4.7u", "C_0603_1608Metric"): (SAM, "CL10A475KO8NNNC", "C19666"), ("10u", "C_0603_1608Metric"): (SAM, "CL10A106KP8NNNC", "C19702"),
    ("15p", "C_0402_1005Metric"): (FH, "0402CG150J500NT", "C1548"), ("27p", "C_0402_1005Metric"): (FH, "0402CG270J500NT", "C1557"),
    ("4.7n", "C_0603_1608Metric"): (YAG, "CC0603KRX7R0BB472", "C115052"), ("4.7n 100V", "C_0603_1608Metric"): (YAG, "CC0603KRX7R0BB472", "C115052"),
    ("0", "R_0402_1005Metric"): (UNI, "0402WGF0000TCE", "C17168"), ("24 1%", "R_0402_1005Metric"): (UNI, "0402WGF240JTCE", "C270625"),
    ("27", "R_0402_1005Metric"): (UNI, "0402WGF270JTCE", "C25100"), ("47", "R_0402_1005Metric"): (UNI, "0402WGF470JTCE", "C25118"),
    ("100", "R_0402_1005Metric"): (UNI, "0402WGF1000TCE", "C25076"), ("1k", "R_0402_1005Metric"): (UNI, "0402WGF1001TCE", "C11702"),
    ("1.5k", "R_0402_1005Metric"): (UNI, "0402WGF1501TCE", "C25867"), ("2.21k 1%", "R_0402_1005Metric"): (UNI, "0402WGF2211TCE", "C25880"),
    ("5.1k", "R_0402_1005Metric"): (UNI, "0402WGF5101TCE", "C25905"), ("10k", "R_0402_1005Metric"): (UNI, "0402WGF1002TCE", "C25744"),
    ("10k 1%", "R_0402_1005Metric"): (UNI, "0402WGF1002TCE", "C25744"), ("15k", "R_0402_1005Metric"): (UNI, "0402WGF1502TCE", "C25756"),
    ("100k", "R_0402_1005Metric"): (UNI, "0402WGF1003TCE", "C25741"), ("210k 1%", "R_0402_1005Metric"): (UNI, "0402WGF2103TCE", "C58827"),
    ("1M", "R_0402_1005Metric"): (UNI, "0402WGF1004TCE", "C26083"), ("60.4", "R_0805_2012Metric"): (UNI, "0805W8F604JT5E", "C72998"),
    ("240", "R_1206_3216Metric"): (YAG, "RC1206FR-07240RL", "C137350"),
    ("green", "LED_0603_1608Metric"): (KENTO, "KT-0603G", "C12624"), ("blue", "LED_0603_1608Metric"): (KENTO, "KT-0603B", "C2288"),
    ("yellow-green", "LED_0603_1608Metric"): (KENTO, "KT-0603YG", "C2289"), ("red", "LED_0603_1608Metric"): (KENTO, "KT-0603R", "C2286"),
    ("12MHz", "Crystal_SMD_3225-4Pin_3.2x2.5mm"): ("Abracon", "ABM8-272-T3", "C20625731"),
    ("8MHz", "Crystal_SMD_3225-4Pin_3.2x2.5mm"): ("Yajingxin", "TAXM8M4RDBCCT2T", "C400090"),
    ("6MHz 20pF", "Crystal_SMD_HC49-SD"): ("YXC", "X49SM6MSD2SC", "C29835"),
}
TI, ADI, ST = "Texas Instruments", "Analog Devices", "STMicroelectronics"
BY_MPN = {   # MPN as drawn -> (Manufacturer, MPN, LCSC or None to keep the drawn one)
    "ADUM3160BRWZ-RL": (ADI, "ADUM3160BRWZ-RL", None), "TUSB2036VFR": (TI, "TUSB2036VFR", None), "RP2040": ("Raspberry Pi", "RP2040", None),
    "GD25Q16ETIGR": ("GigaDevice", "GD25Q16ETIGR", None), "STM32G431RBT6": (ST, "STM32G431RBT6", None), "TCAN1042HGVDR": (TI, "TCAN1042HGVDR", None),
    "TLV75533PDBVR": (TI, "TLV75533PDBVR", None), "SN6505BDBVR": (TI, "SN6505BDBVR", None), "TPS2553DBVR": (TI, "TPS2553DBVR", None),
    "TPS22950CDDCR": (TI, "TPS22950CDDCR", None), "SN74LVC2T45DCUR": (TI, "SN74LVC2T45DCUR", None), "SN74LVC1T45DBVR": (TI, "SN74LVC1T45DBVR", None),
    "TPD4E1U06DCKR": (TI, "TPD4E1U06DCKR", None), "UMH3NTN": ("ROHM", "UMH3NTN", None), "USBLC6-2SC6": (ST, "USBLC6-2SC6", None),
    "GCT USB4105-GF-A-060": ("GCT", "USB4105-GF-A-060", None), "TRACO TEA 1-0505E": ("TRACO Power", "TEA 1-0505E", None),
    "JST SM04B-GHS-TB": ("JST", "SM04B-GHS-TB", None), "XKB TS-1187A-B-A-B": ("XKB Connection", "TS-1187A-B-A-B", None),
    "Wurth 750315371": ("Wurth Elektronik", "750315371", "C5184247"), "C&K JS102011SAQN": ("C&K", "JS102011SAQN", "C221660"), "C&K JS202011JCQN": ("C&K", "JS202011JCQN", "C221665"),
    "2x10 2.54 mm shrouded, right angle (DigiKey)": ("Sullins Connector Solutions", "SBH11-PBPC-D10-RA-BK", "C7497835"),
    "2x3 2.54 mm right angle (DigiKey)": ("Sullins Connector Solutions", "PBC03DBAN", "C6141396"),
    "2x2 2.54 mm right angle (DigiKey)": ("Sullins Connector Solutions", "PBC02DBAN", "C5823493"),
}
BY_LCSC = {"C22624": ("Jiangsu Changjing Electronics", "B5819WS"), "C14486": ("onsemi", "NUP2105LT1G")}


def number_parts(d):
    for q in d.parts():
        if not q.fp or q.ref.startswith(("H", "FID", "TP")) or "SolderJumper" in q.fp:
            continue
        fp = q.fp.split(":")[1]; mpn = q.props.get("MPN", ""); lcsc = q.props.get("LCSC", "")
        if (q.value, fp) in BY_VALUE:
            m, n, l = BY_VALUE[(q.value, fp)]
        elif mpn in BY_MPN:
            m, n, l = BY_MPN[mpn]; l = l or lcsc
        elif lcsc in BY_LCSC:
            (m, n), l = BY_LCSC[lcsc], lcsc
        else:
            continue
        q.props["Manufacturer"], q.props["MPN"], q.props["LCSC"] = m, n, l


def build():
    d = Design("one_port_debugger", "One-port debugger", rails=RAILS, rev="D", date="2026-12-05",
               company="Weymen Koo. Drawn by Claude (AI-generated, not yet reviewed)")
    top = d.sheet(1, "1 Top", paper="A3")
    SHEETS = [(2, "2 USB input and isolator", "A4", usb_iso), (3, "3 USB hub", "A4", hub), (4, "4 Isolated supplies", "A4", supplies), (5, "5 Powered output", "A3", power_out),
              (6, "6 Debug MCU", "A3", debug_mcu), (7, "7 Target interface", "A3", target_if), (8, "8 Target connectors", "A3", connectors),
              (9, "9 CAN MCU", "A3", can_mcu), (10, "10 CAN bus", "A3", can_bus)]
    S = {}
    for n, name, paper, fn in SHEETS:
        sh = d.sheet(n, name, paper=paper); fn(sh); S[n] = sh
    top_sheet(top, S)
    number_parts(d)
    for sh in d.sheets: sh.finish()
    return d


if __name__ == "__main__":
    d = build(); out = os.path.join(HERE, "hardware"); d.write(out)
    from hwkit import look
    for sh in d.sheets:
        a = look.audit(sh)
        print(f"{sh.name}: {len(sh.parts)} parts, unrouted {sh.unrouted[:6]} ({len(sh.unrouted)}), overlaps {len(a)}")
        for x in a[:40]: print("   ", x)
