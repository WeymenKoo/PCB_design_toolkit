#!/usr/bin/env python3
"""Schematic-to-board sync, for KiCad 7 to 10 board files (pcbnew 7 cannot load a KiCad 10 board).

Check:  python3 tools/sync_check.py check <schematic.net> <board.kicad_pcb>
Fix:    python3 tools/sync_check.py fix   <schematic.net> <board.kicad_pcb> <out.kicad_pcb>
        (KiCad 9/10 format only: pads carry (net "name"). Links every footprint to its schematic symbol (path, sheet name,
         sheet file: without the link Update PCB from Schematic deletes the footprint and drops a new one in a pile),
         renames every pad and zone net to the schematic's name, gives
         unused pins their unconnected-(...) net, and writes each pad's pin function and type, as Update PCB from
         Schematic would. Refuses if the wiring itself differs: that needs a decision, not a rename.)
Make the netlist with:  kicad-cli sch export netlist --format kicadsexpr -o schematic.net Glowstick_V4.kicad_sch
"""
import re, sys, collections

def sexp(text):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text); i = 0
    def rd():
        nonlocal i
        t = tok[i]; i += 1
        if t == '(':
            out = []
            while tok[i] != ')': out.append(rd())
            i += 1; return out
        return t[1:-1].replace('\\"', '"') if t.startswith('"') else t
    return rd()

def kids(node, name): return [c for c in node if isinstance(c, list) and c and c[0] == name]
def kid(node, name): k = kids(node, name); return k[0] if k else None

def schematic(path):
    root = sexp(open(path).read()); comps, nets, pins = {}, {}, {}
    for c in kids(kid(root, "components"), "comp"):
        ref = kid(c, "ref")[1]; props = {p[1][1]: p[2][1] for p in kids(c, "property") if len(p) > 2}
        flags = {f[0] for f in c if isinstance(f, list)}
        sp = kid(c, "sheetpath")
        comps[ref] = dict(value=kid(c, "value")[1], fp=(kid(c, "footprint") or [None, ""])[1], dnp="dnp" in flags or "DNP" in props,
                          path=kid(sp, "tstamps")[1] + kid(c, "tstamps")[1], sheetname=kid(sp, "names")[1], sheetfile=props.get("Sheetfile", ""))
    for n in kids(kid(root, "nets"), "net"):
        name = kid(n, "name")[1]
        for nd in kids(n, "node"):
            k = (kid(nd, "ref")[1], kid(nd, "pin")[1]); nets[k] = name
            pins[k] = ((kid(nd, "pinfunction") or [None, ""])[1], (kid(nd, "pintype") or [None, ""])[1])
    return comps, nets, pins

def board(path):
    root = sexp(open(path).read()); comps, pads, table = {}, {}, {}
    for n in kids(root, "net"):
        if len(n) >= 3: table[n[1]] = n[2]
    for f in kids(root, "footprint"):
        props = {p[1]: p[2] for p in kids(f, "property") if len(p) > 2}
        txt = {t[1]: t[2] for t in kids(f, "fp_text") if len(t) > 2}
        ref = props.get("Reference") or txt.get("reference", "?")
        at = kid(f, "at"); attr = kid(f, "attr") or []
        comps[ref] = dict(value=props.get("Value") or txt.get("value", ""), fp=f[1], dnp="dnp" in attr, side=(kid(f, "layer") or [0, "?"])[1], path=(kid(f, "path") or [0, ""])[1],
                          at=(float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0))
        for p in kids(f, "pad"):
            if p[1] == "": continue
            n = kid(p, "net"); name = "" if n is None else (n[2] if len(n) >= 3 else table.get(n[1], n[1]))
            pads.setdefault((ref, p[1]), set()).add(name)
    stats = dict(tracks=len(kids(root, "segment")) + len(kids(root, "arc")), vias=len(kids(root, "via")), zones=len(kids(root, "zone")))
    return comps, pads, stats

def compare(net, pcb):
    sc, sn, _ = schematic(net); bc, bp, st = board(pcb); P = []
    P += [f"in the schematic, not on the board: {r}" for r in sorted(set(sc) - set(bc))]
    P += [f"on the board, not in the schematic: {r}" for r in sorted(set(bc) - set(sc))]
    for r in sorted(set(sc) & set(bc)):
        for k in ("value", "fp", "dnp"):
            if (sc[r][k][:24] if k == "value" else sc[r][k]) != (bc[r][k][:24] if k == "value" else bc[r][k]): P.append(f"{r}: {k} schematic {sc[r][k]!r}, board {bc[r][k]!r}")
    for r in sorted(set(sc) & set(bc)):                                  # the link Update PCB from Schematic matches on; without it KiCad deletes and re-adds the footprint
        if sc[r]["path"] != bc[r]["path"]: P.append(f"{r}: not linked to its symbol (board path {bc[r]['path'] or 'none'!r}, schematic {sc[r]['path']!r})")
    wiring = []                                                          # same pins together, whatever the names
    sg, bg = collections.defaultdict(set), collections.defaultdict(set)
    for k, n in sn.items():
        if k[0] in bc and not n.startswith("unconnected-"): sg[n].add(k)
    for k, ns in bp.items():
        for n in ns:
            if n and not n.startswith("unconnected-"): bg[n].add(k)
    for g in {frozenset(v) for v in sg.values()} ^ {frozenset(v) for v in bg.values()}: wiring.append(sorted(g)[:6])
    names = [f"{r} pin {p}: schematic {n!r}, board {sorted(bp.get((r, p), {'(no pad)'}))}" for (r, p), n in sorted(sn.items()) if r in bc and n not in bp.get((r, p), set())]
    names += [f"{r} pin {p}: board {sorted(v)}, schematic has no such pin" for (r, p), v in sorted(bp.items()) if r in sc and (r, p) not in sn and any(v)]
    return sc, bc, st, P, wiring, names

