"""Netlist parity: does the drawn schematic connect exactly what the design intends?

`kicad_netlist` asks KiCad itself (kicad-cli) for the netlist of a drawn schematic, so the check does not trust
the drafter's own idea of connectivity. `compare` matches nets by their pin sets.
"""
import os, subprocess, tempfile, shutil
from . import sexpr as S


def have_kicad(): return shutil.which("kicad-cli") is not None


def kicad_netlist(root_sch):
    """{net name: set((ref, pin))} as KiCad compiles it. Power symbols and flags are not in KiCad's netlist."""
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "n.net")
        r = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, root_sch], capture_output=True, text=True)
        if not os.path.exists(out): raise RuntimeError("kicad-cli netlist failed: " + r.stdout + r.stderr)
        root = S.parse(open(out, encoding="utf-8").read())
    nets = {}
    for n in S.kids(S.kid(root, "nets"), "net"):
        nets[S.val(n, "name")] = {(S.val(x, "ref"), S.val(x, "pin")) for x in S.kids(n, "node")}
    return nets


def compare(intent, drawn):
    """Problems as text lines; empty list means the drawing is the intended circuit.
    Nets are matched by pin set. Single-pin nets are ignored on both sides."""
    I = {frozenset(map(tuple, v)): k for k, v in intent.items() if len(v) > 1}
    D = {frozenset(v): k for k, v in drawn.items() if len(v) > 1}
    where = {p: k for pins, k in D.items() for p in pins}
    out = []
    for pins, name in sorted(I.items(), key=lambda kv: kv[1]):
        if pins in D: continue
        groups = {}
        for p in sorted(pins): groups.setdefault(where.get(p, "(unconnected)"), []).append(f"{p[0]}.{p[1]}")
        extra = sorted(f"{p[0]}.{p[1]}" for g in groups if g in drawn for p in drawn[g] if p not in pins)
        out.append(f"{name}: drawn as {len(groups)} net(s) " + "; ".join(f"{g}: {' '.join(v)}" for g, v in groups.items()) + (f" | shorted to: {' '.join(extra[:8])}" if extra else ""))
    return out
