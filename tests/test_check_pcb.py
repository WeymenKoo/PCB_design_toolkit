import os, pytest
from hwkit import pcb as P, check_pcb as C

FX = os.path.join(os.path.dirname(__file__), "fixtures")
ROOT = os.path.dirname(os.path.dirname(__file__))


def _f(path):
    F, m = C.check(path)
    return {f.rid: f for f in F}, m


@pytest.mark.parametrize("name", ["style_small.kicad_pcb", "style_small_k10.kicad_pcb"])
def test_rules_on_fixture(name):
    f, m = _f(os.path.join(FX, name))
    assert not f["min-passive"].ok and f["min-passive"].examples == ["C1 0201"]
    assert not f["tp-bottom"].ok and f["tp-bottom"].examples == ["TP2"]
    assert f["tp-labelled"].examples == ["TP2"]          # TP1 has a B.SilkS "VBUS" 2 mm away
    assert not f["via-fab"].ok and not f["track-fab"].ok
    assert not f["angles"].ok and "SWDIO" in f["angles"].examples[0]   # 30 degree segment, net resolved in both syntaxes
    assert m["bottom_parts"] == 1 and m["size_mm"] == (50.0, 20.0)


def test_pilot_layout_metrics():
    f, m = _f(os.path.join(ROOT, "pilots/multiprotocol_debugger/hardware/kicad/MPD_auto_r7.kicad_pcb"))
    assert m["testpoints"] == 34 and f["tp-labelled"].ok and f["tp-bottom"].ok
    assert not f["angles"].ok                             # router any-angle stubs: the visible "machine" tell
