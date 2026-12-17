"""Rebuild every m_angles figure in coordinates from the givens only, measure the answer, compare with the key.
Run: ~/.local/bin/uv run -q --with sympy python scripts/verify_math/m_angles.py"""
import json, math, pathlib, re, sys
import sympy as sp
ITEMS = {i['id']: i for i in json.loads((pathlib.Path(__file__).resolve().parents[2] / 'content/items/m_angles.json').read_text())}

# ---- geometry helpers (no circle theorems used anywhere, only coordinates)
def pol(r, d, c=(0, 0)): return (c[0] + r*math.cos(math.radians(d)), c[1] + r*math.sin(math.radians(d)))
def sub(a, b): return (a[0]-b[0], a[1]-b[1])
def add(a, b): return (a[0]+b[0], a[1]+b[1])
def ang(p, q, r):
    """angle PQR in degrees, 0..180"""
    u, v = sub(p, q), sub(r, q)
    return abs(math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0], u[0]*v[0]+u[1]*v[1])))
def meet(p, u, q, v):
    d = u[1]*v[0]-u[0]*v[1]; w = sub(q, p); t = (w[1]*v[0]-w[0]*v[1])/d
    return (p[0]+t*u[0], p[1]+t*u[1])
def solve(f, a, b):
    """bisection root of f on [a, b]"""
    fa = f(a); assert fa*f(b) < 0, 'no sign change'
    for _ in range(200):
        m = (a+b)/2
        if fa*f(m) <= 0: b = m
        else: a, fa = m, f(m)
    return (a+b)/2
def perp(p): return (-p[1], p[0])           # direction of the tangent at p to a circle centred at the origin
O = (0, 0)

def q01():
    A, C = (0, 3), (.4, 0)                  # AB, CD horizontal, pointing right
    E = meet(A, pol(1, -38), C, pol(1, 54)); assert 0 < E[1] < 3 and E[0] > .4
    return ang(A, E, C)
def regular_interior(n): return ang(pol(1, 0), pol(1, 360/n), pol(1, 720/n))
def q02():
    s = [n for n in range(3, 400) if abs(regular_interior(n) - (180-regular_interior(n)) - 140) < 1e-6]; assert len(s) == 1
    return s[0]
def q03():
    B, C, D = (-1, 0), (1, 0), (5, 0)
    h = solve(lambda h: ang((0, h), C, D) - 118, .01, 100)
    return ang(B, (0, h), C)
def q04():
    P = sp.Point(5, -2).reflect(sp.Line(sp.Point(0, 0), sp.Point(1, 1)))
    return tuple(P + sp.Point(-3, 1))
def q05():
    # circle radius 1; T=(d,0). tangent points found as the points where the tangent direction passes through T
    def pts(d):
        t = solve(lambda a: pol(1, a)[0]*(d-pol(1, a)[0]) + pol(1, a)[1]*(0-pol(1, a)[1]), 0, 180)
        return pol(1, t), pol(1, -t), (d, 0)
    d = solve(lambda d: ang(pts(d)[0], pts(d)[2], pts(d)[1]) - 48, 1.0001, 50)
    A, B, T = pts(d); return ang(O, A, B)
def q06():
    A, B = (-1, 0), (1, 0)
    c = solve(lambda t: ang(B, A, pol(1, t)) - 35, 1, 179); C = pol(1, c)
    r = [ang(A, pol(1, d), C) for d in (c+5, c+40, 175)]; assert max(r)-min(r) < 1e-9
    return r[0]
def q07():
    V = [(0, 0), (1, 0)]
    for k in range(1, 4): V.append(add(V[-1], pol(1, 72*k)))
    A, B, C, D, E = V; assert abs(math.dist(E, A)-1) < 1e-9
    return ang(D, E, (0, 1))
def q08():
    s = []
    for n in range(4, 400):
        total = n*regular_interior(n)       # angle sum of an n-gon, measured on the regular one
        if abs(120+130+140+(n-3)*165-total) < 1e-6: s.append(n)
    assert len(s) == 1; return s[0]
def q09():
    A, B, C, D = (0, 0), (1, 0), (1, 1), (0, 1)
    t = solve(lambda t: ang(B, A, (1, t)) - 27, 1e-6, 1); E, F = (1, t), (1-t, 1)
    P = meet(A, sub(E, A), B, sub(F, B)); return ang(P, F, D)
