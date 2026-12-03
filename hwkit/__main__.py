"""Usage:
  python3 -m hwkit check-sch <root.kicad_sch> [--json]
  python3 -m hwkit check-pcb <board.kicad_pcb> [--json]
  python3 -m hwkit profile <board.kicad_pcb> [<board> ...]     (markdown metrics table)"""
import sys, json
from . import check_sch

def main(argv):
    if len(argv) < 2 or argv[0] not in ("check-sch", "check-pcb", "profile"):
        print(__doc__); return 2
    if argv[0] == "profile":
        from . import check_pcb; print(check_pcb.profile([a for a in argv[1:] if not a.startswith("--")])); return 0
    if argv[0] == "check-pcb":
        from . import check_pcb
        F, _ = check_pcb.check(argv[1]); print(check_pcb.report(argv[1], "--json" in argv))
        return 1 if any(f.level == "REQ" and not f.ok for f in F) else 0
    F, st = check_sch.check(argv[1])
    if "--json" in argv:
        print(json.dumps(dict(stats=st, findings=[f.as_dict() for f in F]), indent=1)); return 0
    print(f"{argv[1]}: {st['sheets']} sheets, {st['parts']} parts, {st['wires']} wire segments ({st['wires_per_part']} per part)")
    for f in F:
        print(f"  [{'PASS' if f.ok else 'FAIL'}] {f.level} {f.rid:20s} {f.title}: {f.measured}")
        for e in f.examples[:3]:
            if not f.ok: print(f"           e.g. {e}")
    req_fail = sum(1 for f in F if f.level == "REQ" and not f.ok)
    print(f"  required rules failed: {req_fail}")
    return 1 if req_fail else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
