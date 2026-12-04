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
             top=[(1, "VBUS1", "power_in"), (16, "VBUS2", "power_in")], bottom=[((2, 8), "GND1", "power_in"), ((9, 15), "GND2", "power_in")], width=30.48,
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

LCSC = dict(adum="C284149", hub="C43665", rp="C2040", flash="C2904431", g431="C431633", tcan="C124014", ldo="C404027", load="C7587833", t1="C7843", t2="C15741",
            umh3n="C123008", tpd="C194628", usblc6="C7519", nup="C14486", usbc="C3025063", gh4="C189895", gh6="C133065", sn6505="C74518", tea="C5204793",
            schottky="C22624")


def tp(sh, net, at): return sh.part("TP", "Connector:TestPoint", net, FP["tp"], at=at, pins={"1": net})


def led(sh, net, at, colour, gnd="GND_T", r="1k"):
    """Active-high LED: pin - R - LED - ground (debugprobe and CANnectivity drive LEDs high)."""
    rr = sh.R(r, net, net + "_A", at=at)
    sh.two("D", "Device:LED", colour, gnd, net + "_A", at=rr[2].go(0, 3), dir="up", fp=FP["led"])


def strap(sh, pins, net, dx):
    """Tie neighbouring pins of one rail with a short bus dx grid units out, one power port at the end (no four-way points)."""
    ps = sorted(pins, key=lambda p: p.g[1]); x = ps[0].g[0] + dx; gnd = "GND" in net
    for p in ps: sh.wire(net, p, (x, p.g[1]))
    end = (x, ps[-1].g[1] + 1) if gnd else (x, ps[0].g[1] - 1)
    sh.wire(net, (x, ps[0].g[1]), (x, ps[-1].g[1])); sh.wire(net, (x, ps[-1].g[1] if gnd else ps[0].g[1]), end); sh.power(net, end)


def cap_row(sh, rail, gnd, x, y, vals, near=None):
    for i, v in enumerate(vals):
        sh.C(v, rail, gnd, at=(x + 4 * i, y), fp=FP["c0603"] if "u" in v and v not in ("1u",) else FP["c0402"], near=near)


