"""Recompute every m_graphs answer from the givens (sympy), compare with the keyed option, and check
that no other option is equal or also satisfies the condition. Exits 1 on any mismatch.
Run: ~/.local/bin/uv run -q --with sympy python scripts/verify_math/m_graphs.py"""
import json, math, pathlib, re, sys
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor

ROOT = pathlib.Path(__file__).resolve().parents[2]
ITEMS = {i['id']: i for i in json.loads((ROOT / 'content/items/m_graphs.json').read_text())}
x, y, n, k, t = sp.symbols('x y n k t', real=True)
TR = standard_transformations + (implicit_multiplication_application, convert_xor)

def tex(s):
    """LaTeX option text -> sympy expression, tuple of expressions, or minutes for a clock time."""
    s = s.strip().strip('$').replace('°', '')
    if re.fullmatch(r'\d\d:\d\d', s): return sp.Integer(int(s[:2])*60 + int(s[3:]))
    s = re.sub(r'^y\s*=', '', s)
    s = s.replace('\\left', '').replace('\\right', '').replace('\\,', '').replace('\\times', '*').replace('−', '-')
    while '\\frac' in s or '\\sqrt' in s:
        s2 = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'((\1)/(\2))', s)
        s2 = re.sub(r'\\sqrt\{([^{}]*)\}', r'sqrt(\1)', s2)
        assert s2 != s, s
        s = s2
    m = re.fullmatch(r'\(([^(),]+),([^(),]+)\)', s)
    if m: return tuple(parse_expr(p, transformations=TR, local_dict=dict(x=x, n=n), evaluate=True) for p in m.groups())
    return sp.nsimplify(parse_expr(s, transformations=TR, local_dict=dict(x=x, n=n)), rational=True)

def same(a, b):
    if isinstance(a, tuple) or isinstance(b, tuple):
        return isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and all(same(p, q) for p, q in zip(a, b))
    d = sp.sympify(a) - b
    if d.free_symbols: return sp.simplify(d) == 0
    return abs(sp.N(d, 30)) < 1e-12

errors = []
def value(id, need, compute):
    """compute() returns the answer; exactly the keyed option must equal it."""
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

def which(id, need, ok):
    """ok(option) says whether an option satisfies the condition of the question; exactly the key must."""
    it = ITEMS[id]
    for frag in need:
        if frag not in it['question']: errors.append(f'{id}: question no longer contains {frag!r}')
    hits = [o['key'] for o in it['options'] if ok(tex(o['text']))]
    if hits != [it['answer']]: errors.append(f'{id}: options satisfying the condition {hits}, key {it["answer"]}')

def line_through(p, q):
    m = sp.Rational(q[1]-p[1], q[0]-p[0]); return m, p[1] - m*p[0]

# 01 gradient of 5x + 2y = 30
value('mgr-01', ['5x+2y=30'], lambda: sp.diff(sp.solve(sp.Eq(5*x + 2*y, 30), y)[0], x))
# 02, 10 nth-term formulas: test every option against the listed terms, and fit the polynomial independently
def seq(id, terms, deg):
    which(id, [', '.join(map(str, terms))], lambda e: all(e.subs(n, i+1) == v for i, v in enumerate(terms)))
    fit = sp.interpolate(list(zip(range(1, len(terms)+1), terms)), n)
    assert sp.degree(fit, n) == deg, (id, fit)
    value(id, [], lambda: fit)
seq('mgr-02', [11, 8, 5, 2], 1)
seq('mgr-10', [5, 12, 23, 38], 2)
# 03 turning point of y = (x+3)^2 - 7
def q03():
    f = (x+3)**2 - 7; x0 = sp.solve(sp.diff(f, x), x); assert len(x0) == 1
    return (x0[0], f.subs(x, x0[0]))
