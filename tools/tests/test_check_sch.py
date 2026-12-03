"""Run: python3 -m pytest -q tests   (from the repo root)"""
import os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from hwkit import sch, check_sch as C
FX = os.path.join(ROOT, "tests", "fixtures")
PILOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "disliked_label_per_pin", "MPD.kicad_sch")   # pilot 1 schematic: the owner rejected this style

def by_id(path):
    F, st = C.check(path); return {f.rid: f for f in F}, st

def test_split_wire_t_is_three_way():
    f, _ = by_id(os.path.join(FX, "t_junction_split.kicad_sch")); assert f["junction-3way"].ok

def test_cross_with_dot_is_four_way():
    f, _ = by_id(os.path.join(FX, "cross_junction.kicad_sch")); assert not f["junction-3way"].ok

def test_diagonal_and_off_grid():
    f, _ = by_id(os.path.join(FX, "off_grid_diagonal.kicad_sch")); assert not f["no-diagonals"].ok and not f["off-grid"].ok

def test_pin_transform_lands_on_wiring():
    """Every resolved pin position should meet a wire end, label, no-connect or another pin."""
    hit = tot = 0
    for sh in sch.load_hierarchy(PILOT):
        ends = {C._key(w[i], w[i + 1]) for w in sh.wires for i in range(0, len(w), 2)}
        pts = ends | {C._key(l[2], l[3]) for l in sh.labels} | {C._key(x, y) for x, y in sh.no_connects}
        pins = [C._key(p.x, p.y) for s in sh.symbols for p in s.pins]; cnt = collections.Counter(pins)
        for q in pins: tot += 1; hit += q in pts or cnt[q] > 1
    assert hit / tot > 0.99

def test_pilot_is_flagged_as_machine_drawn():
    """Regression: the label-per-pin pilot schematic must fail the readability rules."""
    f, st = by_id(PILOT)
    assert not f["wired-not-labelled"].ok and st["label_only_pin_share"] > 0.9
    assert not f["rails-as-ports"].ok


def test_active_low_choice():
    from hwkit import check_sch as C
    from hwkit.check_sch import NPREFIX
    assert NPREFIX.sub(r"\1", "DRV_nFAULT") == "DRV_FAULT" and NPREFIX.sub(r"\1", "nRST") == "RST"
    assert not NPREFIX.search("enable")
