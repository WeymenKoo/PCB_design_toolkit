import json, os, shutil
from hwkit import impedance as I, rules, project


def test_microstrip_matches_wadell_reference():
    # Wadell, Transmission Line Design Handbook: w/h = 1.9 on er 4.3, t = 0 is ~50 ohm
    assert abs(I._ms_bare(1.9, 1, 0, 4.3) - 50) < 1.5


def test_jlc7628_widths_in_published_range():
    # NextPCB 7628 guide: ~7 mil dielectric -> 10-12 mil for 50 ohm; JLC7628 L1-L2 is 0.2 mm (7.9 mil)
    w = I.solve(I.microstrip, 50, h=0.2, t=0.035, er=4.6)
    assert 0.28 < w < 0.37
    usb = I.solve(lambda w, **k: I.diff_microstrip(w, 0.15, **k), 90, h=0.2, t=0.035, er=4.6)
    assert 0.15 < usb < 0.3


def test_apply_writes_classes_dru_and_table(tmp_path):
    pro = tmp_path / "demo.kicad_pro"
    pro.write_text(json.dumps({"meta": {"filename": "demo.kicad_pro"}, "net_settings": {}}))
    project.init(str(tmp_path))
    with open(tmp_path / "hwkit.toml", "a") as f:
        f.write('\n[impedance.confirmed]\nUSB_90 = { width = 0.21, gap = 0.15 }\n')
    rows = rules.apply(str(pro))
    d = json.loads(pro.read_text())
    names = [c["name"] for c in d["net_settings"]["classes"]]
    assert {"Default", "Power", "Ground", "USB_90", "SE_50"} <= set(names)
    usb = next(c for c in d["net_settings"]["classes"] if c["name"] == "USB_90")
    assert usb["track_width"] == 0.21 and usb["diff_pair_gap"] == 0.15
    dru = (tmp_path / "demo.kicad_dru").read_text()
    assert "disallow track" in dru and dru.count("(rule") >= 8
    md = (tmp_path / "impedance.md").read_text()
    assert "confirmed with fab calculator" in md and "UNCONFIRMED" in md
