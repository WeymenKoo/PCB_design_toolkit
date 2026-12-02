"""Connectivity report without DRC: KiCad's ratsnest count plus a per-net list from a geometric union-find.
Usage: /usr/bin/python3 uncon.py board.kicad_pcb [--fill]"""
import pcbnew, sys, collections
PLANES = {"GND", "GND_TGT", "GND_CAN", "+3V3", "VTGT", "+5V_CAN"}
def report(path, fill=False):
    b = pcbnew.LoadBoard(path)
    if fill: pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity(); c = b.GetConnectivity(); c.RecalculateRatsnest()
    total = c.GetUnconnectedCount(False)
    T = pcbnew.ToMM; par = {}
    def find(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    def join(a, b2): par[find(a)] = find(b2)
    pads = collections.defaultdict(list); pts = collections.defaultdict(list)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            n = p.GetNetname()
            if not n: continue
            bb = p.GetBoundingBox(); key = ("P", fp.GetReference(), p.GetNumber(), id(p)); find(key)
            ls = [l for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)]
            pads[n].append((key, (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())), ls))
            if len(ls) > 1 and n in PLANES: join(key, ("PLANE", n))
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            q = t.GetPosition(); key = ("V", q.x, q.y); pts[n].append((key, (T(q.x), T(q.y)), None))
            if n in PLANES: join(key, ("PLANE", n))
        else:
            k = ("T", id(t)); find(k)
            for q in (t.GetStart(), t.GetEnd()): pts[n].append((k, (T(q.x), T(q.y)), t.GetLayer()))
    out = {}
    for n, pl in pads.items():
        items = pts.get(n, [])
        for i, (ka, pa, la) in enumerate(items):
            for kb, pb, lb in items[i + 1:]:
                if abs(pa[0] - pb[0]) < 0.02 and abs(pa[1] - pb[1]) < 0.02 and (la is None or lb is None or la == lb): join(ka, kb)
            for kp, r, ls in pl:
                if r[0] - 0.02 <= pa[0] <= r[2] + 0.02 and r[1] - 0.02 <= pa[1] <= r[3] + 0.02 and (la is None or la in ls): join(ka, kp)
        roots = {find(kp) for kp, _, _ in pl}
        if len(roots) > 1: out[n] = len(roots) - 1
    return total, out
if __name__ == "__main__":
    total, out = report(sys.argv[1], "--fill" in sys.argv)
    print("KiCad ratsnest unconnected:", total); print("geometric per-net:", sum(out.values()), "links in", len(out), "nets"); print(dict(sorted(out.items(), key=lambda kv: -kv[1])))