# ---------------------------------------------------------------- sheet 2: USB, isolator, hub
def usb_iso_hub(sh):
    J = B.usb_c_device(sh, x=10, y=26, ports=False)
    J.props.update(LCSC=LCSC["usbc"], MPN="GCT USB4105-GF-A-060"); J.fp = FP["usbc"]
    for q in sh.parts:
        if q.value == "USBLC6-2SC6": q.props["LCSC"] = LCSC["usblc6"]
    sh.C("10u", "VBUS", "GND", at=(26, 14), fp=FP["c0805"]); tp(sh, "VBUS", (36, 60))
    U = sh.part("U", "hwkit:ADuM3160", "ADUM3160BRWZ-RL", FP["soic16w"], at=(62, 30), LCSC=LCSC["adum"],
                pins={"UD+": "ISO_UD_P", "UD-": "ISO_UD_N", "PDEN": "ISO_VDD1", "SPU": "ISO_VDD1", "VDD1": "ISO_VDD1", "VBUS1": "VBUS", "GND1": "GND",
                      "DD+": "ISO_DD_P", "DD-": "ISO_DD_N", "PIN": "ISO_VDD2", "SPD": "ISO_VDD2", "VDD2": "ISO_VDD2", "VBUS2": "+5V_T", "GND2": "GND_T"})
    sh.R("24 1%", "USB_D_P", "ISO_UD_P", at=(44, 24), dir="right"); sh.R("24 1%", "USB_D_N", "ISO_UD_N", at=(44, 28), dir="right")
    sh.C("100n", "VBUS", "GND", at=(52, 14), near=("U", "VBUS1")); sh.C("1u", "VBUS", "GND", at=(48, 14), near=("U", "VBUS1"))
    sh.C("100n", "ISO_VDD1", "GND", at=(46, 40), near=("U", "VDD1"))
    sh.C("100n", "+5V_T", "GND_T", at=(72, 14), near=("U", "VBUS2")); sh.C("1u", "+5V_T", "GND_T", at=(76, 14), near=("U", "VBUS2"))
    sh.C("100n", "ISO_VDD2", "GND_T", at=(82, 40), near=("U", "VDD2"))
    sh.R("24 1%", "ISO_DD_P", "HUB_UP_P", at=(84, 24), dir="right"); sh.R("24 1%", "ISO_DD_N", "HUB_UP_N", at=(84, 28), dir="right")
    # hub: self-powered strap (no port power switching), 2 ports, both permanently attached, no EEPROM, 6 MHz crystal + APLL
    H = sh.part("U", "Interface_USB:TUSB2036", "TUSB2036VFR", FP["lqfp32"], at=(124, 38), LCSC=LCSC["hub"],
                pins={"DP0": "HUB_DP0", "DM0": "HUB_DM0", "VCC": "+3V3_T", "GND": "GND_T", "~{RESET}": "HUB_RST_B", "EECLK": NC, "EEDATA/~{GANGED}": "+3V3_T",
                      "~{BUSPWR}": "+3V3_T", "~{OCPROT}/~{PWRSW}": "+3V3_T", "NPINT0": "GND_T", "NPINT1": "GND_T", "~{NP3}": "+3V3_T", "~{EXTMEM}": "+3V3_T",
                      "DP0PUR": "HUB_DP0PUR", "XTAL1/CLK48": "HUB_X1", "XTAL2": "HUB_X2", "MODE": "GND_T", "SUSPND": NC,
                      "~{PWRON1}": NC, "~{PWRON2}": NC, "~{PWRON3}": NC, "~{OVRCUR1}": "+3V3_T", "~{OVRCUR2}": "+3V3_T", "~{OVRCUR3}": "+3V3_T",
                      "DP1": "HUB_DP1", "DM1": "HUB_DM1", "DP2": "HUB_DP2", "DM2": "HUB_DM2", "DP3": NC, "DM3": NC})
    strap(sh, [H["~{BUSPWR}"], H["~{OCPROT}/~{PWRSW}"]], "+3V3_T", -2)
    strap(sh, [H["NPINT0"], H["NPINT1"]], "GND_T", -2)
    strap(sh, [H["EEDATA/~{GANGED}"], H["~{EXTMEM}"]], "+3V3_T", -2)
    strap(sh, [H["~{OVRCUR1}"], H["~{OVRCUR2}"], H["~{OVRCUR3}"]], "+3V3_T", 2)
    sh.R("27", "HUB_UP_P", "HUB_DP0", at=(96, 24), dir="right"); sh.R("27", "HUB_UP_N", "HUB_DM0", at=(96, 28), dir="right")
    sh.R("1.5k", "HUB_DP0PUR", "HUB_DP0", at=(104, 18))
    cap_row(sh, "+3V3_T", "GND_T", 122, 12, ("100n", "100n", "4.7u"), near=("U", "VCC"))
    sh.R("10k", "+3V3_T", "HUB_RST_B", at=(110, 12)); sh.C("1u", "HUB_RST_B", "GND_T", at=(114, 16))
    Y = sh.part("Y", "Device:Crystal_GND24", "6MHz", FP["xtal_abm8"], at=(104, 62), rot=90, MPN="6 MHz 20 pF (TBD, both sites)",
                pins={"1": "HUB_X2R", "3": "HUB_X1", "2": "GND_T", "4": "GND_T"})
    sh.R("1.5k", "HUB_X2", "HUB_X2R", at=(112, 54), dir="down")
    x1, x2, md = H["XTAL1/CLK48"], H["XTAL2"], H["MODE"]
    sh.wire("HUB_X2", x2, (112, x2.g[1]), (112, 54)); sh.wire("HUB_X1", x1, (110, x1.g[1]), (110, 54))
    sh.wire("GND_T", md, (100, md.g[1]), (100, md.g[1] + 2)); sh.power("GND_T", (100, md.g[1] + 2))
    sh.C("27p", "HUB_X1", "GND_T", at=(98, 56)); sh.C("27p", "HUB_X2R", "GND_T", at=(98, 68))
    for i, (p, n, port) in enumerate((("HUB_DP1", "HUB_P1_P", "DBG_USB_P"), ("HUB_DM1", "HUB_P1_N", "DBG_USB_N"), ("HUB_DP2", "HUB_P2_P", "CAN_USB_P"), ("HUB_DM2", "HUB_P2_N", "CAN_USB_N"))):
        yy = 28 + 6 * i
        sh.R("27", p, port, at=(150, yy), dir="right")
        sh.R("15k", p, "GND_T", at=(140 + 3 * i, 50))
        sh.port(port, (154, yy), "bidirectional", stub=3, dir="right")
    tp(sh, "+5V_T", (40, 60)); tp(sh, "GND_T", (44, 60))
    for i in range(4): sh.part("H", "Mechanical:MountingHole", "M2", B.FP["m2"], at=(10 + 5 * i, 76))
    for i in range(3): sh.part("FID", "Mechanical:Fiducial", "Fiducial", B.FP["fid"], at=(34 + 5 * i, 76))
    sh.text("Laptop side (GND) | barrier | target side (GND_T). ADuM3160 full speed: SPU/SPD high; 24 ohm 1 % series on both sides (ADI).", (6, 6), 1.5)
    sh.text("TUSB2036: self-powered strap, no power switching (OCPROT/PWRSW high), 2 ports (NP3 high), all ports removable (NPINT = 00), no EEPROM; EEDATA/GANGED tied high.", (6, 9), 1.27)
    sh.text("VERIFY: EEDATA/GANGED level (TI pin table not explicit), 6 MHz crystal part and drive resistor (TI application figure).", (6, 11.5), 1.27)