value('mgr-03', ['(x+3)^2-7'], q03)
# 04 distance-time graph (points as drawn in the SVG): speed on the last leg in km/h
G04 = [(0, 0), (20, 6), (35, 6), (60, 16)]
def q04():
    svg = (ROOT / 'app/public/img/mgr-04.svg').read_text()
    for lab in ('>20<', '>35<', '>60<', '>6<', '>16<'): assert lab in svg, lab
    assert G04[1][1] == G04[2][1]                       # the stop
    (t0, d0), (t1, d1) = G04[2], G04[3]
    return sp.Rational(d1-d0, t1-t0)*60
value('mgr-04', ['after the stop', 'km/h'], q04)
# 05 which curve passes through the three marked points and is defined at them
P05 = [(-2, 4), (-1, 2), (0, 1)]
def ok05(e):
    try: return all(sp.simplify(e.subs(x, a) - b) == 0 for a, b in P05)
    except Exception: return False
which('mgr-05', [], lambda e: ok05(e) and not e.subs(x, 0).has(sp.zoo))
# 06 term-to-term rule
def q06():
    u = 4
    for _ in range(4): u = 2*u - 5
    return u
value('mgr-06', ['is 4', 'doubling', 'subtracting 5', 'fifth'], q06)
# 07 perpendicular through Q meets the y-axis
def q07():
    P, Q = (-2, 5), (4, 2); m, _ = line_through(P, Q); mp = sp.symbols('mp')
    mp = sp.solve(sp.Eq(m*mp, -1), mp)[0]
    return (0, Q[1] - mp*Q[0])
value('mgr-07', ['P(-2,\\,5)', 'Q(4,\\,2)', 'perpendicular', 'through $Q$'], q07)
# 08 quadratic with roots -2 and 8: minimum value
def q08():
    b, c = sp.symbols('b c'); f = x**2 + b*x + c
    s = sp.solve([f.subs(x, -2), f.subs(x, 8)], [b, c]); f = f.subs(s)
    return min(f.subs(x, r) for r in sp.solve(sp.diff(f, x), x))
value('mgr-08', ['$-2$ and $8$', 'x^2+bx+c'], q08)
# 09 speed-time trapezium, area 700: acceleration on the first 10 s
def q09():
    V = sp.symbols('V', positive=True); pts = [(0, 0), (10, V), (30, V), (50, 0)]
    area = sum((b[0]-a[0])*(a[1]+b[1])/2 for a, b in zip(pts, pts[1:]))
    v = sp.solve(sp.Eq(area, 700), V); assert len(v) == 1
    return v[0]/10
value('mgr-09', ['700 m', 'first 10 seconds'], q09)
# 11 sin x = sin 35 on [0, 720]: brute force over whole degrees, then sum
def q11():
    target = math.sin(math.radians(35))
    roots = [d for d in range(0, 721) if abs(math.sin(math.radians(d)) - target) < 1e-9]
    assert len(roots) == 4 and roots[0] == 35, roots
    return sum(roots)
value('mgr-11', ['720', '35', 'four points'], q11)
# 12 perpendicular lines
def q12():
    m1 = sp.diff(sp.solve(sp.Eq((k+1)*x - 2*y, 5), y)[0], x); m2 = sp.diff(sp.solve(sp.Eq(4*x + 6*y, 1), y)[0], x)
    s = sp.solve(sp.Eq(m1*m2, -1), k); assert len(s) == 1
    return s[0]
value('mgr-12', ['(k+1)x-2y=5', '4x+6y=1', 'perpendicular'], q12)
# 13 tangent gradient minus average speed; the drawn curve d = t^2/2 + t must agree with the stated tangent
def q13():
    d = t**2/2 + t; assert d.subs(t, 0) == 0 and d.subs(t, 4) == 12
    m, c = line_through((2, 2), (6, 22)); assert m == sp.diff(d, t).subs(t, 4) and m*4 + c == 12
    return m - sp.Rational(12, 4)
