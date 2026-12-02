"""Minimal KiCad s-expression reader/writer and symbol-library access."""
import re, functools
TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
class Q(str): pass   # quoted string
def parse(text):
    stack=[[]]
    for t in TOK.findall(text):
        if t=='(': stack.append([])
        elif t==')': l=stack.pop(); stack[-1].append(l)
        elif t[0]=='"': stack[-1].append(Q(t[1:-1].replace('\\"','"').replace('\\\\','\\')))
        else: stack[-1].append(t)
    return stack[0][0]
def dump(x, ind=0):
    if isinstance(x, Q): return '"'+x.replace('\\','\\\\').replace('"','\\"')+'"'
    if not isinstance(x, list): return str(x)
    flat='('+' '.join(dump(i) for i in x)+')'
    if len(flat)<100 or all(not isinstance(i,list) for i in x): return flat
    pad='\n'+'  '*(ind+1)
    head=[]; rest=list(x)
    while rest and not isinstance(rest[0], list): head.append(dump(rest.pop(0)))
    return '('+' '.join(head)+''.join(pad+dump(i,ind+1) for i in rest)+'\n'+'  '*ind+')'
def find(l, key): return [i for i in l if isinstance(i,list) and i and i[0]==key]
def first(l, key):
    r=find(l,key); return r[0] if r else None
SYMDIR='/usr/share/kicad/symbols/'
@functools.lru_cache(None)
def lib(name): return parse(open(SYMDIR+name+'.kicad_sym').read())
def libsym(lib_id):
    """Return a flattened symbol definition (extends resolved) named with full lib_id."""
    ln, sn = lib_id.split(':')
    L = lib(ln)
    def get(n): return next(s for s in find(L,'symbol') if s[1]==n)
    s = get(sn); ext = first(s,'extends')
    if ext:
        base = get(ext[1]); out=[ 'symbol', Q(lib_id)]
        props={p[1]:p for p in find(base,'property')}; props.update({p[1]:p for p in find(s,'property')})
        for i in base[2:]:
            if isinstance(i,list) and i[0] in ('property','symbol','extends'): continue
            out.append(i)
        out += list(props.values())
        for u in find(base,'symbol'):
            out.append(['symbol', Q(u[1].replace(base[1], sn, 1))]+u[2:])
        return out
    return ['symbol', Q(lib_id)] + s[2:]
def pins(symdef):
    """list of dict(unit, number, name, x, y, ang, type)"""
    out=[]
    for u in find(symdef,'symbol'):
        m=re.match(r'.*_(\d+)_(\d+)$', u[1]); unit=int(m.group(1))
        for p in find(u,'pin'):
            at=first(p,'at'); out.append(dict(unit=unit, type=p[1], x=float(at[1]), y=float(at[2]), ang=int(float(at[3])) if len(at)>3 else 0,
                length=float(first(p,'length')[1]), name=str(first(p,'name')[1]), number=str(first(p,'number')[1])))
    return out
def prop(symdef, name):
    for p in find(symdef,'property'):
        if p[1]==name: return str(p[2])
    return ''
