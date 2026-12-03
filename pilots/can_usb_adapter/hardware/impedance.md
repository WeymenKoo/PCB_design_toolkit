# Impedance and stackup (jlc04161h-7628)

Source: jlcpcb.com PCB Stackup FAQ, JLC7628 4-layer, fetched 2026-12-03.

| Layer | Use |
|---|---|
| F.Cu | signal |
| In1.Cu | GND plane |
| In2.Cu | power plane |
| B.Cu | signal (+ test points) |

| Class | Target | Width mm | Gap mm | Status |
|---|---|---|---|---|
| USB_90 | 90 ohm diff | 0.234 | 0.15 | **UNCONFIRMED estimate** (Hammerstad-Jensen, +-8 %) |
| DIFF_100 | 100 ohm diff | 0.185 | 0.15 | **UNCONFIRMED estimate** (Hammerstad-Jensen, +-8 %) |
| SE_50 | 50 ohm SE | 0.322 | - | **UNCONFIRMED estimate** (Hammerstad-Jensen, +-8 %) |

To confirm: enter the stackup in the JLCPCB impedance calculator, then add to hwkit.toml:

```toml
[impedance.confirmed]
USB_90 = { width = 0.0, gap = 0.15 }
```
