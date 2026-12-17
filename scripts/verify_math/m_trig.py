"""Rebuild every m_trig question in coordinates from the givens (sympy, exact), compare with the keyed
option, and check that no other option is equal. Exits 1 on any mismatch.
Run: ~/.local/bin/uv run -q --with sympy python scripts/verify_math/m_trig.py"""
import json, pathlib, re, sys
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor

ROOT = pathlib.Path(__file__).resolve().parents[2]
ITEMS = {i['id']: i for i in json.loads((ROOT / 'content/items/m_trig.json').read_text())}
a, b, k = sp.symbols('a b k', real=True)
TR = standard_transformations + (implicit_multiplication_application, convert_xor)
deg = sp.pi/180

def tex(s):
    """LaTeX option text -> sympy expression or tuple of expressions (points and column vectors)."""
    s = s.strip().strip('$').replace('°', '')
    if re.fullmatch(r'\d{3}', s): return sp.Integer(int(s))          # three-figure bearing
    s = s.replace('\\left', '').replace('\\right', '').replace('\\,', '').replace('−', '-')
    s = re.sub(r'\\mathbf\{(\w)\}', r'\1', s)
    m = re.fullmatch(r'\\begin\{pmatrix\}(.*)\\\\(.*)\\end\{pmatrix\}', s)
    if m: return tuple(sp.Rational(p) for p in m.groups())
    while '\\frac' in s or '\\sqrt' in s:
        s2 = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'((\1)/(\2))', s)
        s2 = re.sub(r'\\sqrt\{([^{}]*)\}', r'sqrt(\1)', s2)
        assert s2 != s, s
        s = s2
    m = re.fullmatch(r'\(([^(),]+),([^(),]+)\)', s)
    if m: return tuple(sp.nsimplify(p, rational=True) for p in m.groups())
    return sp.nsimplify(parse_expr(s, transformations=TR, local_dict=dict(a=a, b=b)), rational=True)

def same(p, q):
    if isinstance(p, tuple) or isinstance(q, tuple):
        return isinstance(p, tuple) and isinstance(q, tuple) and len(p) == len(q) and all(same(u, v) for u, v in zip(p, q))
    d = sp.sympify(p) - q
    if d.free_symbols: return sp.simplify(d) == 0
    return abs(sp.N(d, 30)) < 1e-12

errors = []
def value(id, need, compute):
    it = ITEMS[id]
    for frag in need:
        if frag not in it['question']: errors.append(f'{id}: question no longer contains {frag!r}')
    got = compute()
    opts = {o['key']: tex(o['text']) for o in it['options']}
    hits = [key for key, v in opts.items() if same(v, got)]
    vals = list(opts.values())
    if any(same(vals[i], vals[j]) for i in range(len(vals)) for j in range(i)): errors.append(f'{id}: two options are equal')
    if all(not isinstance(v, tuple) and v.is_number for v in vals) and vals != sorted(vals): errors.append(f'{id}: options not in size order')
    if hits != [it['answer']]: errors.append(f'{id}: computed {got}, options equal to it {hits}, key {it["answer"]}')
    return got

def step(p, bearing, d):
    """move d from p on a three-figure bearing; x east, y north"""
    return (p[0] + d*sp.sin(bearing*deg), p[1] + d*sp.cos(bearing*deg))
def bearing(frm, to):
    return sp.nsimplify(sp.simplify(sp.atan2(to[0]-frm[0], to[1]-frm[1])/deg) % 360)
def dist(p, q): return sp.sqrt(sum((u-v)**2 for u, v in zip(p, q)))
def shoelace(*P): return abs(sum(P[i][0]*P[(i+1) % len(P)][1] - P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P))))/2
def angle_at(q, p, r):
    """angle PQR at q, radians"""
    u = [s-t for s, t in zip(p, q)]; v = [s-t for s, t in zip(r, q)]
    return sp.acos(sum(s*t for s, t in zip(u, v))/(dist(p, q)*dist(r, q)))

value('mtr-01', ['2\\sin 60^\\circ\\times\\tan 30^\\circ'], lambda: 2*sp.sin(60*deg)*sp.tan(30*deg))
value('mtr-02', ['A(-3,\\,4)', 'B(5,\\,-2)', 'diameter', 'radius'], lambda: dist((-3, 4), (5, -2))/2)
def q03():
    A = (0, 0); B = step(A, 72, 1)
    return bearing(B, A)