# ---------------------------------------------------------------- sheet 3: isolated supplies and powered output
def supplies(sh):
    # tool supply: SN6505B push-pull, 1:1.1, full-wave Schottky, unregulated ~5 V (TI table: 750315371 for 5 V -> 5 V, 1 A, no LDO)
    U = sh.part("U", "hwkit:SN6505B", "SN6505BDBVR", FP["sot236"], at=(22, 22), LCSC=LCSC["sn6505"],
                pins={"VCC": "VBUS", "EN": "VBUS", "CLK": "GND", "GND": "GND", "D1": "PP_A", "D2": "PP_B"})
    sh.C("10u", "VBUS", "GND", at=(12, 12), fp=FP["c0805"], near=("U", "VCC")); sh.C("100n", "VBUS", "GND", at=(16, 12), near=("U", "VCC"))
    sh.part("T", "hwkit:XFMR_750315371", "750315371", FP["xfmr"], at=(44, 22), MPN="Wurth 750315371",
            pins={"P1": "PP_A", "PCT": "VBUS", "P3": "PP_B", "S6": "SEC_A", "SCT": "GND_T", "S4": "SEC_B"})
    sh.two("D", "Device:D_Schottky", "B5819WS", "+5V_T", "SEC_A", at=(60, 18), dir="left", fp=FP["sod323"], LCSC=LCSC["schottky"])
    sh.two("D", "Device:D_Schottky", "B5819WS", "+5V_T", "SEC_B", at=(60, 26), dir="left", fp=FP["sod323"], LCSC=LCSC["schottky"])
    sh.C("10u", "+5V_T", "GND_T", at=(66, 20), fp=FP["c0805"]); sh.C("100n", "+5V_T", "GND_T", at=(70, 20))
    L = sh.part("U", "Regulator_Linear:TLV75533PDBV", "TLV75533PDBVR", FP["sot235"], at=(86, 22), LCSC=LCSC["ldo"],
                pins={"IN": "+5V_T", "EN": "+5V_T", "GND": "GND_T", "OUT": "+3V3_T", "NC": NC})
    strap(sh, [L["IN"], L["EN"]], "+5V_T", -2)
    sh.C("1u", "+5V_T", "GND_T", at=(78, 26), near=("U", "IN")); sh.C("1u", "+3V3_T", "GND_T", at=(96, 26), near=("U", "OUT"))
    tp(sh, "+3V3_T", (104, 30))
    # target supply: optional TRACO TEA 1-0505E (hand-soldered), 20 mA preload for its minimum-load spec, LDO to 3.3 V
    M = sh.part("PS", "hwkit:TEA1-0505E", "TEA 1-0505E", FP["sip7"], at=(26, 56), LCSC=LCSC["tea"], MPN="TRACO TEA 1-0505E",
                pins={"+VIN": "VBUS", "-VIN": "GND", "+VOUT": "+5V_TGT", "-VOUT": "GND_T"})
    sh.C("4.7u", "+5V_TGT", "GND_T", at=(40, 60), fp=FP["c0805"]); sh.R("270", "+5V_TGT", "GND_T", at=(44, 60), fp=FP["r0805"])
    L2 = sh.part("U", "Regulator_Linear:TLV75533PDBV", "TLV75533PDBVR", FP["sot235"], at=(60, 56), LCSC=LCSC["ldo"],
            pins={"IN": "+5V_TGT", "EN": "+5V_TGT", "GND": "GND_T", "OUT": "+3V3_TGT", "NC": NC})
    strap(sh, [L2["IN"], L2["EN"]], "+5V_TGT", -2)
    sh.C("1u", "+5V_TGT", "GND_T", at=(52, 60)); sh.C("1u", "+3V3_TGT", "GND_T", at=(70, 60))
    # powered output: one slide switch drives both load switches; reverse blocking makes a self-powered target safe
    sh.part("SW", "Switch:SW_SPDT", "POWER OUT on/off", FP["slide"], at=(84, 72), MPN="C&K JS102011SAQN", pins={"A": "+3V3_T", "B": "PWR_ON", "C": "GND_T"})
    for i, (vin, vout, flt) in enumerate((("+3V3_TGT", "VTGT", "PWR_FLT3_B"), ("+5V_TGT", "+5V_OUT", "PWR_FLT5_B"))):
        y = 52 + 16 * i
        sh.part("U", "hwkit:TPS22950", "TPS22950CDDCR", FP["sot236"], at=(104, y), LCSC=LCSC["load"],
                pins={"VIN": vin, "ON": "PWR_ON", "ILIM": f"ILIM{i + 1}", "GND": "GND_T", "VOUT": vout, "~{FLT}": flt})
        sh.R("2.21k 1%", f"ILIM{i + 1}", "GND_T", at=(96, y + 6))
        sh.R("100k", "+3V3_T", flt, at=(118, y - 6)); tp(sh, flt, (124, y))
        sh.C("1u", vin, "GND_T", at=(94, y - 6)); sh.C("1u", vout, "GND_T", at=(120, y + 6))
    sh.port("PWR_ON", next(q for q in sh.parts if q.value == "POWER OUT on/off")["B"], "output", stub=4)
    led(sh, "VTGT", (132, 52), "green")
    for i, n in enumerate(("+5V_TGT", "+3V3_TGT", "VTGT", "+5V_OUT")): tp(sh, n, (130 + 7 * i, 80))
    sh.text("Tool supply (always fitted): SN6505B + Wurth 750315371 1:1.1 + Schottky full-wave, ~5 V unregulated, TLV75533 to 3.3 V. ~200 mA worst.", (6, 6), 1.5)
    sh.text("Target supply (optional, hand-soldered from DigiKey): TRACO TEA 1-0505E, 1 W, 200 mA. 270 ohm preload = its 10 % minimum load.", (6, 40), 1.5)
    sh.text("TPS22950C: limit set by ILIM, 2.21 k = 0.5 A (lowest for the C part); the module's own 200 mA short-circuit limit is the real one.", (6, 43), 1.27)
    sh.text("VERIFY: transformer pin map (inferred from Wurth drawing labels); TEA 1E no-load voltage vs TPS22950 VIN 5.5 V max.", (6, 86), 1.27)


