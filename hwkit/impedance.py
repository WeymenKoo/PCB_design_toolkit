"""Closed-form trace impedance for stackup planning (estimate; the fab's field solver is the sign-off).

Microstrip: Hammerstad & Jensen (1980), "Accurate models for microstrip computer-aided design", with the
strip-thickness correction; solder-mask cover lowers Z by a fitted factor (see COATED_K).
Stripline (asymmetric between two planes): IPC-2141A eq. 4-4 style approximation.
Edge-coupled differential: IPC-2141A / Wadell coupling factor Zdiff = 2 Z0 (1 - 0.48 exp(-0.96 s/h)) for
microstrip, (1 - 0.347 exp(-2.9 s/b)) for stripline.
Accuracy: about +-5-8 % against 2D solvers for 0.2 < w/h < 5. Every width this module returns must be
confirmed with the fab calculator (JLCPCB impedance calculator) before ordering; hwkit.toml records the
confirmed value.
"""
import math

COATED_K = 0.97     # ~13 um solder mask (er 3.8) over a 7-8 mil microstrip lowers Z ~2-4 %; estimate, confirm with fab


def _ms_bare(w, h, t, er):
    """Hammerstad-Jensen microstrip, thickness-corrected. Units: any consistent length."""
    if t > 0:
        dw = t / math.pi * math.log(1 + 4 * math.e / (t / h * (1 / math.tanh(math.sqrt(6.517 * w / h))) ** 2))
        dwr = dw * (1 + 1 / math.cosh(math.sqrt(er - 1))) / 2
        w = w + dwr
    u = w / h
    f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))
    z01 = 60 * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    eeff = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    return z01 / math.sqrt(eeff)


def microstrip(w, h, t, er, coated=True):
    return _ms_bare(w, h, t, er) * (COATED_K if coated else 1.0)


def stripline(w, h1, h2, t, er):
    """Asymmetric stripline, trace h1 from the nearer plane, h2 from the farther (IPC-2141A form)."""
    def sym(b):
        return 60 / math.sqrt(er) * math.log(4 * b / (0.67 * math.pi * (0.8 * w + t)))
    b1, b2 = 2 * h1 + t, 2 * h2 + t
    z1, z2 = sym(b1), sym(b2)
    return 2 * z1 * z2 / (z1 + z2)


def diff_microstrip(w, s, h, t, er, coated=True):
    return 2 * microstrip(w, h, t, er, coated) * (1 - 0.48 * math.exp(-0.96 * s / h))


def diff_stripline(w, s, h1, h2, t, er):
    b = h1 + h2 + t
    return 2 * stripline(w, h1, h2, t, er) * (1 - 0.347 * math.exp(-2.9 * s / b))


def solve(fn, target, lo=0.05, hi=3.0, **kw):
    """Width (same unit as kw) giving `target` ohms; impedance falls as width grows."""
    for _ in range(60):
        mid = (lo + hi) / 2
        if fn(mid, **kw) > target: lo = mid
        else: hi = mid
    return round((lo + hi) / 2, 4)
