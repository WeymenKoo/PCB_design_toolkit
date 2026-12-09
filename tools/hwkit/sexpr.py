"""Minimal S-expression reader for KiCad files (any version). Strings come back as str, atoms as str."""
import re
_TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')

def parse(text):
    stack = [[]]
    for m in _TOK.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop(); stack[-1].append(node)
        elif t[0] == '"':
            stack[-1].append(t[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            stack[-1].append(t)
    return stack[0][0]

def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]

def kid(node, name):
    for c in node:
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None

def val(node, name, default=None):
    k = kid(node, name)
    return k[1] if k is not None and len(k) > 1 else default

def at(node):
    """(at x y [angle]) -> (x, y, angle)"""
    a = kid(node, "at")
    if a is None: return None
    try: ang = float(a[3]) if len(a) > 3 else 0.0
    except ValueError: ang = 0.0                       # KiCad 7 writes (at x y unlocked) on footprint text with no angle
    return (float(a[1]), float(a[2]), ang)

def flag(node, name):
    """True for a bare atom or a (name yes) child."""
    for c in node:
        if c == name: return True
        if isinstance(c, list) and c and c[0] == name and (len(c) == 1 or c[1] in ("yes", "true")): return True
    return False