# ---------------------------------------------------------------- sheet 4: debug MCU (RP2040 + debugprobe)
DBG = {"GPIO1": "DBG_RST_B", "GPIO4": "DBG_TX", "GPIO5": "DBG_RX", "GPIO9": "DBG_RTS", "GPIO10": "DBG_DTR", "GPIO11": "PWR_ON",
       "GPIO12": "DBG_SWDIOEN", "GPIO13": "DBG_SWCLK", "GPIO14": "DBG_SWDO", "GPIO15": "DBG_SWDI", "GPIO17": "DBG_SWO",
       "GPIO18": "LED_USB", "GPIO19": "LED_DAP", "GPIO20": "LED_RUN", "GPIO21": "LED_RX", "GPIO22": "LED_TX", "GPIO26_ADC0": "VTGT_SENSE"}


def debug_mcu(sh):
    pins = {"IOVDD": "+3V3_T", "USB_VDD": "+3V3_T", "ADC_AVDD": "+3V3_T", "VREG_IN": "+3V3_T", "VREG_VOUT": "+1V1_T", "DVDD": "+1V1_T", "GND": "GND_T",
            "TESTEN": "GND_T", "XIN": "RP_XIN", "XOUT": "RP_XOUT", "RUN": "RP_RUN", "SWCLK": "RP_SWCLK", "SWD": "RP_SWDIO", "USB_DM": "RP_USB_N", "USB_DP": "RP_USB_P",
            "QSPI_SS": "QSPI_SS", "QSPI_SCLK": "QSPI_SCLK", "QSPI_SD0": "QSPI_SD0", "QSPI_SD1": "QSPI_SD1", "QSPI_SD2": "QSPI_SD2", "QSPI_SD3": "QSPI_SD3"}
    for p in K.pins(K.libsym("MCU_RaspberryPi:RP2040")):
        if p["name"].startswith("GPIO"): pins[p["name"]] = DBG.get(p["name"], NC)
    U = sh.part("U", "MCU_RaspberryPi:RP2040", "RP2040", FP["qfn56"], at=(80, 56), LCSC=LCSC["rp"], pins=pins)
    cap_row(sh, "+3V3_T", "GND_T", 44, 16, ("100n", "100n", "100n", "100n", "100n", "100n", "100n", "4.7u"), near=("U", "IOVDD"))
    cap_row(sh, "+1V1_T", "GND_T", 80, 16, ("100n", "100n", "1u"), near=("U", "DVDD"))
    # 12 MHz crystal, 1 k series on XOUT (RP2040 hardware design guide)
    sh.part("Y", "Device:Crystal_GND24", "12MHz", FP["xtal_abm8"], at=(58, 72), rot=90, MPN="Abracon ABM8-272-T3",
            pins={"1": "RP_XOUT_R", "3": "RP_XIN", "2": "GND_T", "4": "GND_T"}, near=("U", "XIN"))
    sh.R("1k", "RP_XOUT", "RP_XOUT_R", at=(66, 78), dir="left")
    sh.C("15p", "RP_XIN", "GND_T", at=(52, 66)); sh.C("15p", "RP_XOUT_R", "GND_T", at=(54, 78))
    sh.R("10k", "+3V3_T", "RP_RUN", at=(62, 30)); sh.C("100n", "RP_RUN", "GND_T", at=(58, 34))
    tp(sh, "RP_RUN", (54, 34)); tp(sh, "RP_SWCLK", (64, 90)); tp(sh, "RP_SWDIO", (68, 90))
    sh.R("27", "RP_USB_P", "DBG_USB_P", at=(40, 40), dir="left"); sh.R("27", "RP_USB_N", "DBG_USB_N", at=(40, 46), dir="left")
    dp, dm = U["USB_DP"], U["USB_DM"]
    sh.wire("RP_USB_P", dp, (60, dp.g[1]), (60, 40), (40, 40)); sh.wire("RP_USB_N", dm, (58, dm.g[1]), (58, 46), (40, 46))
    sh.port("DBG_USB_P", (30, 40), "bidirectional", stub=3, dir="left"); sh.port("DBG_USB_N", (30, 46), "bidirectional", stub=3, dir="left")
    # flash and BOOTSEL (pull QSPI_SS low at reset = USB boot ROM)
    sh.part("U", "hwkit:GD25Q16E", "GD25Q16ETIGR", FP["soic8"], at=(40, 58), mirror="y", LCSC=LCSC["flash"],
            pins={"~{CS}": "QSPI_SS", "SCLK": "QSPI_SCLK", "SI/IO0": "QSPI_SD0", "SO/IO1": "QSPI_SD1", "~{WP}/IO2": "QSPI_SD2", "~{HOLD}/IO3": "QSPI_SD3", "VCC": "+3V3_T", "VSS": "GND_T"})
    sh.C("100n", "+3V3_T", "GND_T", at=(32, 50), near=("U", "VCC"))
    sh.R("10k", "+3V3_T", "QSPI_SS", at=(48, 50))
    sh.R("1k", "QSPI_SS", "BOOTSEL", at=(24, 60), dir="down")
    sh.part("SW", "Switch:SW_Push", "BOOTSEL", FP["tact"], at=(24, 72), MPN="Alps SKRTLAE010", pins={"1": "BOOTSEL", "2": "GND_T"})
    # reset pull-up: debugprobe releases reset by making GPIO1 an input; 10 k beats the internal pull-down at boot
    sh.R("10k", "+3V3_T", "DBG_RST_B", at=(104, 36))
    sh.R("100k", "DBG_SWDIOEN", "GND_T", at=(110, 40))
    for i, (net, col) in enumerate((("LED_USB", "green"), ("LED_DAP", "blue"), ("LED_RUN", "yellow"), ("LED_RX", "green"), ("LED_TX", "red"))):
        led(sh, net, (126 + 5 * i, 64), col)
    for net, shape in (("DBG_RST_B", "output"), ("DBG_TX", "output"), ("DBG_RX", "input"), ("DBG_RTS", "output"), ("DBG_DTR", "output"), ("PWR_ON", "input"),
                       ("DBG_SWDIOEN", "output"), ("DBG_SWCLK", "output"), ("DBG_SWDO", "output"), ("DBG_SWDI", "bidirectional"), ("DBG_SWO", "input"), ("VTGT_SENSE", "input")):
        pin = next(p for p in U.pins if p.net == net)
        sh.port(net, pin, shape, stub=4)
    sh.text("debugprobe board file: PROBE_IO_OEN, PROBE_PIN_OFFSET 12 (GP12 SWDIOEN, GP13 SWCLK, GP14 SWDO, GP15 SWDI), RESET GP1, UART1 GP4/GP5, RTS GP9, DTR GP10.", (6, 100), 1.5)
    sh.text("GP17 SWO (UART0 RX, future), GP11 power switch sense, GP26 VTGT sense (1:2), GP18-22 LEDs. SWDO reaches the SWDIO node through 1 k so it can never fight the translator.", (6, 103), 1.27)
    sh.text("VERIFY: SWDIOEN polarity vs SN74LVC1T45 DIR (high = A to B); invert in the board file if needed. GD25Q16E: boot2 must set QE with 01h + 2 bytes.", (6, 106), 1.27)


