"""Congestion or geometry? Routes a list of nets first, on an otherwise unrouted board. Nets that pass here but fail in a\nfull run are failing from ordering/congestion; nets that fail here have a geometry problem (pad escape, keep-out).\nUsage: /usr/bin/python3 diag_alone.py   (edit the net list)"""
import pcbnew, sys, json
sys.path.insert(0,'.')
from route import Router, G
GAPS = [(30, 0, 34, 14), (30, 10, 96, 14), (92, 10, 96, 54), (30, 28, 92, 32), (30, 28, 34, 54)]
b = pcbnew.LoadBoard('../hardware/kicad/MPD_place_a.kicad_pcb'); R = Router(b, 120.0, 54.0, GAPS); R.MARGIN = 220
nets = ['DBG_TCK','DBG_TDI','DBG_TDO','DBG_NRST','DBG_UART_TX','DBG_UART_RX','DBG_SWDIO_OE_N','DBG_AUX1','CAN1_SILENT','CAN2_SILENT','QSPI_SD1','+1V1','ST_USB_DM','SEC1_A','LED_RX_A']
for n in nets:
    pads = R.padcells.get(R.net(n), [])
    ok, fails = R.route(n, 0.15, (0, 1))
    print(n, 'OK' if ok else 'FAIL', [(p[0], round(p[2][0],2), round(p[2][1],2)) for p in pads] if not ok else len(pads), fails)