value('mtr-03', ['B from A is 072', 'A from B'], q03)
value('mtr-04', ['3\\\\-1', '-2\\\\4', '2\\mathbf{a}-3\\mathbf{b}'], lambda: tuple(2*sp.Matrix([3, -1]) - 3*sp.Matrix([-2, 4])))
def q05():
    # foot of the cable at the origin, top of the mast at 6 m along a ray 60 degrees above the ground
    top = (6*sp.cos(60*deg), 6*sp.sin(60*deg)); assert dist((0, 0), top) == 6
    return top[1]
value('mtr-05', ['6 m long', '60^\\circ', 'with the ground', 'height'], q05)
def q06():
    V = [(12, 0), (0, 5), (-12, 0), (0, -5)]                 # diagonals 24 and 10, perpendicular bisectors of each other
    assert dist(V[0], V[2]) == 24 and dist(V[1], V[3]) == 10
    return sum(dist(V[i], V[(i+1) % 4]) for i in range(4))
value('mtr-06', ['10 cm and 24 cm', 'rhombus', 'perimeter'], q06)
def q07():
    h = sp.symbols('h', positive=True)
    s = sp.solve(sp.Eq(dist((0, 0, 0), (6, 2, h)), 7), h); assert len(s) == 1
    return 6*2*s[0]
value('mtr-07', ['2 cm by 6 cm', '7 cm', 'volume'], q07)
def q08():
    s = 6*sp.sqrt(2); A, B, C, D = (0, 0, 0), (s, 0, 0), (s, s, 0), (0, s, 0); V = (s/2, s/2, 8)
    foot = (V[0], V[1], 0)                                   # projection of V on the base
    th = angle_at(A, V, foot)
    assert sp.simplify(angle_at(A, V, C) - th) == 0          # same angle measured against the diagonal AC
    return sp.simplify(sp.tan(th))
value('mtr-08', ['6\\sqrt{2}', '8 cm', 'tangent', '$VA$ and the base'], q08)
def q09():
    P = (0, 0); Q = step(P, 20, 6); R = step(Q, 110, 6*sp.sqrt(3))
    return sp.nsimplify(round(float(sp.atan2(R[0], R[1])/deg) % 360, 9))
value('mtr-09', ['6 km', '020°', '6\\sqrt{3}', '110°', '$R$ from $P$'], q09)
def q10():
    A, B, C = (-2, 1), (4, 3), (7, 9); u, v = sp.symbols('u v')
    s = sp.solve([sp.Eq(B[0]-A[0], C[0]-u), sp.Eq(B[1]-A[1], C[1]-v)], [u, v])   # AB = DC for ABCD in order
    D = (s[u], s[v]); assert (D[0]-A[0], D[1]-A[1]) == (C[0]-B[0], C[1]-B[1])
    return D
value('mtr-10', ['A(-2,\\,1)', 'B(4,\\,3)', 'C(7,\\,9)', 'parallelogram'], q10)
def q11():
    v = sp.Matrix([2, 5]) + 2*sp.Matrix([k, -1]); s = sp.solve(sp.Eq(v[0]*1 - v[1]*4, 0), k); assert len(s) == 1
    return s[0]
value('mtr-11', ['2\\\\5', 'k\\\\-1', '4\\\\1', '\\mathbf{p}+2\\mathbf{q}', 'parallel'], q11)
def q12():
    c = sp.symbols('c', positive=True); A = (0, 0); B = (8*sp.cos(45*deg), 8*sp.sin(45*deg))
    # C on the ray from A along the x-axis with angle ACB = 30: slope of CB is -tan 30
    s = sp.solve(sp.Eq(B[1]/(c - B[0]), sp.tan(30*deg)), c); assert len(s) == 1
    C = (s[0], 0); assert abs(sp.N(angle_at(C, A, B)/deg) - 30) < 1e-9 and abs(sp.N(angle_at(A, B, C)/deg) - 45) < 1e-9
    return sp.simplify(dist(B, C))