# ---------------------------------------------------------------- sheet 5: target interface and connectors
def target_if(sh):
    x0 = 30
    for i, (lib, val, pins, at) in enumerate((
        ("Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45DCUR", {"A1": "DBG_SWCLK", "A2": "DBG_TX", "B1": "T_SWCLK_B", "B2": "T_TX_B", "DIR": "+3V3_T"}, (x0, 20)),
        ("Logic_LevelTranslator:SN74LVC2T45DCUR", "SN74LVC2T45DCUR", {"A1": "DBG_RX", "A2": "DBG_SWO", "B1": "T_RX_B", "B2": "T_SWO_B", "DIR": "GND_T"}, (x0, 40)),
        ("Logic_LevelTranslator:SN74LVC1T45DBV", "SN74LVC1T45DBVR", {"A": "DBG_SWDI", "B": "T_SWDIO_B", "DIR": "DBG_SWDIOEN"}, (x0, 60)))):
        pins.update({"VCCA": "+3V3_T", "VCCB": "VTGT", "GND": "GND_T"})
        sh.part("U", lib, val, FP["vssop8"] if "2T45" in val else FP["sot236"], at=at, LCSC=LCSC["t2" if "2T45" in val else "t1"], pins=pins)
        sh.C("100n", "+3V3_T", "GND_T", at=(at[0] - 10, at[1] - 10)); sh.C("100n", "VTGT", "GND_T", at=(at[0] + 10, at[1] - 10))
    for net, shape in (("DBG_SWCLK", "input"), ("DBG_TX", "input"), ("DBG_RX", "output"), ("DBG_SWO", "output"), ("DBG_SWDI", "bidirectional"), ("DBG_SWDIOEN", "input")):
        pin = next(p for q in sh.parts if q.ref.startswith("U") for p in q.pins if p.net == net)
        sh.port(net, pin, shape, stub=6)
    sh.R("1k", "DBG_SWDO", "DBG_SWDI", at=(12, 66), dir="right")
    sh.port("DBG_SWDO", (12, 66), "input", stub=3, dir="left")
    for i, (a, b) in enumerate((("T_SWCLK_B", "T_SWCLK"), ("T_TX_B", "T_TX"), ("T_RX_B", "T_RX"), ("T_SWO_B", "T_SWO"), ("T_SWDIO_B", "T_SWDIO"))):
        sh.R("47", a, b, at=(52, 16 + 9 * i), dir="right")
    sh.R("100k", "T_SWCLK", "GND_T", at=(64, 14)); sh.R("100k", "VTGT", "T_SWDIO", at=(68, 14))
    sh.R("100k", "VTGT", "T_RX", at=(72, 14)); sh.R("100k", "VTGT", "T_SWO", at=(76, 14))
    # reset: two-stage open collector (UMH3N), non-inverting: GPIO1 low -> NRST low; safe for 1.8 to 5 V targets
    sh.part("Q", "hwkit:UMH3N", "UMH3NTN", FP["sc70_6"], at=(40, 76), LCSC=LCSC["umh3n"],
            pins={"B1": "DBG_RST_B", "E1": "GND_T", "C1": "RST_INV", "B2": "RST_INV", "E2": "GND_T", "C2": "T_NRST_Q"})
    sh.port("DBG_RST_B", (30, 76), "input", stub=3, dir="left")
    sh.R("10k", "+3V3_T", "RST_INV", at=(50, 70)); sh.R("100", "T_NRST_Q", "T_NRST", at=(54, 80), dir="right")
    # ESP32 auto-boot: classic cross-coupled pair (Espressif dev-board schematic), DTR -> EN, RTS -> IO0
    sh.part("Q", "hwkit:UMH3N", "UMH3NTN", FP["sc70_6"], at=(40, 90), LCSC=LCSC["umh3n"],
            pins={"B1": "DBG_DTR", "E1": "DBG_RTS", "C1": "T_ESP_EN", "B2": "DBG_RTS", "E2": "DBG_DTR", "C2": "T_ESP_IO0"})
    sh.port("DBG_DTR", (30, 88), "input", stub=3, dir="left"); sh.port("DBG_RTS", (30, 92), "input", stub=3, dir="left")
    # VTGT sense and bleed
    sh.R("100k", "VTGT", "VTGT_SENSE", at=(96, 66)); sh.R("100k", "VTGT_SENSE", "GND_T", at=(96, 74))
    sh.wire("VTGT_SENSE", (96, 69), (96, 74)); sh.port("VTGT_SENSE", (96, 71), "output", stub=4, dir="left")
    # ESD at the connectors
    for i, lines in enumerate((("T_SWCLK", "T_SWDIO", "T_TX", "T_SWO"), ("T_NRST", "T_RX", "T_ESP_EN", "T_ESP_IO0"))):
        sh.part("U", "hwkit:TPD4E1U06", "TPD4E1U06DCKR", FP["sc70_6"], at=(84, 26 + 20 * i), LCSC=LCSC["tpd"],
                pins={"IO1": lines[0], "IO2": lines[1], "IO3": lines[2], "IO4": lines[3], "GND": "GND_T", "NC": NC})
    # connectors (all right-angle). Names are from the target's view where a standard says so.
    Js = []
    st = {"1": NC, "2": NC, "9": NC, "10": NC, "3": "VTGT", "4": "T_SWDIO", "5": "GND_T", "6": "T_SWCLK", "7": "GND_T", "8": "T_SWO", "11": "GND_T",
          "12": "T_NRST", "13": "T_TX", "14": "T_RX"}
    Js.append(sh.part("J", "Connector:Conn_ST_STDC14", "STDC14 (optional)", FP["stdc14"], at=(146, 22), mirror="y", MPN="Samtec FTSH-107-01-L-DH (DigiKey)", pins=st))
    hb = {"Pin_1": "VTGT", "Pin_2": "GND_T", "Pin_3": "T_SWDIO", "Pin_4": "T_SWCLK", "Pin_5": "T_NRST", "Pin_6": "T_TX", "Pin_7": "T_RX"}
    Js.append(sh.part("J", "Connector_Generic:Conn_01x07", "HOBBY 1x7 2.54 (always fitted)", FP["hobby7"], at=(146, 44), MPN="DigiKey bulk, hand-soldered", pins=hb))
    es = {"Pin_1": "T_ESP_EN", "Pin_2": "VTGT", "Pin_3": "T_RX", "Pin_4": "GND_T", "Pin_5": "T_TX", "Pin_6": "T_ESP_IO0"}
    Js.append(sh.part("J", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog 2x3 1.27 (optional)", FP["esp6"], at=(146, 60), mirror="y", MPN="Samtec FTSH-103-01-L-DH (DigiKey)", pins=es))
    gh = {"Pin_1": "GH6_5V", "Pin_2": "GH6_P2", "Pin_3": "GH6_P3", "Pin_4": NC, "Pin_5": NC, "Pin_6": "GND_T", "MountPin": "GND_T"}
    Js.append(sh.part("J", "Connector_Generic_MountingPin:Conn_01x06_MountingPin", "TELEM JST-GH 6 (optional)", FP["jstgh6"], at=(146, 78),
                      LCSC=LCSC["gh6"], MPN="JST SM06B-GHS-TB", pins=gh))
    sh.part("JP", "Jumper:SolderJumper_3_Bridged12", "GH pin 2: RX / TX", FP["jp3"], at=(122, 72), pins={"A": "T_RX", "C": "GH6_P2", "B": "T_TX"})
    sh.part("JP", "Jumper:SolderJumper_3_Bridged12", "GH pin 3: TX / RX", FP["jp3"], at=(122, 80), pins={"A": "T_TX", "C": "GH6_P3", "B": "T_RX"})
    sh.part("JP", "Jumper:SolderJumper_2_Open", "GH 5V out", FP["jp2"], at=(122, 88), pins={"A": "+5V_OUT", "B": "GH6_5V"})
    for J in Js:
        for p in J.pins:
            if p.net not in (NC, None) and p.net not in RAILS: sh.label(p.net, p, stub=3, island=True)
    for J, pin in ((Js[1], "2"), (Js[2], "4")): sh.power("GND_T", J[pin])      # middle-of-row ground: port on the pin, no stub across the next pin
    for i, n in enumerate(("T_SWCLK", "T_TX", "T_RX", "T_SWO", "T_SWDIO")): tp(sh, n, (60, 14 + 9 * i))
    tp(sh, "T_NRST", (60, 84)); tp(sh, "VTGT", (106, 66))
    sh.text("Translators: A side 3.3 V (tool), B side VTGT (1.65 to 5.5 V target). VTGT = 0 puts every B output in Hi-Z (partial power-down).", (6, 100), 1.5)
    sh.text("TX/RX are the probe's: T_TX goes to the target's RX. STDC14 13 VCP_RX / 14 VCP_TX and ESP-Prog 3 TXD / 5 RXD are named from the target.", (6, 103), 1.27)
    sh.text("TELEM GH-6 follows Pixhawk DS-009 by default (pin 2 = probe RX for a straight cable from a flight controller TX); swap with the two 3-pad jumpers.", (6, 106), 1.27)


# ---------------------------------------------------------------- sheet 6: CAN (STM32G431 + CANnectivity)
CANP = {"PB8": "CAN_RX", "PB9": "CAN_TX", "PB4": "CAN_STB", "PA11": "G4_USB_N", "PA12": "G4_USB_P", "PA15": "LED_CAN_RX", "PA0": "LED_CAN_TX", "PA1": "LED_CAN_ST",
        "PF0": "G4_OSC_IN", "PF1": "G4_OSC_OUT", "PA13": "G4_SWDIO", "PA14": "G4_SWCLK", "PG10": "G4_NRST"}


def can(sh):
    pins = {"VDD": "+3V3_T", "VDDA": "+3V3_T", "VREF+": "+3V3_T", "VBAT": "+3V3_T", "VSS": "GND_T", "VSSA": "GND_T"}
    for p in K.pins(K.libsym("MCU_ST_STM32G4:STM32G431RBTx")):
        n = p["name"]
        if n not in pins: pins[n] = CANP.get(n, NC)
    U = sh.part("U", "MCU_ST_STM32G4:STM32G431RBTx", "STM32G431RBT6", FP["lqfp64"], at=(48, 52), LCSC=LCSC["g431"], pins=pins)
    cap_row(sh, "+3V3_T", "GND_T", 26, 10, ("100n", "100n", "100n", "100n", "4.7u", "100n", "1u", "100n"), near=("U", "VDD"))
    sh.part("Y", "Device:Crystal_GND24", "8MHz", FP["xtal_abm8"], at=(18, 64), rot=90, MPN="Abracon ABM3B-8.000MHZ-B2-T", pins={"1": "G4_OSC_IN", "3": "G4_OSC_OUT", "2": "GND_T", "4": "GND_T"})
    sh.C("15p", "G4_OSC_IN", "GND_T", at=(12, 58)); sh.C("15p", "G4_OSC_OUT", "GND_T", at=(22, 72))
    sh.C("100n", "G4_NRST", "GND_T", at=(18, 84))
    for i, n in enumerate(("G4_SWDIO", "G4_SWCLK", "G4_NRST", "+3V3_T", "GND_T")): tp(sh, n, (12 + 4 * i, 92))
    sh.port("CAN_USB_P", (16, 40), "bidirectional", stub=3, dir="left"); sh.port("CAN_USB_N", (16, 44), "bidirectional", stub=3, dir="left")
    sh.R("0", "CAN_USB_P", "G4_USB_P", at=(20, 40), dir="right"); sh.R("0", "CAN_USB_N", "G4_USB_N", at=(20, 44), dir="right")
    for i, (net, col) in enumerate((("LED_CAN_RX", "green"), ("LED_CAN_TX", "red"), ("LED_CAN_ST", "blue"))): led(sh, net, (84 + 5 * i, 78), col)
    sh.R("10k", "CAN_STB", "GND_T", at=(92, 54))          # transceiver active unless firmware sets standby
    # transceiver: VCC from the 5 V tool rail, VIO 3.3 V
    T = sh.part("U", "hwkit:TCAN1042V", "TCAN1042HGVDR", FP["soic8"], at=(112, 40), LCSC=LCSC["tcan"],
                pins={"TXD": "CAN_TX", "RXD": "CAN_RX", "STB": "CAN_STB", "CANH": "CANH", "CANL": "CANL", "VCC": "+5V_T", "VIO": "+3V3_T", "GND": "GND_T"})
    sh.C("100n", "+5V_T", "GND_T", at=(104, 26), near=("U", "VCC")); sh.C("4.7u", "+5V_T", "GND_T", at=(100, 26), fp=FP["c0603"])
    sh.C("100n", "+3V3_T", "GND_T", at=(120, 26), near=("U", "VIO"))
    sh.R("60.4", "CANH", "CAN_TM", at=(134, 36), fp=FP["r0805"]); sh.R("60.4", "CAN_TM", "CAN_TSW", at=(134, 44), fp=FP["r0805"])
    sh.C("4.7n 100V", "CAN_TM", "GND_T", at=(140, 42), fp=FP["c0603"])
    sh.part("SW", "Switch:SW_SPDT", "TERM 120R on/off", FP["slide"], at=(134, 56), MPN="C&K JS102011SAQN", pins={"B": "CAN_TSW", "A": "CANL", "C": NC})
    sh.part("D", "Power_Protection:NUP2105L", "NUP2105L (DNP on 48 V builds)", FP["sot23"], at=(124, 60), LCSC=LCSC["nup"], dnp=True,
            pins={"1": "CANH", "2": "CANL", "3": "GND_T"})
    Js = []
    for i in range(2):
        Js.append(sh.part("J", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", f"CAN JST-GH 4 #{i + 1} (DroneCAN)", FP["jstgh4"], at=(150, 64 + 12 * i),
                          LCSC=LCSC["gh4"], MPN="JST SM04B-GHS-TB", pins={"Pin_1": f"GH4_{i + 1}_5V", "Pin_2": "CANH", "Pin_3": "CANL", "Pin_4": "GND_T", "MountPin": "GND_T"}))
        sh.part("JP", "Jumper:SolderJumper_2_Open", f"GH4 #{i + 1} 5V out", FP["jp2"], at=(134, 64 + 12 * i), pins={"A": "+5V_OUT", "B": f"GH4_{i + 1}_5V"})
    Js.append(sh.part("J", "Connector_Generic:Conn_01x03", "CAN terminal 3.81", FP["term3"], at=(150, 90), MPN="Phoenix 1803280",
                      pins={"Pin_1": "CANH", "Pin_2": "CANL", "Pin_3": "GND_T"}))
    for J in Js:
        for p in J.pins:
            if p.net in ("CANH", "CANL"): sh.label(p.net, p, stub=3, island=True)
    tp(sh, "CANH", (112, 60)); tp(sh, "CANL", (116, 60))
    sh.text("CANnectivity (Zephyr) board def from mks_canable_v20: FDCAN1 RX PB8 / TX PB9, USB PA11/PA12 on HSI48 + CRS. PB4 = transceiver STB.", (6, 100), 1.5)
    sh.text("PB8 is also BOOT0: CAN idles recessive (high), so a blank part boots the ST USB DFU loader. Firmware then clears nSWBOOT0.", (6, 103), 1.27)
    sh.text("TCAN1042HGV: bus pins +-70 V. NUP2105L (24 V TVS) must be left off on 48 V builds; no part on both sites clamps a 48 V bus.", (6, 106), 1.27)


def build():
    d = Design("one_port_debugger", "One-port debugger", rails=RAILS, rev="A", date="2026-12-04",
               company="Weymen Koo. Drawn by Claude (AI-generated, not yet reviewed)")
    top = d.sheet(1, "1 Top", paper="A4")
    s2 = d.sheet(2, "2 USB isolator and hub", paper="A3"); s3 = d.sheet(3, "3 Isolated supplies", paper="A3"); s4 = d.sheet(4, "4 Debug MCU", paper="A3")
    s5 = d.sheet(5, "5 Target interface", paper="A3"); s6 = d.sheet(6, "6 CAN", paper="A3")
    usb_iso_hub(s2); supplies(s3); debug_mcu(s4); target_if(s5); can(s6)
    ORDER = ["DBG_USB_P", "DBG_USB_N", "CAN_USB_P", "CAN_USB_N", "DBG_SWCLK", "DBG_SWDO", "DBG_SWDI", "DBG_SWDIOEN", "DBG_TX", "DBG_RX", "DBG_SWO",
             "DBG_RST_B", "DBG_DTR", "DBG_RTS", "VTGT_SENSE", "PWR_ON"]
    def sym(sh, at, w, side_of):
        ps = sorted(((p["net"], p["shape"]) for p in sh.ports), key=lambda t: ORDER.index(t[0]))
        L = [p for p in ps if side_of(p) == "left"]; R = [p for p in ps if side_of(p) == "right"]
        pins = [(n, s, "left", 2 + 2 * i) for i, (n, s) in enumerate(L)] + [(n, s, "right", 2 + 2 * i) for i, (n, s) in enumerate(R)]
        return top.child(sh, at=at, size=(w, 2 * max(len(L), len(R), 1) + 2), pins=pins)
    S2 = sym(s2, (6, 10), 18, lambda p: "right")
    sym(s3, (84, 40), 18, lambda p: "left")
    sym(s4, (40, 24), 18, lambda p: "left" if p[0].startswith("DBG_USB") else "right")
    sym(s5, (84, 10), 18, lambda p: "left")
    S6 = sym(s6, (40, 58), 18, lambda p: "left")
    for net, col in (("CAN_USB_P", 2.0), ("CAN_USB_N", 1.0)):      # drawn by hand: they pass inside the debug pair
        a = next(p for p in S2.pins if p.net == net); b = next(p for p in S6.pins if p.net == net)
        top.wire(net, a, (a.g[0] + col, a.g[1]), (a.g[0] + col, b.g[1]), b)
    top.text("One-port debugger rev A", (6, 4), 3.0)
    top.text("USB-C -> ADuM3160 -> TUSB2036 hub -> RP2040 debugprobe (SWD + UART) and STM32G431 CANnectivity (CAN FD), all on GND_T", (6, 7), 1.5)
    top.text("Target port: STDC14 / hobby 1x7 / ESP-Prog / JST-GH, CAN on JST-GH x2 + terminal. Isolated to a 60 V system (functional).", (6, 9.5), 1.5)
    for sh in d.sheets: sh.finish()
    return d


if __name__ == "__main__":
    d = build(); out = os.path.join(HERE, "hardware"); d.write(out)
    for sh in d.sheets:
        print(f"{sh.name}: {len(sh.parts)} parts, unrouted {sh.unrouted[:6]}{'...' if len(sh.unrouted) > 6 else ''} ({len(sh.unrouted)})")