def q10():
    a, b = sp.symbols('a b'); C = sp.Matrix([a, b]); k = sp.Rational(-1, 2)
    s = sp.solve(C + k*(sp.Matrix([8, 3])-C) - sp.Matrix([-1, 9]), [a, b]); C = C.subs(s)
    return tuple(C + k*(sp.Matrix([6, 1])-C))
def q11():
    T, P, Q = (0, -1), (-3, -1), (3, -1)
    a = solve(lambda a: ang(P, T, pol(1, a)) - 52, 91, 269); A = pol(1, a)   # A anywhere on the circle on P's side
    b = solve(lambda b: math.dist(pol(1, b), A) - math.dist(pol(1, b), T), -89, a-1); B = pol(1, b)
    return ang(B, T, Q)
def q12():
    s = solve(lambda s: ang(pol(1, 90+s), pol(1, 95), pol(1, 90-s)) - 112, 6, 179)
    A, C = pol(1, 90+s), pol(1, 90-s); assert s < 90
    return ang(O, A, C)
def q13():
    x, k = sp.symbols('x k'); refl = lambda x, a: 2*a-x
    s = sp.solve(sp.Eq(refl(refl(x, k), 5), x-6), k); assert len(s) == 1; return s[0]
def q14():
    D = pol(1, 76.)                         # A=(0,0), AD=1; DC horizontal
    D = pol(1, solve(lambda a: ang(O, pol(1, a), add(pol(1, a), (1, 0))) - 104, 1, 179))
    b = solve(lambda b: ang(D, O, pol(1, b)) - ang(pol(1, b), O, (1, 0)), .5, math.degrees(math.atan2(D[1], D[0]))-.5)
    E = meet(O, pol(1, b), D, (1, 0))
    L = solve(lambda L: math.dist((L, 0), E) - math.dist((L, 0), add(D, (L, 0))), E[0], 50)   # the other root L=1 is the degenerate case E=C
    assert D[0] < E[0] < D[0]+L
    return ang(O, E, (L, 0))
def q15():
    """AB=7, BC=5; count non-congruent triangles satisfying each fact by scanning the angle at B"""
    f = {'I': lambda A, B, C: ang(B, A, C)-40, 'II': lambda A, B, C: ang(A, B, C)-40, 'III': lambda A, B, C: ang(B, C, A)-90}
    ok = []
    for name, g in f.items():
        tri = lambda t: ((7., 0.), O, pol(5, t)); roots = 0; prev = g(*tri(.0005))
        for i in range(1, 180000):
            cur = g(*tri(.0005+i*.001)); roots += prev*cur < 0 and abs(prev-cur) < 1; prev = cur
        assert roots >= 1
        if roots == 1: ok.append(name)
    return frozenset(ok)
def q16():
    def fig(d):
        t = solve(lambda a: pol(1, a)[0]*(d-pol(1, a)[0]) - pol(1, a)[1]**2, 0, 180); return pol(1, t), pol(1, -t), (d, 0)
    d = solve(lambda d: ang(fig(d)[0], (d, 0), fig(d)[1]) - 44, 1.0001, 50); A, B, T = fig(d); u = sub(T, B)
    k = -2*(A[0]*u[0]+A[1]*u[1])/(u[0]**2+u[1]**2); C = add(A, (k*u[0], k*u[1]))
    assert abs(math.hypot(*C)-1) < 1e-9 and C[0] < A[0]
    return ang(O, A, C)
