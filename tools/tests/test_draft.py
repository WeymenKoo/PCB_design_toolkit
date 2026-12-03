import os, sys, pytest
from hwkit import draft, parity, check_sch, kisym

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
libs = pytest.mark.skipif(not os.path.isdir(kisym.SYMDIR), reason="KiCad symbol libraries not installed")
kicad = pytest.mark.skipif(not parity.have_kicad(), reason="kicad-cli not installed")


def _divider():
    d = draft.Design("t", "test", rails=("GND", "+3V3"))
    top = d.sheet(1, "1 Top"); sh = d.sheet(2, "2 Divider")
    r1 = sh.R("10k", "+3V3", "MID", at=(20, 20)); r2 = sh.R("10k", "MID", "GND", at=(20, 26))
    sh.C("100n", "MID", "GND", at=(28, 23))
    sh.port("MID", r1[2].go(8, 0), "output", stub=3, dir="right")
    top.child(sh, at=(20, 20), size=(16, 8), pins=[("MID", "output", "right", 3)])
    for s in d.sheets: s.finish()
    return d, sh


@libs
def test_router_draws_orthogonal_wires_with_tee_junction():
    d, sh = _divider()
    assert not sh.unrouted
    for e in sh.edges["MID"]:
        a, b = tuple(e); assert a[0] == b[0] or a[1] == b[1]
    assert sh.junctions                                  # three things meet on MID
    assert {w["net"] for w in sh.powers} == {"GND", "+3V3"}     # rails are power ports, not labels
    assert all(l["net"] != "GND" for l in sh.labels)


@libs
@kicad
def test_drawn_netlist_equals_intent(tmp_path):
    d, sh = _divider(); files = d.write(str(tmp_path))
    drawn = parity.kicad_netlist(os.path.join(str(tmp_path), "t.kicad_sch"))
    assert parity.compare(d.netlist(), drawn) == []
    F, st = check_sch.check(os.path.join(str(tmp_path), "t.kicad_sch"), cfg={})
    assert not [f.rid for f in F if f.level == "REQ" and not f.ok]


def test_compare_reports_split_and_short():
    intent = {"A": [("R1", "1"), ("R2", "1")], "B": [("R1", "2"), ("C1", "1")]}
    assert parity.compare(intent, {"x": {("R1", "1"), ("R2", "1")}, "y": {("R1", "2"), ("C1", "1")}}) == []
    split = parity.compare(intent, {"x": {("R1", "1")}, "z": {("R2", "1")}, "y": {("R1", "2"), ("C1", "1")}})
    assert len(split) == 1 and split[0].startswith("A:")
    short = parity.compare(intent, {"x": {("R1", "1"), ("R2", "1"), ("R1", "2"), ("C1", "1")}})
    assert len(short) == 2 and "shorted" in short[0]


def test_box_symbol_stacks_pins():
    s = kisym.box_symbol("t:X", "U", top=[((1, 6), "IO", "passive")], bottom=[(2, "GND", "power_in")])
    ps = kisym.pins(s); a, b = [p for p in ps if p["number"] in ("1", "6")]
    assert (a["x"], a["y"]) == (b["x"], b["y"]) and len(ps) == 3
    kisym.CUSTOM.pop("t:X")


@libs
@kicad
def test_can_usb_adapter_schematic_gates(tmp_path):
    sys.path.insert(0, os.path.join(ROOT, "examples", "can_usb_adapter"))
    import board
    d = board.build(); d.write(str(tmp_path))
    assert all(not sh.unrouted for sh in d.sheets)
    root = os.path.join(str(tmp_path), "can_usb_adapter.kicad_sch")
    assert parity.compare(d.netlist(), parity.kicad_netlist(root)) == []
    F, st = check_sch.check(root, cfg={})
    assert not [f.rid for f in F if f.level == "REQ" and not f.ok]
    assert st["label_only_pin_share"] <= 0.30            # the limit calibrated on the owner's sheets
