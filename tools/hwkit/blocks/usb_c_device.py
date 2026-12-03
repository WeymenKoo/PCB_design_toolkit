from ..draft import NC
from .. import kisym as K
from . import FP

# I/O pins of each line are stacked: the line connects to both, as the datasheet layout requires
K.box_symbol("hwkit:USBLC6-2SC6", "U", top=[((1, 6), "I/O1", "passive")], bottom=[((3, 4), "I/O2", "passive")], left=[None, None, (5, "VBUS", "passive"), None, None],
             right=[None, None, (2, "GND", "passive"), None, None], footprint="Package_TO_SOT_SMD:SOT-23-6", datasheet="https://www.st.com/resource/en/datasheet/usblc6-2.pdf")


def usb_c_device(sh, x=18, y=30, ports=True):
    """USB-C device port, USB 2.0: CC pull-downs, ESD array across the data pair, shield RC.
    Rd = 5.1 k on each CC pin (USB Type-C spec, sink). Connector pin names are KiCad's USB_C_Receptacle_USB2.0_16P;
    footprint HRO TYPE-C-31-M-12 (LCSC C165948). USBLC6-2SC6 pin numbers (1/6 I/O1, 3/4 I/O2, 2 GND, 5 VBUS) are
    those of KiCad's symbol, the same mapping pilot 1 used. Not re-read from the PDFs for this block.
    Ports: USB_D_P, USB_D_N. Rails: VBUS (with PWR_FLAG), GND."""
    J = sh.part("J", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", FP["usbc"], at=(x, y), LCSC="C165948", MPN="TYPE-C-31-M-12",
                pins={"VBUS": "VBUS", "GND": "GND", "CC1": "USB_CC1", "CC2": "USB_CC2", "D+": "USB_D_P", "D-": "USB_D_N",
                      "SBU1": NC, "SBU2": NC, "SHIELD": "USB_SHIELD"})
    sh.rail(J["A4"], (4, 0), (0, -1)); sh.flag("VBUS", J["A4"].go(2, 0))
    r2 = sh.R("5.1k", "USB_CC2", "GND", at=J["B5"].go(3, 0), dir="right", near=("J", "B5")); sh.rail(r2[2], (1, 0))
    r1 = sh.R("5.1k", "USB_CC1", "GND", at=J["A5"].go(8, -1), dir="right", near=("J", "A5")); sh.rail(r1[2], (1, 0))
    sh.wire("USB_CC1", J["A5"], J["A5"].go(1, 0), J["A5"].go(1, -1), r1[1])
    U = sh.part("U", "hwkit:USBLC6-2SC6", "USBLC6-2SC6", FP["sot236"], at=(x + 20, y + 5), LCSC="C7519", near=("J", "A6"),
                pins={"1": "USB_D_N", "6": "USB_D_N", "3": "USB_D_P", "4": "USB_D_P", "VBUS": "VBUS", "GND": "GND"})
    n, p = J["B7"], J["B6"]; ex = x + 24
    sh.wire("USB_D_N", J["A7"], J["A7"].go(2, 0), n.go(2, 0)); sh.wire("USB_D_N", n, (ex, n.g[1])); sh.wire("USB_D_N", U[1], (U[1].g[0], n.g[1]))
    sh.wire("USB_D_P", J["A6"], J["A6"].go(3, 0), p.go(3, 0)); sh.wire("USB_D_P", p, p.go(5, 0), (p.g[0] + 5, y + 10), (ex, y + 10)); sh.wire("USB_D_P", U[3], (U[3].g[0], y + 10))
    if ports:      # ports=False: the pair continues on this sheet (a hub drawn beside the connector)
        sh.port("USB_D_N", (ex, n.g[1]), "bidirectional", stub=5, dir="right"); sh.port("USB_D_P", (ex, y + 10), "bidirectional", stub=5, dir="right")
    s1 = J["S1"]; sh.wire("USB_SHIELD", s1, s1.go(0, 1), s1.go(-4, 1))
    sh.R("1M", "USB_SHIELD", "GND", at=s1.go(0, 1), near=("J", "S1")); sh.C("4.7n", "USB_SHIELD", "GND", at=s1.go(-4, 1), fp=FP["c0603"], near=("J", "S1"))
    return J
