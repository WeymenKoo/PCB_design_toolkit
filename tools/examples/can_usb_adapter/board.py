"""CAN FD to USB adapter: the first board built end to end through hwkit (see README.md in this folder).
Run from tools/:  python3 -m hwkit build examples/can_usb_adapter/board.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from hwkit.draft import Design
from hwkit import blocks as B

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    d = Design("can_usb_adapter", "CAN FD to USB adapter", rails=("GND", "+3V3", "VBUS"), rev="A", date="2026-12-03", company="hwkit pilot 2 (AI-run experiment)")
    top = d.sheet(1, "1 Top")
    usb = d.sheet(2, "2 USB and Power"); mcu = d.sheet(3, "3 MCU"); can = d.sheet(4, "4 CAN")

    B.usb_c_device(usb, x=18, y=30); B.ldo_3v3(usb, x=78, y=28)
    for i in range(4): usb.part("H", "Mechanical:MountingHole", "M2", B.FP["m2"], at=(60 + 5 * i, 52))
    for i in range(3): usb.part("FID", "Mechanical:Fiducial", "Fiducial", B.FP["fid"], at=(84 + 5 * i, 52))
    usb.text("Mechanical: 4 x M2 mounting holes, 3 fiducials", (58, 49))
    usb.text("USB 2.0 full speed device. VBUS feeds the CAN transceiver (5 V) and the 3.3 V regulator.", (8, 12), 1.5)

    # candleLight FD pin map (Zephyr boards/others/candlelightfd): FDCAN1 PD0/PD1, USB PA11/PA12, LEDs PA3/PA4 active low,
    # transceiver silent control PA15 active low, HSE 8 MHz
    U = B.stm32g0b1_core(mcu, x=58, y=36,
                         use={"PD0": "CAN_RX", "PD1": "CAN_TX", "PA11": "USB_D_N", "PA12": "USB_D_P", "PA15": "CAN_S_MCU",
                              "PA3": "LED_RX_B", "PA4": "LED_TX_B", "PA5": "LED_STAT_B"},
                         leds=(("PA3", "LED_RX_B", "green"), ("PA4", "LED_TX_B", "red"), ("PA5", "LED_STAT_B", "blue")))
    mcu.port("CAN_RX", U["PD0"], "input", stub=2); mcu.port("CAN_TX", U["PD1"], "output", stub=2)
    mcu.port("USB_D_N", U["PA11"], "bidirectional", stub=3); mcu.port("USB_D_P", U["PA12"], "bidirectional", stub=3)
    mcu.port("CAN_S_MCU", U["PA15"], "output", stub=3)
    mcu.text("Pin map follows candleLight FD, so candleLight_fw (gs_usb) and CANnectivity run unchanged.", (8, 8), 1.5)
    mcu.text("BOOT: hold while plugging in for USB DFU", (80, 42))

    B.can_fd_port(can, x=40, y=30)
    can.text("CAN FD up to 5 Mbit/s. Not isolated: CAN ground is USB ground.", (8, 10), 1.5)
    can.text("S high = listen-only. Pulled high until firmware drives CAN_S_MCU low.", (16, 46))

    a = top.child(usb, at=(12, 28), size=(22, 12), pins=[("USB_D_P", "bidirectional", "right", 4), ("USB_D_N", "bidirectional", "right", 6)])
    b = top.child(mcu, at=(46, 28), size=(22, 12), pins=[("USB_D_P", "bidirectional", "left", 4), ("USB_D_N", "bidirectional", "left", 6),
                                                          ("CAN_TX", "output", "right", 4), ("CAN_RX", "input", "right", 6), ("CAN_S_MCU", "output", "right", 8)])
    c = top.child(can, at=(80, 28), size=(22, 12), pins=[("CAN_TX", "input", "left", 4), ("CAN_RX", "output", "left", 6), ("CAN_S_MCU", "input", "left", 8)])
    top.text("CAN FD to USB adapter", (12, 14), 3.0)
    top.text("USB-C (full speed) to one CAN FD channel, 5 Mbit/s. STM32G0B1 + TJA1051T/3. 4 layers, single-sided assembly, JLCPCB.", (12, 18), 1.5)
    top.text("Rails: VBUS 5 V from USB, +3V3 from LDL1117. Signal flow left to right.", (12, 21), 1.5)
    top.text("USB-C connector", (12, 44), 1.27); top.text("DE-9 and JST-GH connectors, termination and listen-only switches", (80, 44), 1.27)
    for sh in d.sheets: sh.finish()
    return d


# Floorplan (mm from the top-left board corner). Only things a person decides: connectors, ICs, user controls, LEDs, holes.
BOARD = dict(size=(66.0, 34.0), layers=4, gap=0.4, anchors={
    "J201": dict(edge=("left", 0.5, 17.0)),           # USB-C, shell 0.5 mm proud of the edge
    "J401": dict(edge=("right", 6.45, 17.0)),         # DE-9, flange outside the board (same overhang as pilot 1)
    "J402": dict(edge=("top", -0.7, 40.0)),            # JST-GH
    "SW401": dict(edge=("bottom", 0.0, 31.5)),        # listen-only switch
    "SW402": dict(edge=("bottom", 0.0, 41.5)),        # termination switch
    "U301": dict(at=(27.0, 16.0), rot=0), "U401": dict(at=(42.0, 17.0), rot=0), "U202": dict(at=(13.5, 6.5), rot=0),
    "J301": dict(at=(22.0, 29.0), rot=90), "SW301": dict(at=(11.0, 29.5), rot=0),
    "D201": dict(at=(21.0, 2.2), rot=0), "D301": dict(at=(25.0, 2.2), rot=0), "D302": dict(at=(29.0, 2.2), rot=0), "D303": dict(at=(33.0, 2.2), rot=0),
    "H201": dict(at=(3.0, 3.0)), "H202": dict(at=(3.0, 31.0)), "H203": dict(at=(51.5, 3.0)), "H204": dict(at=(51.5, 31.0)),
})


def pcb(d, out):
    from hwkit import place, project, rules
    cfg = project.load(os.path.join(out, "x"))
    P = place.Placer(d, BOARD); path = P.run(os.path.join(out, d.name + ".kicad_pcb"), cfg)
    return P, path


if __name__ == "__main__":
    d = build(); out = os.path.join(HERE, "hardware"); files = d.write(out)
    for sh in d.sheets:
        print(f"{sh.name}: {len(sh.parts)} parts, {sum(len(v) for v in sh.edges.values())} wire cells, unrouted {sh.unrouted}")
    if "pcb" in sys.argv:
        P, path = pcb(d, out)
        print(f"placed {len(P.placed)}/{len(P.items)} footprints, {P.tracks} local tracks, {P.vias} plane vias; notes: {P.log}")
