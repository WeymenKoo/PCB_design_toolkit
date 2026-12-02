"""MPD design database: single source of truth for schematic, PCB netlist and BoM."""
from collections import OrderedDict, defaultdict
PARTS = OrderedDict(); _cnt = defaultdict(int)
FP = dict(r0402="Resistor_SMD:R_0402_1005Metric", r0805="Resistor_SMD:R_0805_2012Metric", c0402="Capacitor_SMD:C_0402_1005Metric",
          c0603="Capacitor_SMD:C_0603_1608Metric", c0805="Capacitor_SMD:C_0805_2012Metric", led="LED_SMD:LED_0603_1608Metric",
          sod323="Diode_SMD:D_SOD-323", xtal="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", tp="TestPoint:TestPoint_Pad_D1.0mm",
          sot235="Package_TO_SOT_SMD:SOT-23-5", sot236="Package_TO_SOT_SMD:SOT-23-6", sot23="Package_TO_SOT_SMD:SOT-23",
          sot223="Package_TO_SOT_SMD:SOT-223-3_TabPin2", sot89="Package_TO_SOT_SMD:SOT-89-3", soic16w="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
          spdt="Button_Switch_SMD:SW_SPDT_PCM12", tact="Button_Switch_SMD:SW_SPST_TL3342", jp="Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm")
def P(ref, lib, value, fp, sheet, pins, lcsc="", dnp=False, mpn=""):
    assert ref not in PARTS, ref
    PARTS[ref] = dict(ref=ref, lib=lib, value=value, fp=fp, sheet=sheet, pins={str(k): v for k, v in pins.items()}, lcsc=lcsc, dnp=dnp, mpn=mpn or value)
def _auto(prefix):
    _cnt[prefix] += 1; return f"{prefix}{_cnt[prefix]}"
def R(value, a, b, sheet, fp="r0402", lcsc=""): P(_auto("R"), "Device:R", value, FP[fp], sheet, {1: a, 2: b}, lcsc)
def C(value, a, b, sheet, fp="c0402", lcsc=""): P(_auto("C"), "Device:C", value, FP[fp], sheet, {1: a, 2: b}, lcsc)
def LED(color, a, k, sheet): P(_auto("D"), "Device:LED", color, FP["led"], sheet, {"A": a, "K": k})
def SCH(a, k, sheet): P(_auto("D"), "Device:D_Schottky", "B5819WS", FP["sod323"], sheet, {"A": a, "K": k}, "C22624")
def TP(net, sheet): P(_auto("TP"), "Connector:TestPoint", net, FP["tp"], sheet, {1: net})
def decap(sheet, rail, gnd, n=1, value="100n"):
    for _ in range(n): C(value, rail, gnd, sheet)
NC = "NC"

# ------------------------------------------------------------------ USB, hub, main 3V3
s = "usb"
P("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", s,
  {"VBUS": "VBUS", "GND": "GND", "CC1": "CC1", "CC2": "CC2", "D+": "USB_DP", "D-": "USB_DM", "SBU1": NC, "SBU2": NC, "SHIELD": "USB_SHIELD"}, "C165948", mpn="TYPE-C-31-M-12")
R("5.1k", "CC1", "GND", s); R("5.1k", "CC2", "GND", s); R("1M", "USB_SHIELD", "GND", s); C("4.7n", "USB_SHIELD", "GND", s, "c0603")
P("U15", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP["sot236"], s, {"I/O1": "USB_DP", "I/O2": "USB_DM", "VBUS": "VBUS", "GND": "GND"}, "C7519")
P("U1", "Interface_USB:CH334R", "CH334R", "Package_SO:QSOP-16_3.9x4.9mm_P0.635mm", s,
  {"DPU+": "USB_DP", "DMU-": "USB_DM", "DP1+": "RP_USB_DP_H", "DM1-": "RP_USB_DM_H", "DP2+": "ST_USB_DP", "DM2-": "ST_USB_DM",
   "DP3+": NC, "DM3-": NC, "DP4+": NC, "DM4-": NC, "V5": "VBUS", "VDD33": "HUB_3V3", "GND": "GND", "XI": "HUB_XI", "XO": "HUB_XO", "~{RESET}/CDP": NC}, "C4154405")
