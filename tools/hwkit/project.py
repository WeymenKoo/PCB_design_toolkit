"""Per-project design choices (hwkit.toml next to the .kicad_pro).

Some rules are house rules (grid, junctions, fab floors). Others are choices a project makes: which side the test
points go on, single- or double-sided assembly, value notation. Those are checked only against what the project
declares; an undeclared choice is reported as INFO with the measured value, never as a failure.
"""
import os, tomllib

FABS = {
    # source: JLCPCB capabilities page (no-surcharge via, 1 oz outer min trace); decision log
    "jlcpcb": dict(name="JLCPCB", via_size=0.45, via_drill=0.2, track=0.09),
    # source: the owner's FoC .kicad_dru ("PCBWay custom DRC, 6 layers, 2 oz outer")
    "pcbway-2oz": dict(name="PCBWay 2 oz", via_size=0.55, via_drill=0.25, track=0.2),
}

TEMPLATE = '''# hwkit project choices. Delete a line to leave that choice undeclared (reported as INFO, not checked).
[layout]
fab = "jlcpcb"              # jlcpcb | pcbway-2oz
min_passive = "0402"
testpoints = "bottom"       # bottom | top | any
testpoint_labels = true     # net name on the test point's silkscreen side
assembly = "single"         # single | double

[schematic]
value_units = false         # false: 100n   true: 100nF
sheet_numbers = true        # "2 power", "3-1 mcu power"
active_low = "_B"           # _B suffix | n prefix (nRST)
'''


def load(path):
    """Find hwkit.toml in the file's folder or up to three parents. Returns {} when there is none."""
    d = os.path.dirname(os.path.abspath(path))
    for _ in range(4):
        p = os.path.join(d, "hwkit.toml")
        if os.path.exists(p):
            with open(p, "rb") as f:
                cfg = tomllib.load(f); cfg["_path"] = p; return cfg
        d = os.path.dirname(d)
    return {}


def init(folder):
    p = os.path.join(folder, "hwkit.toml")
    if os.path.exists(p): raise FileExistsError(p)
    open(p, "w").write(TEMPLATE); return p
