import os, sys, pytest
pcbnew = pytest.importorskip("pcbnew")
from hwkit import kisym, check_pcb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not os.path.isdir(kisym.SYMDIR), reason="KiCad libraries not installed")
def test_can_usb_adapter_placement(tmp_path):
    sys.path.insert(0, os.path.join(ROOT, "examples", "can_usb_adapter"))
    import board
    from hwkit import place
    d = board.build(); P, path = board.pcb(d, str(tmp_path))
    assert len(P.placed) == len(P.items) and not P.log
    assert P.tracks > 20 and P.vias > 5                   # local layout happened
    F, m = check_pcb.check(path, cfg={"layout": {"testpoints": "bottom", "testpoint_labels": True, "assembly": "single"}})
    assert not [f.rid for f in F if f.level == "REQ" and not f.ok]
    counts, _ = place.drc(path)
    for k in ("courtyards_overlap", "clearance", "copper_edge_clearance", "track_width", "shorting_items", "solder_mask_bridge"):
        assert counts.get(k, 0) == 0, (k, counts)