P("Y2", "Device:Crystal_GND24", "12MHz", FP["xtal"], s, {1: "HUB_XI", 3: "HUB_XO", 2: "GND", 4: "GND"}, "C9002", mpn="X322512MSB4SI")
C("2.2u", "VBUS", "GND", s, "c0603"); C("1u", "HUB_3V3", "GND", s); C("100n", "HUB_3V3", "GND", s)
P("U12", "Regulator_Linear:AMS1117-3.3", "LDL1117S33R", FP["sot223"], s, {"VI": "VBUS", "VO": "+3V3", "GND": "GND"}, "C435835")
C("2.2u", "VBUS", "GND", s, "c0603"); C("10u", "+3V3", "GND", s, "c0805"); C("100n", "+3V3", "GND", s)
R("1k", "+3V3", "LED_PWR_A", s); LED("green", "LED_PWR_A", "GND", s)
TP("VBUS", s); TP("+3V3", s); TP("GND", s)
for i in range(4): P(f"H{i+1}", "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", s, {})
for i in range(3): P(f"FID{i+1}", "Mechanical:Fiducial", "Fiducial", "Fiducial:Fiducial_1mm_Mask2mm", s, {})
TP("HUB_3V3", s)

# ------------------------------------------------------------------ debug MCU
s = "dbg_mcu"
rp = {"IOVDD": "+3V3", "DVDD": "+1V1", "VREG_IN": "+3V3", "VREG_VOUT": "+1V1", "USB_VDD": "+3V3", "ADC_AVDD": "+3V3", "GND": "GND", "TESTEN": "GND",
      "XIN": "RP_XIN", "XOUT": "RP_XOUT", "RUN": "RP_RUN", "SWCLK": "RP_SWCLK", "SWD": "RP_SWDIO", "USB_DP": "RP_USB_DP", "USB_DM": "RP_USB_DM",
      "QSPI_SS": "QSPI_SS", "QSPI_SD0": "QSPI_SD0", "QSPI_SD1": "QSPI_SD1", "QSPI_SD2": "QSPI_SD2", "QSPI_SD3": "QSPI_SD3", "QSPI_SCLK": "QSPI_SCLK",
      "GPIO0": "DBG_UART_TX", "GPIO1": "DBG_UART_RX", "GPIO2": "LED_VCP", "GPIO9": "DBG_SWDIO_IN", "GPIO10": "DBG_SWDIO_OE_N", "GPIO11": "DBG_TCK",
      "GPIO12": "DBG_TMS", "GPIO13": "DBG_TDI", "GPIO14": "DBG_TDO", "GPIO15": "DBG_NRST", "GPIO25": "LED_DAP",
      "GPIO3": "LED_DBG1", "GPIO16": "DBG_AUX1", "GPIO17": "DBG_AUX2", "GPIO22": "MCU_SYNC_RP"}