def fix(net, pcb, out):
    sc, bc, st, P, wiring, names = compare(net, pcb)
    P = [x for x in P if "not linked to its symbol" not in x]           # missing links are fixed here
    if P or wiring: sys.exit("parts or wiring differ: fix those first\n" + "\n".join(map(str, P + wiring)))
    sc_ = schematic(net)[0]
    _, sn, pins = schematic(net); text = open(pcb).read()
    if re.search(r'\(net \d+ "', text): sys.exit("KiCad 7/8 board (numbered nets): use Update PCB from Schematic in KiCad, or rerun tools/place_board.py")
    lines = text.split("\n"); out_lines = []; ref = None; pad = None; seen = dict(net=False, fn=False, ty=False); zone = False; zone_old = None
    zmap = {}
    for (r, p), n in sn.items(): pass
    bmap = collections.defaultdict(set)
    for (r, p), names_ in board(pcb)[1].items():
        for n in names_:
            if n and (r, p) in sn: bmap[n].add(sn[(r, p)])
    zmap = {o: next(iter(v)) for o, v in bmap.items() if len(v) == 1}
    q = lambda s: '"' + s.replace('"', '\\"') + '"'
    for ln in lines:
        m = re.match(r'^\t\t\(property "Reference" "([^"]*)"', ln)
        if m: ref = m.group(1)
        if re.match(r'^\t\t\((path|sheetname|sheetfile) ', ln) and ref in sc_: continue    # rewritten just before (attr
        if re.match(r'^\t\t\(attr ', ln) and ref in sc_:
            c = sc_[ref]; out_lines += [f'\t\t(path {q(c["path"])})', f'\t\t(sheetname {q(c["sheetname"])})', f'\t\t(sheetfile {q(c["sheetfile"])})']
        if re.match(r'^\t\(footprint ', ln): ref = None
        m = re.match(r'^\t\t\(pad "([^"]*)"', ln)
        if m: pad = m.group(1) if m.group(1) else None; seen = dict(net=False, fn=False, ty=False)
        elif pad is not None and ref and re.match(r'^\t\t\t\(', ln):
            k = (ref, pad); ind = "\t\t\t"
            nm = re.match(r'^\t\t\t\(net "((?:[^"\\]|\\.)*)"\)$', ln)
            if nm:
                seen["net"] = True
                if k in sn: ln = f'{ind}(net {q(sn[k])})'
                out_lines.append(ln)
                if k in sn and pins[k][0] and not seen["fn"]: out_lines.append(f'{ind}(pinfunction {q(pins[k][0])})'); seen["fn"] = True
                if k in sn and pins[k][1] and not seen["ty"]: out_lines.append(f'{ind}(pintype {q(pins[k][1])})'); seen["ty"] = True
                continue
            if re.match(r'^\t\t\t\(pinfunction ', ln):
                if seen["fn"]: continue
                seen["fn"] = True
                if k in sn and pins[k][0]: ln = f'{ind}(pinfunction {q(pins[k][0])})'
            if re.match(r'^\t\t\t\(pintype ', ln):
                if seen["ty"]: continue
                seen["ty"] = True
                if k in sn and pins[k][1]: ln = f'{ind}(pintype {q(pins[k][1])})'
            if re.match(r'^\t\t\t\(uuid ', ln):
                if k in sn and not seen["net"]: out_lines.append(f'{ind}(net {q(sn[k])})')
                if k in sn and pins[k][0] and not seen["fn"]: out_lines.append(f'{ind}(pinfunction {q(pins[k][0])})')
                if k in sn and pins[k][1] and not seen["ty"]: out_lines.append(f'{ind}(pintype {q(pins[k][1])})')
                pad = None
        if re.match(r'^\t\(zone', ln): zone = True
        elif re.match(r'^\t\(', ln): zone = False
        if zone:
            zm = re.match(r'^\t\t\(net "((?:[^"\\]|\\.)*)"\)$', ln)
            if zm and zm.group(1) in zmap: ln = f'\t\t(net {q(zmap[zm.group(1)])})'
        out_lines.append(ln)
    open(out, "w").write("\n".join(out_lines))
    sexp(open(out).read())                                               # must still parse

if __name__ == "__main__":
    if sys.argv[1] == "fix": fix(*sys.argv[2:5])
    sc, bc, st, P, wiring, names = compare(sys.argv[2], sys.argv[-1] if sys.argv[1] == "check" else sys.argv[4])
    print(f"schematic {len(sc)} parts; board {len(bc)} footprints ({sum(1 for b in bc.values() if b['side'] == 'F.Cu')} top); tracks {st['tracks']}, vias {st['vias']}, zones {st['zones']}")
    print(f"parts, values, footprints, DNP: {len(P)} differences"); [print("  ", x) for x in P[:20]]
    print(f"wiring (pins joined differently): {len(wiring)} differences"); [print("  ", x) for x in wiring[:20]]
    print(f"net names on pads: {len(names)} differences"); [print("  ", x) for x in names[:10]]
    sys.exit(1 if P or wiring or names else 0)