def q17():
    """A=(0,0), B=(1,0), angle BAD = x unknown. E, F are fixed by the two given angles; find x that makes ABCD cyclic."""
    def circ(a, b, c):
        d = 2*(a[0]*(b[1]-c[1])+b[0]*(c[1]-a[1])+c[0]*(a[1]-b[1])); n = lambda p: p[0]**2+p[1]**2
        u = ((n(a)*(b[1]-c[1])+n(b)*(c[1]-a[1])+n(c)*(a[1]-b[1]))/d, (n(a)*(c[0]-b[0])+n(b)*(a[0]-c[0])+n(c)*(b[0]-a[0]))/d)
        return u, math.dist(u, a)
    res = []
    for AD in (.8, .85, .9):
        def fig(x):
            A, B, D = O, (1, 0), pol(AD, x)
            E = meet(D, pol(1, -34), A, (1, 0)); F = meet(B, pol(1, x+42), A, pol(1, x))
            return A, B, meet(D, sub(E, D), B, sub(F, B)), D, E, F
        def off(x): A, B, C, D, E, F = fig(x); c, r = circ(A, B, D); return math.dist(c, C)-r
        x = solve(off, 30, 80); A, B, C, D, E, F = fig(x)
        assert abs(ang(A, E, D)-34) < 1e-9 and abs(ang(A, F, B)-42) < 1e-9
        btw = lambda p, q, r: abs(math.dist(p, q)+math.dist(q, r)-math.dist(p, r)) < 1e-9
        assert btw(A, B, E) and btw(D, C, E) and btw(A, D, F) and btw(B, C, F)
        res.append(ang(B, C, D))
    assert max(res)-min(res) < 1e-6; return res[0]
def q18():
    a, b = sp.symbols('a b'); C = sp.Matrix([a, b]); R = sp.Matrix([[0, -1], [1, 0]])
    s = sp.solve(C+R*(sp.Matrix([6, 1])-C)-sp.Matrix([4, 7]), [a, b]); C = C.subs(s)
    return tuple(C+R*(sp.Matrix([-1, 4])-C))
def q19():
    V = dict(zip('ABCDEFGHI', [pol(1, 40*i) for i in range(9)]))
    X = meet(V['A'], sub(V['D'], V['A']), V['B'], sub(V['G'], V['B'])); return ang(V['A'], X, V['B'])
def q20():
    # search triangles ABC (angles A,B), build the incircle by angle bisectors, contact points as feet of perpendiculars
    def contact(a, b):
        A, B = (0, 0), (1, 0); C = meet(A, pol(1, a), B, pol(1, 180-b)); I = meet(A, pol(1, a/2), B, pol(1, 180-b/2))
        def foot(p, q): u = sub(q, p); w = sub(I, p); t = (u[0]*w[0]+u[1]*w[1])/(u[0]**2+u[1]**2); return (p[0]+t*u[0], p[1]+t*u[1])
        D, E, F = foot(B, C), foot(C, A), foot(A, B); return sorted((ang(E, D, F), ang(D, E, F), ang(D, F, E)))
    s = set()
    for a in range(1, 179):
        for b in range(1, 180-a):
            t = contact(a, b)
            if abs(t[0]*6-t[1]*5) < 1e-6 and abs(t[0]*7-t[2]*5) < 1e-6: s.add(max(a, b, 180-a-b))
    assert len(s) == 1; return s.pop()

# ---- option parsing and comparison
def parse(t):
    if re.match(r'^[IV]', t): return frozenset(re.findall(r'[IV]+', t))
    t = re.sub(r'\\frac\{(\d+)\}\{(\d+)\}', r'(\1/\2)', t.replace('$', '').replace(r'^\circ', '').replace(r'\left', '').replace(r'\right', ''))
    v = sp.sympify(t, rational=True); return tuple(v) if isinstance(v, (tuple, sp.Tuple)) else v
def same(a, b):
    if isinstance(a, frozenset) or isinstance(b, frozenset): return a == b
    if isinstance(a, tuple) != isinstance(b, tuple): return False
    if isinstance(a, tuple): return all(same(x, y) for x, y in zip(a, b))
    return abs(float(a)-float(b)) < 1e-5
bad = 0
assert len(ITEMS) == 20
for n in range(1, 21):
    i = ITEMS[f'man-{n:02d}']; v = globals()[f'q{n:02d}'](); hit = [o['key'] for o in i['options'] if same(parse(o['text']), v)]
    good = hit == [i['answer']]; bad += not good
    shown = sorted(v) if isinstance(v, frozenset) else v if isinstance(v, tuple) else round(float(v), 6)
    print(i['id'], 'computed', shown, 'matches', hit, 'key', i['answer'], 'OK' if good else 'MISMATCH')
print('ALL OK' if not bad else f'{bad} MISMATCH'); sys.exit(bool(bad))