for g in list(range(4, 9)) + [18, 19, 20, 21, 23, 24]: rp[f"GPIO{g}"] = NC
for g, a in ((26, 0), (27, 1), (28, 2), (29, 3)): rp[f"GPIO{g}_ADC{a}"] = NC
P("U2", "MCU_RaspberryPi:RP2040", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", s, rp, "C2040")
R("27", "RP_USB_DP", "RP_USB_DP_H", s); R("27", "RP_USB_DM", "RP_USB_DM_H", s)
P("Y1", "Device:Crystal_GND24", "12MHz", FP["xtal"], s, {1: "RP_XIN", 3: "RP_XOUT_X", 2: "GND", 4: "GND"}, "C9002", mpn="X322512MSB4SI")
R("1k", "RP_XOUT", "RP_XOUT_X", s); C("27p", "RP_XIN", "GND", s); C("27p", "RP_XOUT_X", "GND", s)
P("U3", "Memory_Flash:W25Q32JVSS", "W25Q64JVSSIQ", "Package_SO:SOIC-8_5.23x5.23mm_P1.27mm", s,
  {"~{CS}": "QSPI_SS", "DO(IO1)": "QSPI_SD1", "IO2": "QSPI_SD2", "GND": "GND", "DI(IO0)": "QSPI_SD0", "CLK": "QSPI_SCLK", "IO3": "QSPI_SD3", "VCC": "+3V3"}, "C179171")
R("10k", "QSPI_SS", "+3V3", s); R("1k", "QSPI_SS", "BOOTSEL_SW", s)
P("SW6", "Switch:SW_Push", "BOOTSEL", FP["tact"], s, {1: "BOOTSEL_SW", 2: "GND"})
R("10k", "RP_RUN", "+3V3", s); TP("RP_RUN", s); TP("RP_SWCLK", s); TP("RP_SWDIO", s)
decap(s, "+3V3", "GND", 9); C("1u", "+3V3", "GND", s); C("1u", "+1V1", "GND", s); decap(s, "+1V1", "GND", 2)
R("1k", "LED_VCP", "LED_VCP_A", s); LED("yellow", "LED_VCP_A", "GND", s); R("1k", "LED_DAP", "LED_DAP_A", s); LED("blue", "LED_DAP_A", "GND", s)
R("470", "DBG_SWDIO_IN", "DBG_TMS", s)
for n in ("DBG_SWDIO_OE_N", "DBG_NRST", "DBG_UART_TX", "DBG_AUX1", "DBG_AUX2"): R("10k", n, "+3V3", s)
R("1k", "LED_DBG1", "LED_DBG1_A", s); LED("white", "LED_DBG1_A", "GND", s)
R("1k", "MCU_SYNC_RP", "MCU_SYNC_ST", s)
for n in ("+1V1", "DBG_TCK", "DBG_TMS", "DBG_TDO", "DBG_NRST", "DBG_UART_TX", "DBG_UART_RX"): TP(n, s)

# ------------------------------------------------------------------ debug isolation and target connectors
s = "dbg_iso"
def iso(ref, a, b, c, outd, oa, ob, oc, ind, en2):
    P(ref, "Isolator:ISO6741", "ISO6741DWR", FP["soic16w"], s, {"V_{CC1}": "+3V3", "GND1": "GND", "EN1": "+3V3", "INA": a, "INB": b, "INC": c, "OUTD": outd,
      "V_{CC2}": "VTGT", "GND2": "GND_TGT", "EN2": en2, "OUTA": oa, "OUTB": ob, "OUTC": oc, "IND": ind}, "C5216432")
    C("100n", "+3V3", "GND", s); C("100n", "VTGT", "GND_TGT", s)
iso("U5", "DBG_TCK", "DBG_TMS", "DBG_SWDIO_OE_N", "DBG_SWDIO_IN", "T_TCK_ISO", "T_TMS_ISO", "T_OE_N", "T_SWDIO", "T_EN")
iso("U6", "DBG_TDI", "DBG_NRST", "DBG_UART_TX", "DBG_TDO", "T_TDI_ISO", "T_NRST_ISO", "T_UTX_ISO", "T_TDO", "T_EN")
iso("U7", "GND", "DBG_AUX1", "DBG_AUX2", "DBG_UART_RX", "T_USB_OFF", "T_AUX1_ISO", "T_AUX2_ISO", "T_URX", "VTGT")
R("1k", "T_AUX1_ISO", "T_AUX1", s); R("1k", "T_AUX2_ISO", "T_AUX2", s)
P("Q1", "Transistor_FET:2N7002", "2N7002", FP["sot23"], s, {"G": "T_USB_OFF", "S": "GND_TGT", "D": "T_EN"}, "C8545")
R("100k", "T_EN", "VTGT", s)
P("U19", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", FP["sot235"], s, {1: "T_OE_N", 2: "T_TMS_ISO", 3: "GND_TGT", 4: "T_SWDIO_DRV", 5: "VTGT"}, "C23654")
P("U20", "74xGxx:74LVC1G07", "SN74LVC1G07DBVR", FP["sot235"], s, {1: NC, 2: "T_NRST_ISO", 3: "GND_TGT", 4: "T_NRST", 5: "VTGT"}, "C7829")
decap(s, "VTGT", "GND_TGT", 2); C("1u", "VTGT", "GND_TGT", s)
R("47", "T_SWDIO_DRV", "T_SWDIO", s); R("47", "T_TCK_ISO", "T_TCK", s); R("47", "T_TDI_ISO", "T_TDI", s); R("47", "T_UTX_ISO", "T_UTX", s)
R("100k", "T_OE_N", "VTGT", s); R("100k", "T_NRST_ISO", "VTGT", s); R("47k", "T_NRST", "VTGT", s)
R("100k", "T_SWDIO", "VTGT", s); R("100k", "T_URX", "VTGT", s); R("100k", "T_TDO", "GND_TGT", s); R("100k", "T_TCK", "GND_TGT", s)
for ref, a, b in (("U16", "T_TCK", "T_SWDIO"), ("U17", "T_TDI", "T_TDO"), ("U18", "T_NRST", "T_UTX"), ("U23", "T_URX", NC)):
    pm = {1: a, 6: a, 2: "GND_TGT", 5: "VTGT", 3: b, 4: b}
    P(ref, "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP["sot236"], s, pm, "C7519")
R("1k", "VTGT", "LED_VTGT_A", s); LED("green", "LED_VTGT_A", "GND_TGT", s)
P("SW1", "Switch:SW_SPDT", "VTGT: TARGET / PROBE", FP["spdt"], s, {"B": "VTGT", "A": "VTGT_PROBE", "C": NC})
SCH("+3V3_TGT", "VTGT_PROBE", s)
cx = {1: "VTGT", 2: "T_SWDIO", 3: "GND_TGT", 4: "T_TCK", 5: "GND_TGT", 6: "T_TDO", 7: NC, 8: "T_TDI", 9: "GND_TGT", 10: "T_NRST"}
P("J2", "Connector_Generic:Conn_02x05_Odd_Even", "Cortex Debug 10", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD", s, {f"Pin_{k}": v for k, v in cx.items()})
st = {1: NC, 2: NC, 13: "T_UTX", 14: "T_URX"}; st.update({k + 2: v for k, v in cx.items()})
P("J3", "Connector_Generic:Conn_02x07_Odd_Even", "STDC14", "Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Vertical_SMD", s, {f"Pin_{k}": v for k, v in st.items()})
fl = {1: "VTGT", 2: "GND_TGT", 3: "T_TCK", 4: "T_SWDIO", 5: "T_TDI", 6: "T_TDO", 7: "T_NRST", 8: "GND_TGT", 9: "T_UTX", 10: "T_URX", 11: "T_AUX1", 12: "T_AUX2"}
P("J4", "Connector_Generic:Conn_02x06_Odd_Even", "Flying leads", "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical", s, {f"Pin_{k}": v for k, v in fl.items()})
TP("VTGT", s); TP("GND_TGT", s); TP("T_TCK", s); TP("T_SWDIO", s)

# ------------------------------------------------------------------ CAN MCU
s = "can_mcu"
stm = {"VDD": "+3V3", "VSS": "GND", "VBAT": "+3V3", "VREF+": "+3V3", "PF0": "ST_OSC_IN", "PF1": "ST_OSC_OUT", "PF2": "ST_NRST", "PA3": "LED_RX_N", "PA4": "LED_TX_N",
       "PA11/PA9": "ST_USB_DM", "PA12/PA10": "ST_USB_DP", "PA13": "ST_SWDIO", "PA14": "ST_SWCLK_BOOT0", "PA15": "CAN1_EN_N", "PD0": "CAN1_RX", "PD1": "CAN1_TX",
       "PB0": "CAN2_RX", "PB1": "CAN2_TX", "PB2": "CAN2_EN_N", "PA8": "MCU_SYNC_ST", "PA5": "LED_DBG2_N"}
for n in "PC13 PC14 PC15 PA0 PA1 PA2 PA6 PA7 PB10 PB11 PB12 PB13 PB14 PB15 PA9/UCPD1_DBCC1 PC6 PC7 PA10/UCPD1_DBCC2 PD2 PD3 PB3 PB4 PB5 PB6 PB7 PB8 PB9".split(): stm[n] = NC
P("U4", "MCU_ST_STM32G0:STM32G0B1CBTx", "STM32G0B1CBT6", "Package_QFP:LQFP-48_7x7mm_P0.5mm", s, stm, "C2847904")
P("Y3", "Device:Crystal_GND24", "8MHz", FP["xtal"], s, {1: "ST_OSC_IN", 3: "ST_OSC_OUT", 2: "GND", 4: "GND"}, "", mpn="8 MHz 3225, CL to be fixed")
C("20p", "ST_OSC_IN", "GND", s); C("20p", "ST_OSC_OUT", "GND", s)
decap(s, "+3V3", "GND", 3); C("2.2u", "+3V3", "GND", s, "c0603"); C("100n", "ST_NRST", "GND", s)
P("SW7", "Switch:SW_Push", "BOOT0", FP["tact"], s, {1: "+3V3", 2: "ST_BOOT_SW"})
R("1k", "ST_BOOT_SW", "ST_SWCLK_BOOT0", s); R("10k", "ST_SWCLK_BOOT0", "GND", s)
R("1k", "+3V3", "LED_RX_A", s); LED("green", "LED_RX_A", "LED_RX_N", s); R("1k", "+3V3", "LED_TX_A", s); LED("red", "LED_TX_A", "LED_TX_N", s)
TP("ST_SWDIO", s); TP("ST_SWCLK_BOOT0", s); TP("ST_NRST", s)
R("1k", "+3V3", "LED_DBG2_A", s); LED("white", "LED_DBG2_A", "LED_DBG2_N", s)
for n in ("CAN1_TX", "CAN1_RX", "CAN2_TX", "CAN2_RX"): TP(n, s)
R("10k", "CAN1_EN_N", "+3V3", s); R("10k", "CAN2_EN_N", "+3V3", s)

# ------------------------------------------------------------------ CAN isolation and connectors
s = "can_iso"
for n, (ug, ui) in ((1, ("U21", "U8")), (2, ("U22", "U9"))):
    c = f"CAN{n}_"
    P(ug, "74xGxx:74LVC1G332", "SN74LVC1G332DBVR", FP["sot236"], s, {1: c + "TX", 3: c + "EN_N", 6: c + "SILENT", 4: c + "TXD_G", 5: "+3V3", 2: "GND"}, "C43368")
    C("100n", "+3V3", "GND", s)
    P(f"SW{n+1}", "Switch:SW_SPDT", f"CAN{n}: NORMAL / LISTEN", FP["spdt"], s, {"B": c + "SILENT", "A": "GND", "C": "+3V3"})
    R("100k", c + "SILENT", "+3V3", s)
    P(f"JP{n}", "Jumper:SolderJumper_2_Open", "force enable", FP["jp"], s, {"A": c + "EN_N", "B": "GND"})
    P(ui, "MPD:ISO1042DW", "ISO1042BDWR", FP["soic16w"], s, {1: "+3V3", 2: "GND", 8: "GND", 3: c + "TXD_G", 5: c + "RX", 4: NC, 6: NC, 7: NC, 14: NC,
      9: "GND_CAN", 10: "GND_CAN", 15: "GND_CAN", 11: "+5V_CAN", 16: "+5V_CAN", 12: c + "L", 13: c + "H"}, "C2671499")
    C("100n", "+3V3", "GND", s); C("100n", "+5V_CAN", "GND_CAN", s); C("2.2u", "+5V_CAN", "GND_CAN", s, "c0603")
    R("60.4", c + "H", c + "TM", s, "r0805"); R("60.4", c + "TM", c + "TSW", s, "r0805"); C("4.7n 100V", c + "TM", "GND_CAN", s, "c0603")
    P(f"SW{n+3}", "Switch:SW_SPDT", f"CAN{n}: TERM ON / OFF", FP["spdt"], s, {"B": c + "TSW", "A": c + "L", "C": NC})
    P(f"D{20+n}", "Power_Protection:NUP2105L", "TVS (not fitted)", FP["sot23"], s, {1: c + "H", 2: c + "L", 3: "GND_CAN"}, dnp=True)
P("J5", "Connector:DE9_Plug_MountingHoles", "CAN1 DB9", "Connector_Dsub:DSUB-9_Male_Horizontal_P2.77x2.84mm_EdgePinOffset4.94mm_Housed_MountingHolesOffset7.48mm", s,
  {2: "CAN1_L", 7: "CAN1_H", 3: "GND_CAN", 6: "GND_CAN", 1: NC, 4: NC, 5: NC, 8: NC, 9: NC, 0: "CAN_SHIELD"})
R("1M", "CAN_SHIELD", "GND_CAN", s); C("4.7n 100V", "CAN_SHIELD", "GND_CAN", s, "c0603")
P("J8", "Connector_Generic:Conn_01x03", "CAN1", "Connector_Phoenix_MC:PhoenixContact_MC_1,5_3-G-3.5_1x03_P3.50mm_Horizontal", s, {"Pin_1": "CAN1_H", "Pin_2": "CAN1_L", "Pin_3": "GND_CAN"})
for j in ("J6", "J7"):
    P(j, "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "CAN2 JST-GH", "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", s,
      {"Pin_1": NC, "Pin_2": "CAN2_H", "Pin_3": "CAN2_L", "Pin_4": "GND_CAN", "MountPin": "GND_CAN"}, "C20584968", mpn="SM04B-GHS-TB")
P("J9", "Connector_Generic:Conn_01x03", "CAN2", "Connector_Phoenix_MC:PhoenixContact_MC_1,5_3-G-3.5_1x03_P3.50mm_Horizontal", s, {"Pin_1": "CAN2_H", "Pin_2": "CAN2_L", "Pin_3": "GND_CAN"})
R("2.2k", "+5V_CAN", "LED_CAN_A", s); LED("green", "LED_CAN_A", "GND_CAN", s); TP("+5V_CAN", s); TP("GND_CAN", s)
for n in ("CAN1_H", "CAN1_L", "CAN2_H", "CAN2_L"): TP(n, s)

# ------------------------------------------------------------------ isolated power
s = "iso_pwr"
def pp(ud, t, pa, pb, sa, sb, vsec, gnd):
    P(ud, "Power_Management:SN6505BDBV", "SN6505BDBVR", FP["sot236"], s, {"VCC": "VBUS", "GND": "GND", "EN": "VBUS", "CLK": "GND", "D1": pa, "D2": pb}, "C74518")
    P(t, "MPD:XFMR_PP_1CT_1CT", "760390014", "MPD:Transformer_Wuerth_760390014", s, {1: pa, 2: "VBUS", 3: pb, 6: sa, 5: gnd, 4: sb}, mpn="Wurth 760390014")
    C("2.2u", "VBUS", "GND", s, "c0603"); C("100n", "VBUS", "GND", s)
    SCH(sa, vsec, s); SCH(sb, vsec, s); C("10u 25V", vsec, gnd, s, "c0805"); C("100n", vsec, gnd, s)
pp("U10", "T1", "PP1_A", "PP1_B", "SEC1_A", "SEC1_B", "VSEC_CAN", "GND_CAN")
P("U13", "Regulator_Linear:AMS1117-3.3", "LDL1117S50R", FP["sot223"], s, {"VI": "VSEC_CAN", "VO": "+5V_CAN", "GND": "GND_CAN"}, "C970558")
C("10u", "+5V_CAN", "GND_CAN", s, "c0805"); C("100n", "+5V_CAN", "GND_CAN", s)
pp("U11", "T2", "PP2_A", "PP2_B", "SEC2_A", "SEC2_B", "VSEC_TGT", "GND_TGT")
R("10", "VSEC_TGT", "LIM_E", s, "r0805")
P("Q2", "Transistor_BJT:BCX53", "BCX53-16", FP["sot89"], s, {"E": "LIM_E", "B": "LIM_B", "C": "VLIM_TGT"})
P("Q3", "Transistor_BJT:MMBT3906", "MMBT3906", FP["sot23"], s, {"E": "VSEC_TGT", "B": "LIM_E", "C": "LIM_B"})
R("2.2k", "LIM_B", "GND_TGT", s); C("1u", "VLIM_TGT", "GND_TGT", s, "c0603")
P("U14", "Regulator_Linear:AMS1117-3.3", "LDL1117S33R", FP["sot223"], s, {"VI": "VLIM_TGT", "VO": "+3V3_TGT", "GND": "GND_TGT"}, "C435835")
C("10u", "+3V3_TGT", "GND_TGT", s, "c0805"); C("100n", "+3V3_TGT", "GND_TGT", s)
TP("VSEC_CAN", s); TP("VSEC_TGT", s); TP("+3V3_TGT", s)

SHEETS = [("usb", "USB, hub, 3V3"), ("dbg_mcu", "Debug MCU (RP2040)"), ("dbg_iso", "Debug isolation and target connectors"),
          ("can_mcu", "CAN MCU (STM32G0B1)"), ("can_iso", "CAN isolation and connectors"), ("iso_pwr", "Isolated power")]
def nets():
    n = defaultdict(list)
    for p in PARTS.values():
        for pin, net in p["pins"].items():
            if net != NC: n[net].append((p["ref"], pin))
    return n
if __name__ == "__main__":
    n = nets(); print(len(PARTS), "parts,", len(n), "nets")
    print("single-pin nets:", sorted(k for k, v in n.items() if len(v) < 2))
