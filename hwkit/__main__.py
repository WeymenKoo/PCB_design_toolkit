"""Usage: python3 -m hwkit check-sch <root.kicad_sch> [--json]"""
import sys, json
from . import check_sch

def main(argv):
    if len(argv) < 2 or argv[0] != "check-sch":
        print(__doc__); return 2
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
