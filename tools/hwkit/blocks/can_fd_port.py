from ..draft import NC
from .. import kisym as K
from . import FP

K.box_symbol("hwkit:TJA1051T-3", "U", left=[(1, "TXD", "input"), (4, "RXD", "output"), (8, "S", "input")],
             right=[(7, "CANH", "bidirectional"), (6, "CANL", "bidirectional")], top=[(3, "VCC", "power_in"), (5, "VIO", "power_in")],
             bottom=[(2, "GND", "power_in")], footprint=FP["soic8"], datasheet="https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf")
K.box_symbol("hwkit:DE9_CAN", "J", left=[(7, "CAN_H", "passive"), (2, "CAN_L", "passive")],
             right=[(1, "1", "no_connect"), (4, "4", "no_connect"), (5, "5", "no_connect"), (8, "8", "no_connect"), (9, "9", "no_connect")],
             bottom=[(3, "GND", "passive"), (6, "GND", "passive"), (0, "SHELL", "passive")], footprint=FP["de9"])


def can_fd_port(sh, x=40, y=30):
    """Non-isolated CAN FD port: TJA1051T/3, listen-only switch, switchable split termination, DE-9 and JST-GH.
    Sources: NXP TJA1051 datasheet rev. 9 table 3 (1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 S; S high =
    silent, internal pull-down; TXD pull-up to VIO), limiting values (bus pins +-58 V, VCC 4.5-5.5 V, VIO 2.8-5.5 V,
    5 Mbit/s), read this session. DE-9 pins 2 CAN_L, 7 CAN_H, 3 and 6 GND: same as candleLight FD (its README) and CiA 303-1.
    JST-GH 1 VCC (not fed), 2 CAN_H, 3 CAN_L, 4 GND and the split termination 2 x 60.4 ohm + 4.7 nF are carried over
    from pilot 1 and not re-read: confirm the JST-GH order against the DroneCAN connector standard before ordering.
    TVS footprint not fitted: a 24 V part would conduct if the bus is mis-wired to a 14S pack (decision log 16).
    Ports: CAN_TX (in), CAN_RX (out), CAN_S_MCU (in, low = normal). Rails: VBUS (5 V), +3V3, GND."""
    U = sh.part("U", "hwkit:TJA1051T-3", "TJA1051T/3", FP["soic8"], at=(x, y), LCSC="C38695", MPN="TJA1051T/3/1J",
                pins={"TXD": "CAN_TX", "RXD": "CAN_RX", "S": "CAN_S", "CANH": "CAN_H", "CANL": "CAN_L", "VCC": "VBUS", "VIO": "+3V3", "GND": "GND"})
    top = U["VCC"].g[1] - 5
    sh.wire("VBUS", U["VCC"], (U["VCC"].g[0], top), (x - 13, top)); sh.power("VBUS", (x - 13, top))
    sh.C("100n", "VBUS", "GND", at=(x - 5, top), near=("U", "VCC")); sh.C("2.2u", "VBUS", "GND", at=(x - 9, top), fp=FP["c0603"], near=("U", "VCC"))
    sh.wire("+3V3", U["VIO"], (U["VIO"].g[0], top), (x + 9, top)); sh.power("+3V3", (x + 9, top))
    sh.C("100n", "+3V3", "GND", at=(x + 5, top), near=("U", "VIO"))
    sh.port("CAN_TX", U["TXD"], "input", stub=8); sh.port("CAN_RX", U["RXD"], "output", stub=8)
    # silent-mode control: MCU through 1k, pulled up so the port listens until firmware enables it; switch forces listen-only
    s = U["S"]; sx, sy = s.g
    sh.wire("CAN_S", s, (sx - 2, sy), (sx - 2, sy + 10), (sx + 1, sy + 10))
    r = sh.R("1k", "CAN_S_MCU", "CAN_S", at=(sx - 5, sy + 5), dir="right")
    sh.wire("CAN_S_MCU", r[1], (sx - 8, sy + 5)); pu = sh.R("10k", "+3V3", "CAN_S_MCU", at=(sx - 8, sy + 2)); sh.power("+3V3", pu[1])
    sh.port("CAN_S_MCU", (sx - 8, sy + 5), "input", stub=4, dir="left")
    sw = sh.part("SW", "Switch:SW_SPDT", "LISTEN/NORMAL", FP["spdt"], at=s.go(3, 10), pins={"B": "CAN_S", "A": "+3V3", "C": NC})
    # bus side: CAN_H along the top, CAN_L along the bottom, shunt parts between them
    h, l = U["CANH"], U["CANL"]; lo = h.g[1] + 14; end = x + 58
    sh.wire("CAN_H", h, (end, h.g[1])); sh.wire("CAN_L", l, l.go(2, 0), (l.g[0] + 2, lo), (end, lo))
    tx = x + 18
    r1 = sh.R("60.4", "CAN_H", "CAN_TM", at=(tx, h.g[1]), fp=FP["r0805"]); r2 = sh.R("60.4", "CAN_TM", "CAN_TSW", at=r1[2], fp=FP["r0805"])
    sh.wire("CAN_TM", r1[2], r1[2].go(4, 0)); sh.C("4.7n", "CAN_TM", "GND", at=r1[2].go(4, 0), fp=FP["c0603"])
    t = sh.part("SW", "Switch:SW_SPDT", "TERM ON/OFF", FP["spdt"], at=r2[2].go(0, 2), rot=270, pins={"B": "CAN_TSW", "A": "CAN_L", "C": NC}, _text="left")
    sh.wire("CAN_L", t["A"], (t["A"].g[0], lo))
    d = sh.part("D", "Power_Protection:NUP2105L", "NUP2105L", FP["sot23"], at=(x + 30, h.g[1] + 6), dnp=True, pins={"1": "CAN_H", "2": "CAN_L", "3": "GND"}, _text="left")
    sh.wire("CAN_H", d[1], (d[1].g[0], h.g[1])); sh.wire("CAN_L", d[2], d[2].go(0, -1), d[2].go(3, -1), (d[2].g[0] + 3, lo))
    sh.part("TP", "Connector:TestPoint", "CAN_H", FP["tp"], at=(x + 38, h.g[1]), pins={"1": "CAN_H"})
    sh.part("TP", "Connector:TestPoint", "CAN_L", FP["tp"], at=(x + 38, lo), pins={"1": "CAN_L"})
    j = sh.part("J", "hwkit:DE9_CAN", "DE-9 plug (CiA 303-1)", FP["de9"], at=(x + 50, h.g[1] + 7),
                pins={"CAN_H": "CAN_H", "CAN_L": "CAN_L", "3": "GND", "6": "GND", "SHELL": "GND", "1": NC, "4": NC, "5": NC, "8": NC, "9": NC})
    g = sh.part("J", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "JST-GH DroneCAN", FP["jstgh4"], at=(x + 64, h.g[1] + 7), LCSC="C20584968", _text="above", MPN="SM04B-GHS-TB",
                pins={"Pin_1": NC, "Pin_2": "CAN_H", "Pin_3": "CAN_L", "Pin_4": "GND", "MountPin": "GND"})
    return U
