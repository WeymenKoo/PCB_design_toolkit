from ..draft import NC
from .. import kisym as K
from . import FP

K.box_symbol("hwkit:SWD_10", "J", left=[(2, "SWDIO", "bidirectional"), (4, "SWCLK", "input"), (6, "SWO", "output"), (10, "~{RESET}", "open_collector"), (8, "TDI", "input"), (7, "KEY", "no_connect")],
             top=[(1, "VTREF", "power_in")], bottom=[(3, "GND", "power_in"), (5, "GND", "passive"), (9, "GNDDET", "passive")],
             footprint=FP["swd"], datasheet="https://documentation-service.arm.com/static/5fce6c49e167456a35b36af1")


def stm32g0b1_core(sh, x=58, y=36, use=None, leds=()):
    """STM32G0B1CBT6 (LQFP48) minimum system: supply decoupling, 8 MHz crystal, reset, BOOT0 button, SWD header.
    Sources: ST DS13560 table 12 (LQFP48 GP pin numbers: VBAT 4, VREF+ 5, VDD/VDDA 6, VSS/VSSA 7, PF0 8, PF1 9,
    PF2-NRST 10, PA13 35, PA14-BOOT0 36), fig. 15 (VDD 100n + 4.7u, VREF+ 100n + 1u), table 42 (HSE Gm_crit max
    1.5 mA/V), fig. 27 (NRST 100n). Crystal YXC X32258MOB4SI 8 MHz 12 pF ESR 150 ohm (LCSC C2682775):
    load caps 2*(12 pF - ~4.5 pF stray) = 15 pF; gm_crit = 4*ESR*(2*pi*f)^2*(C0+CL)^2 = 0.55 mA/V with C0 = 7 pF.
    C0 = 7 pF is an assumption (not on the LCSC listing). Crystal pads 1/3 = crystal, 2/4 = case ground as on the
    12 MHz part of the same series used in pilot 1; not re-read. Debug connector numbering is KiCad's
    Conn_ARM_JTAG_SWD_10 (1 VTref, 2 SWDIO, 3/5/9 GND, 4 SWCLK, 6 SWO, 7 key, 8 TDI, 10 nRESET).
    `use` maps port pin names to nets; every other I/O gets a no-connect flag. `leds`: (pin, net, colour)."""
    use = dict(use or {})
    pins = {"VDD": "+3V3", "VBAT": "+3V3", "VREF+": "+3V3", "VSS": "GND", "PF0": "OSC_IN", "PF1": "OSC_OUT", "PF2": "RST_B",
            "PA13": "SWDIO", "PA14": "SWCLK_BOOT0"}
    pins.update(use)
    names = {p["name"] for p in K.pins(K.libsym("MCU_ST_STM32G0:STM32G0B1CBTx"))}
    for n in names:
        key = n.split("/")[0]
        if n not in pins and key not in pins: pins[n] = NC
        elif key in pins and n != key: pins[n] = pins.pop(key)
    U = sh.part("U", "MCU_ST_STM32G0:STM32G0B1CBTx", "STM32G0B1CBT6", FP["lqfp48"], at=(x, y), pins=pins, LCSC="C2847904")
    # supply rail above the part, capacitors hanging from it
    top = U["VBAT"].g[1] - 2
    sh.wire("+3V3", U["VREF+"], U["VREF+"].go(-2, 0), (U["VREF+"].g[0] - 2, top), (x + 26, top))
    sh.wire("+3V3", U["VBAT"], (U["VBAT"].g[0], top)); sh.wire("+3V3", U["VDD"], (U["VDD"].g[0], top))
    sh.power("+3V3", (x + 4, top))
    for dx, val, fp, pin in ((10, "100n", "c0402", "VDD"), (14, "4.7u", "c0603", "VDD"), (18, "100n", "c0402", "VBAT"), (22, "100n", "c0402", "VREF+"), (26, "1u", "c0402", "VREF+")):
        sh.C(val, "+3V3", "GND", at=(x + dx, top), fp=FP[fp], near=("U", pin))
    # crystal, drawn above the OSC_OUT line
    a, b = U["PF0"], U["PF1"]; cx = a.g[0] - 10
    Y = sh.part("Y", "Device:Crystal_GND24", "8MHz", FP["xtal"], at=(cx, b.g[1] - 3.5), rot=90, LCSC="C2682775", MPN="X32258MOB4SI", near=("U", "PF0"),
                pins={"1": "OSC_OUT", "3": "OSC_IN", "2": "GND", "4": "GND"}, _text=(7.6, -6.2))
    sh.wire("OSC_OUT", b, b.go(-19, 0)); sh.wire("OSC_OUT", Y[1], (cx, b.g[1]))
    sh.wire("OSC_IN", a, a.go(-3, 0), (a.g[0] - 3, Y[3].g[1] - 3), (cx - 6, Y[3].g[1] - 3)); sh.wire("OSC_IN", Y[3], (cx, Y[3].g[1] - 3))
    sh.C("15p", "OSC_IN", "GND", at=(cx - 6, Y[3].g[1] - 3), near=("Y", "3")); sh.C("15p", "OSC_OUT", "GND", at=b.go(-19, 0), near=("Y", "1"))
    # reset
    n = U["PF2"]; sh.wire("RST_B", n, n.go(-11, 0)); sh.C("100n", "RST_B", "GND", at=n.go(-11, 0), near=("U", "PF2")); sh.label("RST_B", n.go(-6, 0), stub=0, dir="right")
    # status LEDs: 3V3 - R - LED - pin (active low), one column each
    for i, (pin, net, colour) in enumerate(leds):
        lx = x + 32 + 6 * i; p = U[pin]
        r = sh.R("1k", "+3V3", net + "_A", at=(lx, top - 2)); sh.power("+3V3", r[1])
        d = sh.two("D", "Device:LED", colour, net, net + "_A", at=r[2].go(0, 3), dir="up", fp=FP["led"])
        sh.wire(net, d[1], (lx, p.g[1]), p)
    # SWD header and BOOT0
    J = sh.part("J", "hwkit:SWD_10", "SWD 1.27mm", FP["swd"], at=(x + 48, U["PA13"].g[1] + 3),
                pins={"SWDIO": "SWDIO", "SWCLK": "SWCLK_BOOT0", "SWO": NC, "~{RESET}": "RST_B", "TDI": NC, "KEY": NC, "VTREF": "+3V3", "3": "GND", "5": "GND", "9": "GND"})
    sh.wire("SWDIO", U["PA13"], J["SWDIO"]); sh.wire("SWCLK_BOOT0", U["PA14"], J["SWCLK"])
    sh.label("RST_B", J["~{RESET}"], stub=2)
    k = U["PA14"]
    sh.R("10k", "SWCLK_BOOT0", "GND", at=k.go(14, 0), near=("U", "PA14"))
    r = sh.R("1k", "SWCLK_BOOT0", "BOOT_SW", at=k.go(18, 0))
    sh.part("SW", "Switch:SW_Push", "BOOT", FP["tact"], at=(k.g[0] + 24, k.g[1] + 5), pins={"1": "BOOT_SW", "2": "+3V3"})
    return U
