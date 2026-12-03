from . import FP


def ldo_3v3(sh, x=72, y=28, vin="VBUS", vout="+3V3", led=True):
    """Fixed 3.3 V LDO in SOT-223 with input/output capacitors, test points and a power LED.
    Pin numbers (1 GND, 2 VOUT/tab, 3 VIN) are those of KiCad's AMS1117-3.3 symbol; part and capacitor values
    (LDL1117S33R, 2.2 uF in, 10 uF + 100 nF out) are carried over from pilot 1, where the LDL1117 datasheet was read.
    Not re-read for this block: confirm against the datasheet before ordering."""
    U = sh.part("U", "Regulator_Linear:AMS1117-3.3", "LDL1117S33R", FP["sot223"], at=(x, y), LCSC="C435835",
                pins={"VI": vin, "VO": vout, "GND": "GND"})
    sh.rail(U["VI"], (-9, 0), (0, -1))
    sh.C("2.2u", vin, "GND", at=U["VI"].go(-3, 0), fp=FP["c0603"], near=("U", "VI"))
    tp = sh.part("TP", "Connector:TestPoint", vin, FP["tp"], at=U["VI"].go(-6, 0), pins={"1": vin})
    end = U["VO"].go(19, 0) if led else U["VO"].go(14, 0)
    sh.wire(vout, U["VO"], end); sh.power(vout, U["VO"].go(11, 0))
    sh.C("10u", vout, "GND", at=U["VO"].go(3, 0), fp=FP["c0805"], near=("U", "VO"))
    sh.C("100n", vout, "GND", at=U["VO"].go(7, 0), near=("U", "VO"))
    sh.part("TP", "Connector:TestPoint", vout, FP["tp"], at=U["VO"].go(14, 0), pins={"1": vout})
    if led:
        r = sh.R("1k", vout, "LED_PWR_A", at=end)
        sh.two("D", "Device:LED", "green", "GND", "LED_PWR_A", at=r[2].go(0, 3), dir="up", fp=FP["led"])
    tp = sh.part("TP", "Connector:TestPoint", "GND", FP["tp"], at=(x, y + 9), pins={"1": "GND"})
    sh.wire("GND", tp[1], tp[1].go(0, 1), tp[1].go(3, 1)); sh.power("GND", tp[1].go(0, 1)); sh.flag("GND", tp[1].go(3, 1))
    return U
