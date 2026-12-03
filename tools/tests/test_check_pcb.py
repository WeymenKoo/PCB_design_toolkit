import os, pytest
from hwkit import pcb as P, check_pcb as C

FX = os.path.join(os.path.dirname(__file__), "fixtures")
ROOT = os.path.dirname(os.path.dirname(__file__))


HOUSE = {"layout": {"fab": "jlcpcb", "min_passive": "0402", "testpoints": "bottom", "testpoint_labels": True, "assembly": "single"}}


def _f(path, cfg=HOUSE):
    F, m = C.check(path, cfg)
    return {f.rid: f for f in F}, m


@pytest.mark.parametrize("name", ["style_small.kicad_pcb", "style_small_k10.kicad_pcb"])
def test_rules_on_fixture(name):
    f, m = _f(os.path.join(FX, name))
    assert not f["min-passive"].ok and f["min-passive"].examples == ["C1 0201"]
    assert not f["tp-side"].ok and f["tp-side"].examples == ["TP2"]
    assert f["tp-labelled"].examples == ["TP2"]          # TP1 has a B.SilkS "VBUS" 2 mm away
    assert not f["via-fab"].ok and not f["track-fab"].ok
    assert not f["angles"].ok and "SWDIO" in f["angles"].examples[0]   # 30 degree segment, net resolved in both syntaxes
    assert m["bottom_parts"] == 1 and m["size_mm"] == (50.0, 20.0)


R7 = os.path.join(ROOT, "pilots/multiprotocol_debugger/hardware/kicad/MPD_auto_r7.kicad_pcb")   # in branch archive/toolkit-v0.1


@pytest.mark.skipif(not os.path.exists(R7), reason="pilot 1 board lives in the archive branch")
def test_pilot_layout_metrics():
    f, m = _f(R7)
    assert m["testpoints"] == 34 and f["tp-labelled"].ok and f["tp-side"].ok
    assert not f["angles"].ok                             # router any-angle stubs: the visible "machine" tell


def test_undeclared_choices_are_info_not_failures():
    f, _ = _f(os.path.join(FX, "style_small.kicad_pcb"), cfg={})
    for rid in ("tp-side", "tp-labelled", "assembly"):
        assert f[rid].level == "INFO" and f[rid].ok
    assert not f["min-passive"].ok                       # house rules still apply


def test_declared_top_side_and_double_assembly():
    cfg = {"layout": {"testpoints": "top", "assembly": "double", "testpoint_labels": False}}
    f, _ = _f(os.path.join(FX, "style_small.kicad_pcb"), cfg)
    assert f["tp-side"].examples == ["TP1"] and f["assembly"].ok and f["tp-labelled"].ok


def test_pcbway_fab_preset():
    f, _ = _f(os.path.join(FX, "style_small.kicad_pcb"), {"layout": {"fab": "pcbway-2oz"}})
    assert "0.55/0.25" in f["via-fab"].title
