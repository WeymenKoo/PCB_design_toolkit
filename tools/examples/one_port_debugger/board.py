"""One-port debugger: SWD + UART + CAN FD to one target port, one USB-C to the laptop, isolated to a 60 V system.

Plan (Weymen, 2026-12-04): https://claude.ai/artifact/K27H3Wt4ZDrReNoXcN9x8i
  USB-C -> ADuM3160 (full-speed USB isolator) -> TUSB2036 hub (self-powered, 2 ports, no EEPROM)
     port 1: RP2040 + GD25Q16 running Raspberry Pi debugprobe (CMSIS-DAP v2 + CDC UART), PROBE_IO_OEN pin map
     port 2: STM32G431RBT6 running CANnectivity (Zephyr, gs_usb), FDCAN1 on PB8/PB9 as Zephyr's mks_canable_v20
  Supplies: tool supply SN6505B + Wurth 750315371 (always fitted); target supply TRACO TEA 1-0505E (optional, hand-soldered)
  feeding a switched 3.3 V (and optional 5 V) powered output through TPS22950C load switches with reverse blocking.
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
          sip7="Converter_DCDC:Converter_DCDC_TRACO_TEA1-xxxx_THT", xfmr="hwkit:Transformer_Wuerth_750315371", slide="Button_Switch_SMD:SW_SPDT_PCM12",
          xtal_abm8="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", xtal_hc49="Crystal:Crystal_SMD_HC49-SD")
RAILS = ("GND", "VBUS", "GND_T", "+5V_T", "+3V3_T", "+1V1_T", "+5V_TGT", "+3V3_TGT", "VTGT", "+5V_OUT")

# ---------------------------------------------------------------- project symbols (pin numbers from the named datasheet)
# ADuM3160BRWZ SOIC-16W, ADI datasheet pin table: 1 VBUS1, 2/8 GND1, 3 VDD1, 4 PDEN, 5 SPU, 6 UD-, 7 UD+, 9/15 GND2, 10 DD+, 11 DD-, 12 PIN, 13 SPD, 14 VDD2, 16 VBUS2.
K.box_symbol("hwkit:ADuM3160", "U", left=[(7, "UD+", "bidirectional"), (6, "UD-", "bidirectional"), None, (4, "PDEN", "input"), (5, "SPU", "input"), None, (3, "VDD1", "power_out")],
             right=[(10, "DD+", "bidirectional"), (11, "DD-", "bidirectional"), None, (12, "PIN", "input"), (13, "SPD", "input"), None, (14, "VDD2", "power_out")],
             top=[(1, "VBUS1", "power_in"), None, None, (16, "VBUS2", "power_in")], bottom=[((2, 8), "GND1", "power_in"), None, None, ((9, 15), "GND2", "power_in")], width=30.48,
             footprint=FP["soic16w"], datasheet="https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf")
# TCAN1042HGVDR SOIC-8, TI SLLSES7D: 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB (high = standby).
K.box_symbol("hwkit:TCAN1042V", "U", left=[(1, "TXD", "input"), (4, "RXD", "output"), (8, "STB", "input")], right=[(7, "CANH", "bidirectional"), (6, "CANL", "bidirectional")],
             top=[(3, "VCC", "power_in"), (5, "VIO", "power_in")], bottom=[(2, "GND", "power_in")], footprint=FP["soic8"], datasheet="https://www.ti.com/lit/gpn/tcan1042hgv")
# TPS22950CDDCR SOT-23-6 (DDC), TI SLVSFJ2B: 1 ON, 2 VIN, 3 GND, 4 ILIM, 5 VOUT, 6 FLT (open drain, low on thermal shutdown or reverse block).
K.box_symbol("hwkit:TPS22950", "U", left=[(2, "VIN", "power_in"), (1, "ON", "input"), (4, "ILIM", "passive")], right=[(5, "VOUT", "power_out"), (6, "~{FLT}", "open_collector")],
             bottom=[(3, "GND", "power_in")], footprint=FP["sot236"], datasheet="https://www.ti.com/lit/gpn/tps22950")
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
            schottky="C22624")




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
    sh.wire("VBUS", J["A4"], (16, 16), (16, 7)); caps(sh, "VBUS", "GND", (16, 7), ["10u"], dir=1, first=4, tail=7); sh.flag("VBUS", (18, 7))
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
    sh.note("DESIGN", "CC1/CC2 5.1k to GND: USB-C sink, 5 V only. USBLC6 at the connector, before the isolator.", (2, 39), w=36)

    sh.frame(44, 0, 104, 46, "Full-speed USB isolator, 2.5 kV (ADuM3160)")
    U = sh.part("U", "hwkit:ADuM3160", "ADuM3160", FP["soic16w"], at=(74, 24), LCSC=LCSC["adum"], MPN="ADUM3160BRWZ-RL", _text=(0, -14.2),
                pins={"UD+": "ISO_UD_P", "UD-": "ISO_UD_N", "PDEN": "ISO_VDD1", "SPU": "ISO_VDD1", "VDD1": "ISO_VDD1", "VBUS1": "VBUS", "GND1": "GND",
                      "DD+": "ISO_DD_P", "DD-": "ISO_DD_N", "PIN": "ISO_VDD2", "SPD": "ISO_VDD2", "VDD2": "ISO_VDD2", "VBUS2": "+5V_T", "GND2": "GND_T"})
    sh.label("USB_D_P", (48, 21), dir="left"); sh.R("24 1%", "USB_D_P", "ISO_UD_P", at=(54, 21), dir="right"); sh.wire("USB_D_P", (48, 21), (54, 21))
    sh.wire("ISO_UD_P", (57, 21), U["UD+"])
    sh.label("USB_D_N", (48, 26), dir="left"); sh.R("24 1%", "USB_D_N", "ISO_UD_N", at=(54, 26), dir="right"); sh.wire("USB_D_N", (48, 26), (54, 26))
    sh.wire("ISO_UD_N", (57, 26), (62, 26), (62, 22), U["UD-"])
    a, b = bus(sh, [U["PDEN"], U["SPU"], U["VDD1"]], "ISO_VDD1", 65); sh.wire("ISO_VDD1", b, (65, 31)); caps(sh, "ISO_VDD1", "GND", (65, 31), ["100n"], dir=-1, first=2)
    caps(sh, "VBUS", "GND", up(sh, U["VBUS1"], 6), ["100n", "1u"], dir=-1, first=5)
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
    sh.frame(0, 0, 78, 52, "Self-powered USB 2.0 hub, 2 ports (TUSB2036)")
    H = sh.part("U", "Interface_USB:TUSB2036", "TUSB2036", FP["lqfp32"], at=(50, 26), LCSC=LCSC["hub"], MPN="TUSB2036VFR", _text=(14.0, -39.6),
                pins={"DP0": "HUB_DP0", "DM0": "HUB_DM0", "VCC": "+3V3_T", "GND": "GND_T", "~{RESET}": "HUB_RST_B", "EECLK": NC, "EEDATA/~{GANGED}": "+3V3_T",
                      "~{BUSPWR}": "+3V3_T", "~{OCPROT}/~{PWRSW}": "+3V3_T", "NPINT0": "GND_T", "NPINT1": "GND_T", "~{NP3}": "+3V3_T", "~{EXTMEM}": "+3V3_T",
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
    tie(sh, [H["~{BUSPWR}"], H["~{OCPROT}/~{PWRSW}"], H["~{NP3}"]], "+3V3_T", 38, (38, 22))
    b = bus(sh, [H["NPINT0"], H["NPINT1"], H["MODE"]], "GND_T", 35); sh.wire("GND_T", (35, 30), (32, 30), (32, 31)); sh.power("GND_T", (32, 31))
    tie(sh, [H["EEDATA/~{GANGED}"], H["~{EXTMEM}"]], "+3V3_T", 38, (38, 31))
    # 6 MHz crystal, 1.5k drive resistor on XTAL2 (TI)
    Y = xtal(sh, "6MHz", "HUB_X1", "HUB_X2R", (24, 43), MPN="6 MHz 20 pF (TBD, both sites)")
    sh.wire("HUB_X1", H["XTAL1/CLK48"], (20, 37), (20, 43), Y["1"])
    sh.R("1.5k", "HUB_X2", "HUB_X2R", at=(30, 39), dir="down"); sh.wire("HUB_X2", H["XTAL2"], (30, 38), (30, 39))
    sh.wire("HUB_X2R", (30, 42), (30, 43), Y["3"])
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
    y = sh.note("DESIGN", "Straps: self-powered (BUSPWR high), no port power switching (OCPROT/PWRSW high), 2 ports (NP3 high), NPINT = 00, no EEPROM (EXTMEM high).", (82, 29), w=24)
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
    sh.C("10u", "VBUS", "GND", at=(20, 7), fp=FP["c0805"]); sh.C("100n", "VBUS", "GND", at=(24, 7))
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
                pins={"+VIN": "VBUS", "-VIN": "GND", "+VOUT": "+5V_TGT", "-VOUT": "GND_T"})
    sh.wire("VBUS", M["+VIN"], (8, 37), (8, 35)); sh.power("VBUS", (8, 35))
    sh.wire("GND", M["-VIN"], (10, 38), (10, 39)); sh.power("GND", (10, 39))
    sh.wire("GND_T", M["-VOUT"], (26, 38), (26, 39)); sh.power("GND_T", (26, 39))
    sh.wire("+5V_TGT", M["+VOUT"], (28, 37)); caps(sh, "+5V_TGT", "GND_T", (28, 37), ["4.7u"], dir=1, test=True, port=False)
    sh.R("270", "+5V_TGT", "GND_T", at=(36, 37), fp=FP["r0805"]); sh.wire("+5V_TGT", (32, 37), (40, 37)); sh.power("+5V_TGT", (40, 37))
    sh.note("DESIGN", "Hand-soldered from DigiKey, leave off for a probe-only build. 1 W, 200 mA; 270 ohm = its 10 % minimum load.", (2, 45), w=36)
    sh.note("VERIFY", "No-load voltage against the load switches' 5.5 V VIN.", (40, 45), w=24)

    sh.frame(70, 27, 106, 52, "Target 3.3 V (TLV75533)")
    L2 = sh.part("U", "Regulator_Linear:TLV75533PDBV", "TLV75533", FP["sot235"], at=(88, 39), LCSC=LCSC["ldo"], MPN="TLV75533PDBVR", _text=(0, -8.0),
                 pins={"IN": "+5V_TGT", "EN": "+5V_TGT", "GND": "GND_T", "OUT": "+3V3_TGT", "NC": NC})
    a, b = bus(sh, [L2["IN"], L2["EN"]], "+5V_TGT", 83); sh.wire("+5V_TGT", a, (83, 34)); caps(sh, "+5V_TGT", "GND_T", (83, 34), ["1u"], dir=-1, first=6, tail=3)
    caps(sh, "+3V3_TGT", "GND_T", L2["OUT"], ["1u"], dir=1, tail=3, test=True)
    sh.note("DESIGN", "Feeds the 3.3 V powered output (VTGT) through its load switch.", (72, 45), w=32)


# ---------------------------------------------------------------- [5] Powered output (A4)
def power_out(sh):
    sh.frame(0, 0, 28, 24, "Power-out switch")
    S = sh.part("SW", "Switch:SW_SPDT", "POWER OUT", FP["slide"], at=(16, 11), MPN="C&K JS102011SAQN", pins={"A": "+3V3_T", "B": "PWR_ON", "C": "GND_T"})
    sh.wire("+3V3_T", S["A"], (20, 10), (20, 8)); sh.power("+3V3_T", (20, 8))
    sh.wire("GND_T", S["C"], (20, 12), (20, 13)); sh.power("GND_T", (20, 13))
    sh.port("PWR_ON", S["B"], "output", stub=7)
    sh.note("DESIGN", "On = PWR_ON high: both load switches on. The RP2040 reads it on GP11.", (2, 16), w=24)

    sh.frame(0, 28, 28, 52, "Power-out LED")
    led(sh, "VTGT", (14, 34), "green")

    sh.frame(32, 0, 106, 52, "Load switches, 0.5 A limit, reverse blocking (TPS22950C)")
    for i, (vin, vout, flt) in enumerate((("+3V3_TGT", "VTGT", "PWR_FLT3_B"), ("+5V_TGT", "+5V_OUT", "PWR_FLT5_B"))):
        y = 13 + 19 * i
        U = sh.part("U", "hwkit:TPS22950", "TPS22950C", FP["sot236"], at=(66, y), LCSC=LCSC["load"], MPN="TPS22950CDDCR", _text=(0, -10.0),
                    pins={"VIN": vin, "ON": "PWR_ON", "ILIM": f"ILIM{i + 1}", "GND": "GND_T", "VOUT": vout, "~{FLT}": flt})
        sh.wire(vin, U["VIN"], (60, y - 1), (60, y - 6)); caps(sh, vin, "GND_T", (60, y - 6), ["1u"], dir=-1, first=4, tail=4)
        sh.label("PWR_ON", U["ON"])
        sh.R("2.21k 1%", f"ILIM{i + 1}", "GND_T", at=(59, y + 1), dir="down"); sh.wire(f"ILIM{i + 1}", U["ILIM"], (59, y + 1))
        sh.wire(vout, U["VOUT"], (73, y - 1), (73, y - 6)); caps(sh, vout, "GND_T", (73, y - 6), ["1u"], dir=1, tail=4, test=True)
        sh.R("100k", "+3V3_T", flt, at=(88, y - 3), dir="down"); sh.wire(flt, U["~{FLT}"], (92, y)); tp(sh, flt, (92, y))
    sh.note("DESIGN", "ILIM 2.21k = 0.5 A, the lowest limit of the C part; the module's own 200 mA short-circuit limit is the real one. Reverse blocking: a self-powered target cannot back-feed the tool.", (34, 44), w=70)


# ---------------------------------------------------------------- [6] Debug MCU (A3)
DBG = {"GPIO1": "DBG_RST_B", "GPIO4": "DBG_TX", "GPIO5": "DBG_RX", "GPIO9": "DBG_RTS", "GPIO10": "DBG_DTR", "GPIO11": "PWR_ON",
       "GPIO12": "DBG_SWDIOEN", "GPIO13": "DBG_SWCLK", "GPIO14": "DBG_SWDO", "GPIO15": "DBG_SWDI", "GPIO17": "DBG_SWO",
       "GPIO18": "LED_USB", "GPIO19": "LED_DAP", "GPIO20": "LED_RUN", "GPIO21": "LED_RX", "GPIO22": "LED_TX", "GPIO26_ADC0": "VTGT_SENSE"}
SHAPE = {"DBG_RX": "input", "DBG_SWDI": "bidirectional", "DBG_SWO": "input", "PWR_ON": "input", "VTGT_SENSE": "input"}


def debug_mcu(sh):
    sh.frame(14, 0, 86, 67, "Debug MCU: RP2040 running Raspberry Pi debugprobe")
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
    sh.note("DESIGN", "debugprobe board file: PROBE_IO_OEN, PROBE_PIN_OFFSET 12 (GP12 SWDIOEN, GP13 SWCLK, GP14 SWDO, GP15 SWDI); RESET GP1; UART1 GP4/GP5; RTS GP9, DTR GP10; GP11 power switch; GP17 SWO; GP26 VTGT sense; GP18-22 LEDs.", (16, 59), w=68)

    sh.frame(90, 0, 150, 16, "12 MHz crystal")
    Y = xtal(sh, "12MHz", "RP_XIN", "RP_XOUT_R", (118, 8), MPN="Abracon ABM8-272-T3")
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
    for i, (net, col) in enumerate((("LED_USB", "green"), ("LED_DAP", "blue"), ("LED_RUN", "yellow"), ("LED_RX", "green"), ("LED_TX", "red"))):
        x = 70 + 17 * i; led(sh, net, (x, 74), col); sh.wire(net, (x, 74), (x - 9, 74)); sh.label(net, (x - 9, 74), stub=0, dir="left")


# ---------------------------------------------------------------- [7] Target interface (A3)
def translator(sh, lib, val, at, pins, mpn, lcsc):
    pins.update({"VCCA": "+3V3_T", "VCCB": "VTGT", "GND": "GND_T"})
    U = sh.part("U", lib, val, FP["vssop8"] if "2T45" in val else FP["sot236"], at=at, LCSC=lcsc, MPN=mpn, _text=(8.9, 12.0 if "2T45" in val else 9.5), pins=pins)
    caps(sh, "+3V3_T", "GND_T", up(sh, U["VCCA"], 3), ["100n"], dir=-1, first=4, tail=3)
    caps(sh, "VTGT", "GND_T", up(sh, U["VCCB"], 5), ["100n"], dir=1, first=4, tail=3)
    return U


def target_if(sh):
    sh.frame(14, 0, 64, 65, "Level translators: 3.3 V tool side, VTGT target side")
    x = 40
    U1 = translator(sh, "Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45", (x, 14), {"A1": "DBG_SWCLK", "A2": "DBG_TX", "B1": "T_SWCLK_B", "B2": "T_TX_B", "DIR": "+3V3_T"}, "SN74LVC2T45DCUR", LCSC["t2"])
    sh.wire("+3V3_T", U1["DIR"], (34, 17)); sh.power("+3V3_T", (34, 17))
    U2 = translator(sh, "Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45", (x, 32), {"A1": "DBG_RX", "A2": "DBG_SWO", "B1": "T_RX_B", "B2": "T_SWO_B", "DIR": "GND_T"}, "SN74LVC2T45DCUR", LCSC["t2"])
    sh.wire("GND_T", U2["DIR"], (34, 35), (34, 36)); sh.power("GND_T", (34, 36))
    U3 = translator(sh, "Logic_LevelTranslator:SN74LVC1T45DBV", "SN74LVC1T45", (x, 50), {"A": "DBG_SWDI", "B": "T_SWDIO_B", "DIR": "DBG_SWDIOEN"}, "SN74LVC1T45DBVR", LCSC["t1"])
    for U, nets in ((U1, ("DBG_SWCLK", "DBG_TX")), (U2, ("DBG_RX", "DBG_SWO")), (U3, ("DBG_SWDI",))):
        for n in nets:
            p = next(p for p in U.pins if p.net == n); sh.port(n, p, {"DBG_RX": "output", "DBG_SWO": "output", "DBG_SWDI": "bidirectional"}.get(n, "input"), stub=10)
    sh.port("DBG_SWDO", (26, 47), "input", stub=0, dir="left"); sh.wire("DBG_SWDO", (26, 47), (29, 47)); sh.R("1k", "DBG_SWDO", "DBG_SWDI", at=(29, 47), dir="right")
    sh.wire("DBG_SWDI", (32, 47), (33, 47), (33, 50))
    sh.port("DBG_SWDIOEN", U3["DIR"], "input", stub=10); sh.R("100k", "DBG_SWDIOEN", "GND_T", at=(34, 52), dir="down", _text=(-4.5, -1.0))
    for U, pairs in ((U1, (("B1", "T_SWCLK_B", "T_SWCLK", 0), ("B2", "T_TX_B", "T_TX", 6))), (U2, (("B1", "T_RX_B", "T_RX", 0), ("B2", "T_SWO_B", "T_SWO", 6))), (U3, (("B", "T_SWDIO_B", "T_SWDIO", 0),))):
        for pin, a, b, dx in pairs:
            y = U[pin].g[1]; sh.wire(a, U[pin], (46 + dx, y)); sh.R("47", a, b, at=(46 + dx, y), dir="right"); sh.port(b, (49 + dx, y), {"T_SWDIO": "bidirectional", "T_RX": "input", "T_SWO": "input"}.get(b, "output"), stub=9 - dx, dir="right")
    sh.note("DESIGN", "A side 3.3 V, B side VTGT (1.65 to 5.5 V). VTGT = 0: every B output Hi-Z (partial power-down). SWDO reaches SWDIO through 1k, so it never fights the translator.", (16, 58), w=46)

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

    sh.frame(116, 0, 150, 34, "Target-side pull resistors")
    for i, (n, up_) in enumerate((("T_SWCLK", False), ("T_SWDIO", True), ("T_RX", True), ("T_SWO", True))):
        x, y = 128 + 14 * (i % 2), 6 + 13 * (i // 2)
        if up_: sh.R("100k", "VTGT", n, at=(x, y), dir="down"); sh.wire(n, (x, y + 3), (x - 9, y + 3)); sh.label(n, (x - 9, y + 3), stub=0, dir="left")
        else: sh.R("100k", n, "GND_T", at=(x, y + 3), dir="down"); sh.wire(n, (x, y + 3), (x - 9, y + 3)); sh.label(n, (x - 9, y + 3), stub=0, dir="left")

    sh.frame(116, 38, 150, 65, "VTGT sense, 1:2 to GP26")
    sh.R("100k", "VTGT", "VTGT_SENSE", at=(140, 43), dir="down"); sh.R("100k", "VTGT_SENSE", "GND_T", at=(140, 46), dir="down")
    sh.wire("VTGT_SENSE", (140, 46), (131, 46)); sh.port("VTGT_SENSE", (131, 46), "output", stub=0, dir="left")


# ---------------------------------------------------------------- [8] Target connectors (A3)
def connectors(sh):
    sh.frame(0, 0, 40, 46, "ESD at the target port (TPD4E1U06)")
    for i, lines in enumerate((("T_SWCLK", "T_SWDIO", "T_TX", "T_SWO"), ("T_NRST", "T_RX", "T_ESP_EN", "T_ESP_IO0"))):
        E = sh.part("U", "hwkit:TPD4E1U06", "TPD4E1U06", FP["sc70_6"], at=(28, 10 + 18 * i), LCSC=LCSC["tpd"], MPN="TPD4E1U06DCKR", _text=(0, -9.0),
                    pins={"IO1": lines[0], "IO2": lines[1], "IO3": lines[2], "IO4": lines[3], "GND": "GND_T", "NC": NC})
        for k, n in enumerate(("IO1", "IO2", "IO3", "IO4")): sh.port(lines[k], E[n], "bidirectional" if lines[k] == "T_SWDIO" else ("output" if lines[k] in ("T_RX", "T_SWO") else "input"), stub=12)
    sh.note("DESIGN", "One clamp per line, at the connectors; no VCC pin, so a dead target is never back-powered.", (2, 39), w=36)

    sh.frame(0, 50, 40, 84, "Test points (bottom side)")
    for i, n in enumerate(("T_SWCLK", "T_SWDIO", "T_NRST", "T_TX", "T_RX", "T_SWO")):
        y = 55 + 4 * i; sh.label(n, (5, y), stub=0, dir="left"); sh.wire(n, (5, y), (16, y)); tp(sh, n, (16, y))
    tv = tp(sh, "VTGT", (30, 59)); sh.wire("VTGT", tv["1"], (26, 59), (26, 56)); sh.power("VTGT", (26, 56)); tp(sh, "GND_T", (30, 67))

    sh.frame(44, 0, 96, 38, "STDC14: ST-LINK V3 / Cortex debug, 1.27 mm (optional)")
    st = {"1": NC, "2": NC, "9": NC, "10": NC, "3": "VTGT", "4": "T_SWDIO", "5": "GND_T", "6": "T_SWCLK", "7": "GND_T", "8": "T_SWO", "11": "GND_T", "12": "T_NRST", "13": "T_TX", "14": "T_RX"}
    J = sh.part("J", "Connector:Conn_ST_STDC14", "STDC14", FP["stdc14"], at=(78, 18), mirror="y", MPN="Samtec FTSH-107-01-L-DH (DigiKey)", _text=(13.0, -19.0), pins=st)
    ground_pair(sh, J["5"], J["11"], "GND_T")
    sh.note("DESIGN", "Pins 13/14 are VCP_RX/VCP_TX of the target: the probe's TX goes to 13.", (46, 31), w=48)

    sh.frame(44, 42, 96, 84, "Hobby header 1x7, 2.54 mm (always fitted)")
    H = sh.part("J", "Connector_Generic:Conn_01x07", "HOBBY 1x7", FP["hobby7"], at=(80, 58), MPN="DigiKey bulk, hand-soldered", _text=(0, -12.5),
                pins={"Pin_1": "VTGT", "Pin_2": "GND_T", "Pin_3": "T_SWDIO", "Pin_4": "T_SWCLK", "Pin_5": "T_NRST", "Pin_6": "T_TX", "Pin_7": "T_RX"})
    sh.wire("VTGT", H["Pin_1"], (70, 55), (70, 53)); sh.power("VTGT", (70, 53))
    sh.wire("GND_T", H["Pin_2"], (68, 56), (68, 63)); sh.power("GND_T", (68, 63))
    sh.note("DESIGN", "Pin order: VTGT, GND, SWDIO, SWCLK, NRST, TX, RX (TX = probe output).", (46, 70), w=48)

    sh.frame(100, 0, 150, 30, "ESP-Prog 2x3, 1.27 mm (optional)")
    P = sh.part("J", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog 2x3", FP["esp6"], at=(124, 14), MPN="Samtec FTSH-103-01-L-DH (DigiKey)", _text=(1.3, -7.5),
                pins={"Pin_1": "T_ESP_EN", "Pin_2": "VTGT", "Pin_3": "T_RX", "Pin_4": "GND_T", "Pin_5": "T_TX", "Pin_6": "T_ESP_IO0"})
    sh.wire("VTGT", P["Pin_2"], (128, 13), (128, 11)); sh.power("VTGT", (128, 11))
    sh.wire("GND_T", P["Pin_4"], (136, 14), (136, 17)); sh.power("GND_T", (136, 17))
    sh.note("DESIGN", "Espressif ESP-Prog program header: 3 TXD and 5 RXD are named from the ESP32.", (102, 21), w=46)

    sh.frame(100, 34, 150, 84, "Telemetry JST-GH 6, Pixhawk DS-009 (optional)")
    G = sh.part("J", "Connector_Generic_MountingPin:Conn_01x06_MountingPin", "JST-GH 6", FP["jstgh6"], at=(142, 54), LCSC=LCSC["gh6"], MPN="JST SM06B-GHS-TB", _text=(0, -9.5),
                pins={"Pin_1": "GH6_5V", "Pin_2": "GH6_P2", "Pin_3": "GH6_P3", "Pin_4": NC, "Pin_5": NC, "Pin_6": "GND_T", "MountPin": "GND_T"})
    j2 = sh.part("JP", "Jumper:SolderJumper_3_Bridged12", "RX/TX", FP["jp3"], at=(124, 53), rot=90, _text=(-4.6, -0.6), pins={"A": "T_RX", "C": "GH6_P2", "B": "T_TX"})
    j3 = sh.part("JP", "Jumper:SolderJumper_3_Bridged12", "TX/RX", FP["jp3"], at=(112, 60), rot=90, _text=(-4.6, -0.6), pins={"A": "T_TX", "C": "GH6_P3", "B": "T_RX"})
    for j in (j2, j3):
        for k in ("A", "B"): sh.label(j[k].net, j[k], island=True)
    sh.wire("GH6_P2", j2["C"], G["Pin_2"]); sh.wire("GH6_P3", j3["C"], (132, 60), (132, 54), G["Pin_3"])
    j5 = sh.part("JP", "Jumper:SolderJumper_2_Open", "5V out", FP["jp2"], at=(130, 44), _text=(0, -4.4), pins={"A": "+5V_OUT", "B": "GH6_5V"})
    sh.wire("+5V_OUT", j5["A"], (126, 44), (126, 41)); sh.power("+5V_OUT", (126, 41)); sh.wire("GH6_5V", j5["B"], (138, 44), (138, 52), G["Pin_1"])
    sh.note("DESIGN", "Default: pin 2 = probe RX, pin 3 = probe TX, so a straight cable fits a flight controller's TELEM port. Cut and bridge the two 3-pad jumpers to swap. 5 V on pin 1 only when its jumper is closed.", (102, 66), w=46)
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
    Y = xtal(sh, "8MHz", "G4_OSC_IN", "G4_OSC_OUT", (122, 8), MPN="Abracon ABM3B-8.000MHZ-B2-T")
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

    sh.frame(56, 0, 100, 34, "Split termination 120 Ω, switchable")
    sh.label("CANH", (72, 5), stub=0, dir="left"); sh.wire("CANH", (72, 5), (78, 5))
    sh.R("60.4", "CANH", "CAN_TM", at=(78, 5), dir="down", fp=FP["r0805"])
    sh.R("60.4", "CAN_TM", "CAN_TSW", at=(78, 10), dir="down", fp=FP["r0805"])
    sh.wire("CAN_TM", (78, 8), (78, 9), (78, 10)); sh.wire("CAN_TM", (78, 9), (88, 9)); sh.C("4.7n 100V", "CAN_TM", "GND_T", at=(88, 9), dir="down", fp=FP["c0603"])
    S = sh.part("SW", "Switch:SW_SPDT", "TERM", FP["slide"], at=(82, 18), MPN="C&K JS102011SAQN", _text=(-7.0, 3.5), pins={"B": "CAN_TSW", "A": "CANL", "C": NC})
    sh.wire("CAN_TSW", (78, 13), (78, 18), S["B"])
    sh.wire("CANL", S["A"], (90, 17)); sh.label("CANL", (90, 17), stub=0, dir="right")
    sh.note("DESIGN", "Two 60.4 Ω with 4.7 nF to GND_T: common-mode filter. Switch off when the bus is already terminated at both ends.", (58, 25), w=40)

    sh.frame(0, 38, 52, 70, "Bus protection and test points")
    D = sh.part("D", "Power_Protection:NUP2105L", "NUP2105L", FP["sot23"], at=(14, 48), LCSC=LCSC["nup"], dnp=True, _text=(8.0, 1.0),
                pins={"1": "CANH", "2": "CANL", "3": "GND_T"})
    sh.wire("CANH", D["1"], (13, 43), (8, 43)); sh.label("CANH", (8, 43), stub=0, dir="left")
    sh.wire("CANL", D["2"], (15, 43), (20, 43)); sh.label("CANL", (20, 43), stub=0, dir="right")
    for i, n in enumerate(("CANH", "CANL")):
        y = 43 + 4 * i; sh.label(n, (30, y), stub=0, dir="left"); sh.wire(n, (30, y), (40, y)); tp(sh, n, (40, y))
    sh.note("VERIFY", "NUP2105L clamps at 24 V: DNP on 48 V builds. The TCAN1042HGV bus pins alone survive ±70 V.", (2, 60), w=48)

    sh.frame(56, 38, 100, 70, "Bus connectors: 2x JST-GH 4 (DroneCAN), terminal")
    for i in range(2):
        y = 44 + 8 * i
        J = sh.part("J", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", f"JST-GH 4 #{i + 1}", FP["jstgh4"], at=(88, y), LCSC=LCSC["gh4"], MPN="JST SM04B-GHS-TB",
                    _text=(9.0, -1.0), pins={"Pin_1": f"GH4_{i + 1}_5V", "Pin_2": "CANH", "Pin_3": "CANL", "Pin_4": "GND_T", "MountPin": "GND_T"})
        sh.label("CANH", J["Pin_2"], island=True); sh.label("CANL", J["Pin_3"], island=True)
        jp = sh.part("JP", "Jumper:SolderJumper_2_Open", f"5V #{i + 1}", FP["jp2"], at=(72, y - 1), _text=(0, -4.4), pins={"A": "+5V_OUT", "B": f"GH4_{i + 1}_5V"})
        sh.wire(f"GH4_{i + 1}_5V", jp["B"], J["Pin_1"]); sh.wire("+5V_OUT", jp["A"], (66, y - 1), (66, y - 3)); sh.power("+5V_OUT", (66, y - 3))
    J3 = sh.part("J", "Connector_Generic:Conn_01x03", "TERMINAL 3.81", FP["term3"], at=(88, 62), MPN="Phoenix 1803280", _text=(9.0, -1.0),
                 pins={"Pin_1": "CANH", "Pin_2": "CANL", "Pin_3": "GND_T"})
    sh.label("CANH", J3["Pin_1"], island=True); sh.label("CANL", J3["Pin_2"], island=True)
ORDER = ["HUB_UP_P", "HUB_UP_N", "DBG_USB_P", "DBG_USB_N", "CAN_USB_P", "CAN_USB_N",
         "DBG_SWCLK", "DBG_SWDO", "DBG_SWDI", "DBG_SWDIOEN", "DBG_TX", "DBG_RX", "DBG_SWO", "DBG_RST_B", "DBG_DTR", "DBG_RTS", "VTGT_SENSE", "PWR_ON",
         "T_SWCLK", "T_SWDIO", "T_TX", "T_SWO", "T_NRST", "T_RX", "T_ESP_EN", "T_ESP_IO0", "CAN_RX", "CAN_TX", "CAN_STB"]


def top_sheet(top, S):
    """[1] Top: the block diagram. Sheet symbols wired port to port, signal left to right, then the ground legend and the mechanical parts."""
    def sym(sh, at, w, left=()):
        ps = sorted(((p["net"], p["shape"]) for p in sh.ports), key=lambda t: ORDER.index(t[0]))
        L = [p for p in ps if p[0] in left]; R = [p for p in ps if p[0] not in left]
        pins = [(n, s, "left", 2 + 2 * i) for i, (n, s) in enumerate(L)] + [(n, s, "right", 2 + 2 * i) for i, (n, s) in enumerate(R)]
        return top.child(sh, at=at, size=(w, 2 * max(len(L), len(R), 1) + 2), pins=pins)
    top.frame(0, 0, 150, 58, "Block diagram: one USB-C in, one isolated target port out (SWD, UART, CAN FD)")
    sym(S[2], (4, 6), 18)
    s3 = sym(S[3], (32, 6), 18, left=("HUB_UP_P", "HUB_UP_N"))
    sym(S[6], (62, 6), 20, left=("DBG_USB_P", "DBG_USB_N"))
    sym(S[7], (96, 6), 20, left=[n for n in ORDER if n.startswith("DBG_") or n == "VTGT_SENSE"])
    sym(S[8], (128, 6), 18, left=[n for n in ORDER if n.startswith("T_")])
    s9 = sym(S[9], (62, 38), 20, left=("CAN_USB_P", "CAN_USB_N"))
    sym(S[10], (96, 38), 20, left=("CAN_RX", "CAN_TX", "CAN_STB"))
    sym(S[4], (4, 38), 18)
    s5 = sym(S[5], (32, 38), 18)
    for net, col in (("CAN_USB_P", 56), ("CAN_USB_N", 54)):          # drawn by hand: down the gap between the hub and the MCUs
        a = next(p for p in s3.pins if p.net == net); b = next(p for p in s9.pins if p.net == net)
        top.wire(net, a, (col, a.g[1]), (col, b.g[1]), b)
    for sy in top.syms:
        for p in sy.pins:
            if p.net == "PWR_ON": top.label("PWR_ON", p)
    top.note("DESIGN", "PWR_ON joins [5] to [6] by name: the debug MCU reads the power-out switch.", (4, 48), w=46)

    top.frame(0, 62, 74, 78, "Grounds")
    top.power("GND", (8, 65)); top.text("GND: laptop side (USB-C, upstream of the ADuM3160 and the SN6505B transformer)", (12, 66), 1.5)
    top.power("GND_T", (8, 70)); top.text("GND_T: isolated tool and target side, tied to the target's ground", (12, 71), 1.5)

    top.frame(78, 62, 150, 78, "Mechanical: M2 holes (case), fiducials")
    for i in range(4): top.part("H", "Mechanical:MountingHole", "M2", FP["m2"], at=(86 + 8 * i, 68), _text=(0, 5.0))
    for i in range(3): top.part("FID", "Mechanical:Fiducial", "Fiducial", FP["fid"], at=(120 + 8 * i, 68), _text=(0, 5.0))


def build():
    d = Design("one_port_debugger", "One-port debugger", rails=RAILS, rev="B", date="2026-12-04",
               company="Weymen Koo. Drawn by Claude (AI-generated, not yet reviewed)")
    top = d.sheet(1, "1 Top", paper="A3")
    SHEETS = [(2, "2 USB input and isolator", "A4", usb_iso), (3, "3 USB hub", "A4", hub), (4, "4 Isolated supplies", "A4", supplies), (5, "5 Powered output", "A4", power_out),
              (6, "6 Debug MCU", "A3", debug_mcu), (7, "7 Target interface", "A3", target_if), (8, "8 Target connectors", "A3", connectors),
              (9, "9 CAN MCU", "A3", can_mcu), (10, "10 CAN bus", "A3", can_bus)]
    S = {}
    for n, name, paper, fn in SHEETS:
        sh = d.sheet(n, name, paper=paper); fn(sh); S[n] = sh
    top_sheet(top, S)
    for sh in d.sheets: sh.finish()
    return d


if __name__ == "__main__":
    d = build(); out = os.path.join(HERE, "hardware"); d.write(out)
    from hwkit import look
    for sh in d.sheets:
        a = look.audit(sh)
        print(f"{sh.name}: {len(sh.parts)} parts, unrouted {sh.unrouted[:6]} ({len(sh.unrouted)}), overlaps {len(a)}")
        for x in a[:40]: print("   ", x)
