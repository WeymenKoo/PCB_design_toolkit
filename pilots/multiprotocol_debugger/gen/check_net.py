import json, sys
from sx import parse, find, first
exp = {k: set(map(tuple, v)) for k, v in json.load(open('netlist_expected.json')).items()}
n = parse(open(sys.argv[1]).read()); got = {}
for net in find(first(n,'nets'),'net'):
    name = str(first(net,'name')[1]).lstrip('/')
    got[name] = {(str(first(nd,'ref')[1]), str(first(nd,'pin')[1])) for nd in find(net,'node') if not str(first(nd,'ref')[1]).startswith('#')}
missing = [k for k in exp if k not in got]; extra = [k for k in got if k not in exp and not k.startswith('unconnected')]
diff = {k: (sorted(exp[k]-got[k])[:4], sorted(got[k]-exp[k])[:4]) for k in exp if k in got and exp[k] != got[k]}
unc = sum(len(v) for k, v in got.items() if k.startswith('unconnected')); expnc = None
print("components", len(find(first(n,'components'),'comp')), "| nets expected", len(exp), "| missing", missing, "| extra", extra, "| diffs", diff, "| unconnected pins", unc)