value('mtr-12', ['AB=8', 'A=45^\\circ', 'C=30^\\circ', '$BC$'], q12)
def q13():
    Q = (0, 0); P = (-9, 0); R = (0, 12)                     # map centimetres
    return dist(P, R)*40000/sp.Integer(100*1000)             # cm -> km
value('mtr-13', ['1 : 40 000', '9 cm due west of village Q', '12 cm due north of Q', 'kilometres'], q13)
value('mtr-14', ['A(1,\\,2)', 'B(7,\\,4)', 'C(3,\\,8)'], lambda: shoelace((1, 2), (7, 4), (3, 8)))
def q15():
    p, q = sp.symbols('p q', positive=True)                  # legs: p opposite theta
    s = sp.solve([sp.Eq(p/12, sp.Rational(2, 3)), sp.Eq(p**2 + q**2, 144)], [p, q], dict=True); assert len(s) == 1
    return (p*q/2).subs(s[0])
value('mtr-15', ['12 cm', '\\frac{2}{3}', 'area'], q15)
def q16():
    # coefficients of a and b: work with a, b as independent symbols
    O, A, B = 0, a, b; Q = (O + A)/2; P = A + sp.Rational(2, 3)*(B - A)
    assert sp.simplify((P - A) - 2*(B - P)) == 0             # AP : PB = 2 : 1
    return sp.expand(P - Q)
value('mtr-16', ['midpoint of $OA$', 'AP:PB=2:1', '\\overrightarrow{QP}'], q16)
def q17():
    av, bv = sp.Matrix([1, 0]), sp.Matrix([0, 1])            # any non-parallel pair
    P = 2*av - bv; Q = 5*av + bv; R = k*av + 5*bv
    s = sp.solve(sp.Eq((Q-P).row_join(R-Q).det(), 0), k); assert len(s) == 1
    av, bv = sp.Matrix([2, 1]), sp.Matrix([-1, 3])           # and the same k for a different pair
    assert (3*av + 2*bv).row_join((s[0]-5)*av + 4*bv).det() == 0
    return s[0]
value('mtr-17', ['2\\mathbf{a}-\\mathbf{b}', '5\\mathbf{a}+\\mathbf{b}', 'k\\mathbf{a}+5\\mathbf{b}', 'straight line'], q17)
def q18():
    A, C, G = (0, 0, 0), (4, 4, 0), (4, 4, 4); M = tuple((u+v)/sp.Integer(2) for u, v in zip(C, G))
    foot = (M[0], M[1], 0)
    return sp.simplify(sp.cos(angle_at(A, M, foot)))
value('mtr-18', ['length 4 cm', 'midpoint of the vertical edge $CG$', 'cosine', '$AM$ and the base'], q18)
def q19():
    P, Q = sp.Point(0, 0), sp.Point(12, 0)
    L = sp.Line(P, sp.Point(*step(P, 60, 1))).intersection(sp.Line(Q, sp.Point(*step(Q, 315, 1))))[0]
    assert 0 < L.x < 12 and L.y > 0                          # foot of the perpendicular lies on the journey
    assert bearing(P, L) == 60 and bearing(Q, L) == 315
    return sp.simplify(L.y)
value('mtr-19', ['due east', '12 km', '060° from $P$', '315° from $Q$', 'shortest'], q19)
def q20():
    p = sp.symbols('p', real=True); A, B = (1, 4), (7, 2)
    s = sp.solve(sp.Eq(dist(A, (p, 0))**2, dist(B, (p, 0))**2), p); assert len(s) == 1
    return shoelace(A, B, (s[0], 0))
value('mtr-20', ['A(1,\\,4)', 'B(7,\\,2)', '$x$-axis', 'area'], q20)

done = {l.split("'")[1] for l in pathlib.Path(__file__).read_text().splitlines() if l.startswith("value('mtr-")}
if done != set(ITEMS): errors.append(f'not verified: {sorted(set(ITEMS) - done)}')
for it in ITEMS.values():
    if it.get('image') and not (ROOT / 'app/public' / it['image']).exists(): errors.append(f'{it["id"]}: image missing')
print('\n'.join(errors) or f'm_trig: all {len(ITEMS)} answers verified')
sys.exit(1 if errors else 0)
