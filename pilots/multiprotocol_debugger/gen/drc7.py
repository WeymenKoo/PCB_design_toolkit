"""Headless DRC with KiCad 7's scripting API (project rules are read from the .kicad_pro/.kicad_dru beside the board).
Usage: /usr/bin/python3 drc7.py board.kicad_pcb [--fill-save]   -> counts by type; full report in <board>.drc.rpt
Not a substitute for the KiCad 10 DRC on the owner's machine: rule coverage differs between versions."""
import pcbnew, sys, re, collections
def run(path, fill_save=False):
    b = pcbnew.LoadBoard(path)
    if fill_save: pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
    rpt = path.replace(".kicad_pcb", ".drc.rpt"); pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rpt).read(); return collections.Counter(re.findall(r"^\[(\w+)\]", txt, re.M)), txt
if __name__ == "__main__":
    c, txt = run(sys.argv[1], "--fill-save" in sys.argv)
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]): print(f"{v:5d}  {k}")