value('mgr-13', ['P(4,\\,12)', '(2,\\,2)', '(6,\\,22)', 'first 4 seconds'], q13)
# 14 y = a k^x through (1,6), (3,54)
def q14():
    a, kk = sp.symbols('a kk', positive=True)
    s = sp.solve([sp.Eq(a*kk, 6), sp.Eq(a*kk**3, 54)], [a, kk], dict=True); assert len(s) == 1
    return (a*kk**0).subs(s[0])
value('mgr-14', ['(1,\\,6)', '(3,\\,54)', 'positive'], q14)
# 15 cubic as drawn: crosses at -2, touches at 1, y-intercept 2, rises on the right
def ok15(e):
    return (e.subs(x, -2) == 0 and e.subs(x, 1) == 0 and sp.diff(e, x).subs(x, 1) == 0 and sp.diff(e, x).subs(x, -2) != 0
            and e.subs(x, 0) == 2 and e.subs(x, 5) > 0)
which('mgr-15', ['touches the $x$-axis at $1$'], ok15)
assert all(lab in (ROOT / 'app/public/img/mgr-15.svg').read_text() for lab in ('>−2<', '>1<', '>2<'))
# 16 triangle ABC
def q16():
    L = sp.Eq(2*x + y, 6); A = sp.Point(0, sp.solve(L.subs(x, 0), y)[0]); B = sp.Point(sp.solve(L.subs(y, 0), x)[0], 0)
    C = sp.Line(A, B).perpendicular_line(A).intersection(sp.Line(sp.Point(0, 0), sp.Point(1, 0)))[0]
    return abs(sp.Triangle(A, B, C).area)
value('mgr-16', ['2x+y=6', 'perpendicular to $AB$'], q16)
# 17 turning point on y = 2x - 17, distance between roots
def q17():
    f = x**2 - 8*x + k; x0 = sp.solve(sp.diff(f, x), x)[0]
    kv = sp.solve(sp.Eq(f.subs(x, x0), 2*x0 - 17), k); assert len(kv) == 1
    r = sp.solve(f.subs(k, kv[0]), x); assert len(r) == 2
    return abs(r[0] - r[1])
value('mgr-17', ['x^2-8x+k', '2x-17'], q17)
# 18 n^2 + pn + q
def q18():
    p, q = sp.symbols('p q'); u = n**2 + p*n + q
    s = sp.solve([sp.Eq(u.subs(n, 3), 4), sp.Eq(u.subs(n, 7), 40)], [p, q])
    return u.subs(s).subs(n, 10)
value('mgr-18', ['n^2+pn+q', '3rd term is 4', '7th term is 40', '10th'], q18)
# 19 meeting time (minutes after midnight); positions measured from P
def q19():
    aida = sp.Rational(60, 90)*(t - 600)                 # 10:00 -> 11:30, 0 -> 60 km
    boris = 60 - sp.Rational(60, 180)*(t - 630)          # 10:30 -> 13:30, 60 -> 0 km
    s = sp.solve(sp.Eq(aida, boris), t); assert len(s) == 1 and 630 <= s[0] <= 690
    return s[0]
value('mgr-19', ['60 km', '10:00', '11:30', '10:30', '13:30'], q19)
# 20 chord of y = 12/x at x = -6 and x = 1, triangle with the axes
def q20():
    f = 12/x; m, c = line_through((-6, f.subs(x, -6)), (1, f.subs(x, 1)))
    return abs(c * (-c/m)) / 2
value('mgr-20', ['\\frac{12}{x}', 'x=-6', 'x=1'], q20)

# every item checked, every image present
done = {l.split("'")[1] for l in pathlib.Path(__file__).read_text().splitlines() if re.match(r"\s*(value|which|seq)\('mgr-", l)}
if done != set(ITEMS): errors.append(f'not verified: {sorted(set(ITEMS) - done)}')
for it in ITEMS.values():
    if it.get('image') and not (ROOT / 'app/public' / it['image']).exists(): errors.append(f'{it["id"]}: image missing')
print('\n'.join(errors) or f'm_graphs: all {len(ITEMS)} answers verified')
sys.exit(1 if errors else 0)
