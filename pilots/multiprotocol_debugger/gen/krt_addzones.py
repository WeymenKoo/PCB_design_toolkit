"""Copy every top-level (zone ...) block from one board file into another, as text.
KiCadRoutingTools must not read a board re-saved by pcbnew 7: it then misses the existing tracks (measured: shorts).
So zones made with pcbnew 7 are injected into the router's own output instead of re-saving that output.
Usage: krt_addzones.py zones_source.kicad_pcb target.kicad_pcb out.kicad_pcb"""
import sys
def blocks(t, key="(zone"):
    out = []; i = 0
    while True:
        i = t.find(key, i)
        if i < 0: return out
        if t[i - 1] not in " \t\n" or t[i + len(key)] not in " \n\t": i += 1; continue
        d = 0; j = i; q = False
        while True:
            ch = t[j]
            if ch == '"' and t[j - 1] != "\\": q = not q
            elif not q and ch == "(": d += 1
            elif not q and ch == ")":
                d -= 1
                if d == 0: break
            j += 1
        out.append(t[i:j + 1]); i = j + 1
src, tgt, out = sys.argv[1:4]
z = blocks(open(src).read()); t = open(tgt).read().rstrip(); assert t.endswith(")")
open(out, "w").write(t[:-1] + "\n" + "\n".join(z) + "\n)\n"); print("zones injected:", len(z))
