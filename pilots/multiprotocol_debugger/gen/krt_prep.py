"""Prepare a placed board for KiCadRoutingTools: pull edge parts in, draw the isolation gaps as keep-out polygons on User.2.\nUsage: krt_prep.py placed.kicad_pcb out.kicad_pcb"""
import pcbnew, sys
MM = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
src, out = sys.argv[1], sys.argv[2]
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom
GAPS = geom.GAPS
b = pcbnew.LoadBoard(src)
for fp in b.GetFootprints():
    if fp.GetReference() in ("SW1", "SW2", "SW3", "SW4", "SW5", "J6", "J7"):
        p = fp.GetPosition(); x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y); d = {"l": x, "r": geom.W - x, "t": y, "b": 54 - y}; e = min(d, key=d.get)
        dx, dy = {"l": (.35, 0), "r": (-.35, 0), "t": (0, .35), "b": (0, -.35)}[e]; fp.SetPosition(V(x + dx, y + dy))
KO = 0.4      # the router keeps track centres out of the polygon; grow it so copper edges and the 4 mm rule hold too
for x1, y1, x2, y2 in GAPS:
    x1, y1, x2, y2 = x1 - KO, y1 - KO, x2 + KO, y2 + KO
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_POLY); s.SetPolyPoints([V(x1, y1), V(x2, y1), V(x2, y2), V(x1, y2)]); s.SetLayer(pcbnew.User_2); s.SetFilled(True); s.SetWidth(0); b.Add(s)
pcbnew.SaveBoard(out, b)
