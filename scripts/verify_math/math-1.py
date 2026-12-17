"""Independent re-computation of every answer in content/mocks/math-1.json.

Run:  ~/.local/bin/uv run -q --with sympy python scripts/verify_math/math-1.py
Each check derives the answer from the numbers in the stem (sympy, brute force or numeric
coordinates), compares it with the keyed option, and checks that no other option matches.
Exits non-zero on any mismatch.
"""
import json, math, pathlib, re, sys, itertools, random, collections
from fractions import Fraction as F
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor, rationalize

MOCK = 'math-1'
ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
mock = json.loads((ROOT / f'content/mocks/{MOCK}.json').read_text())
ITEMS = {int(i['id'][-2:]): i for i in mock['items']}
errors, checked = [], set()
random.seed(7)

# ---------- LaTeX option -> sympy
def _braces(s, i):
    """s[i] == '{' -> (content, index after closing brace)"""
    d = 0
    for j in range(i, len(s)):
        if s[j] == '{': d += 1
        elif s[j] == '}':
            d -= 1
            if d == 0: return s[i+1:j], j + 1
    raise ValueError(s)
def _arg(s, i):
    if s[i] == '{': return _braces(s, i)
    return s[i], i + 1
def tex(s):
    s = s.replace('^\\circ', '').replace('\\,', '').replace('\\left', '').replace('\\right', '').replace('\\circ', '').replace('^', '**')
    s = re.sub(r'\\mathbf\{(\w)\}', r'\1', s)
    out, i = '', 0
    while i < len(s):
        if s.startswith('\\frac', i):
            a, j = _arg(s, i + 5); b, j = _arg(s, j)
            mixed = re.search(r'\d$', out) is not None       # 1\frac23 = 1 + 2/3
            out += ('+' if mixed else '') + f'(({tex(a)})/({tex(b)}))'; i = j
        elif s.startswith('\\sqrt', i):
            a, j = _arg(s, i + 5); out += f'sqrt({tex(a)})'; i = j
        elif s.startswith('\\pi', i): out += ' pi '; i += 3
        elif s.startswith('\\times', i): out += '*'; i += 6
        elif s[i] == '{': a, j = _braces(s, i); out += f'({tex(a)})'; i = j
        else: out += s[i]; i += 1
    return out
TR = standard_transformations + (implicit_multiplication_application, convert_xor, rationalize)
def val(text):
    """value of an option: the first $...$ block if there is one, otherwise the leading number"""
    m = re.search(r'\$(.+?)\$', text)
    s = m.group(1) if m else re.match(r'\s*(-?[\d.]+)', text).group(1)
    s = re.sub(r'^\s*[a-zA-Z]\s*=', '', s)            # "x=5", "b=..."
    t = tex(s).strip()
    neg = t.startswith('-') and re.match(r'-\d+\+\(\(', t)   # -1\frac{1}{24} = -(1 + 1/24)
    e = parse_expr(t[1:] if neg else t, transformations=TR, local_dict=LOCALS)
    return -e if neg else e
LOCALS = {n: sp.Symbol(n) for n in 'a b c p q r x n T'.split()}
LOCALS.update(pi=sp.pi, sqrt=sp.sqrt)
def same(u, v):
    if isinstance(u, float) or isinstance(v, float): return abs(float(sp.N(u)) - float(sp.N(v))) < 1e-6   # measured value
    d = sp.simplify(sp.sympify(u) - sp.sympify(v))
    if d == 0: return True
    if d.free_symbols: return False
    return abs(complex(sp.N(d, 30))) < 1e-12

def item(n, *uses):
    it = ITEMS[n]; checked.add(n)
    for u in uses:
        if u not in it['question']: errors.append(f"{it['id']}: stem no longer contains {u!r}")
    return it
def opts(it): return [(o['key'], o['text']) for o in it['options']]
def decide(it, good, what=''):
    """good: list of keys that the independent computation accepts"""
    if good != [it['answer']]:
        errors.append(f"{it['id']}: key {it['answer']}, computed {good} {what}")
def num(n, value, *uses, ordered=True):
    """numeric/closed-form answer: exactly the keyed option equals `value`; options ascending"""
    it = item(n, *uses); vs = [(k, val(t)) for k, t in opts(it)]
    decide(it, [k for k, v in vs if same(v, value)], f'value {value}')
    fl = [float(sp.N(v)) for k, v in vs]
    if len(set(round(f, 9) for f in fl)) != len(fl): errors.append(f"{it['id']}: two options have equal value")
    if ordered and fl != sorted(fl): errors.append(f"{it['id']}: options not in ascending order {fl}")
def cond(n, pred, *uses, parse=val):
    """the keyed option is the only one for which pred(parsed option) holds"""
    it = item(n, *uses)
    decide(it, [k for k, t in opts(it) if pred(parse(t))])
def word(n, text_expected, *uses):
    it = item(n, *uses)
    decide(it, [k for k, t in opts(it) if t.strip() == text_expected], f'expected {text_expected!r}')
STATEMENTS = {(): 'none of them', (1,): '1 only', (2,): '2 only', (3,): '3 only', (1, 2): '1 and 2 only',
              (1, 3): '1 and 3 only', (2, 3): '2 and 3 only', (1, 2, 3): '1, 2 and 3'}
def close(u, v, tol=1e-9): return abs(float(u) - float(v)) < tol
def ang(v, p, q):
    a = (p[0]-v[0], p[1]-v[1]); b = (q[0]-v[0], q[1]-v[1])
    return math.degrees(math.acos((a[0]*b[0]+a[1]*b[1]) / math.hypot(*a) / math.hypot(*b)))
def meet(p, d, q, e):
    """intersection of p + s*d and q + u*e"""
    det = d[0]*(-e[1]) + e[0]*d[1]
    s = ((q[0]-p[0])*(-e[1]) + e[0]*(q[1]-p[1])) / det
    return (p[0]+s*d[0], p[1]+s*d[1])
def rd(deg): return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
x = sp.Symbol('x')

# ================= checks (numbers below are the data of each stem, never the key)
# 01 decimals: exact fractions
num(1, F('0.6') * F('0.35') / F('0.007'), r'0.6\times 0.35', '0.007')

# 02 ratio 3:4:8, Dana - Aida = 2000: brute force over totals
tot = [t for t in range(15, 200001, 15) if t * 8 // 15 - t * 3 // 15 == 2000]
assert len(tot) == 1
num(2, tot[0], '3:4:8', '2000')

# 03 build the figure with numeric coordinates for each offered x and measure angle BED
def bed(xv):
    xv = float(xv); a1, a2 = 2*xv + 5, 3*xv - 10
    if not (0 < a1 < 180 and 0 < a2 < 180): return False
    B, D = (0.0, 3.0), (0.0, 0.0)                       # AB and CD horizontal, A and C to the left
    E = meet(B, rd(180 + a1), D, rd(180 - a2))          # ray BE below BA, ray DE above DC
    if not (0 < E[1] < 3 and E[0] < 0): return False    # E between the lines, as drawn
    return close(ang(B, (-1, 3), E), a1) and close(ang(D, (-1, 0), E), a2) and close(ang(E, B, D), 85)
cond(3, bed, '(2x+5)', '(3x-10)', '85')

# 04 substitution
pv, qv = -3, 2
num(4, pv**2*qv - pv*qv**2 - (qv - pv), 'p^2q-pq^2-(q-p)', 'p=-3', 'q=2')

# 05 linear equation: solve, and substitute every option
eq5 = sp.Eq((3*x + 1)/4 - (x - 2)/3, 3)
sol5 = sp.solve(eq5, x); assert len(sol5) == 1
num(5, sol5[0], r'\frac{3x+1}{4}-\frac{x-2}{3}=3')
cond(5, lambda v: sp.simplify(eq5.lhs.subs(x, v) - 3) == 0)

# 06 line through (-2,7), (4,-5): x-intercept by exact two-point form
(x1, y1), (x2, y2) = (F(-2), F(7)), (F(4), F(-5))
num(6, x1 + (0 - y1) * (x2 - x1) / (y2 - y1), r'(-2,\,7)', r'(4,\,-5)')

# 07 perimeter of the shaded shape measured numerically along its boundary
N = 200000
arc = [(12 + 4*math.cos(math.radians(90 + 180*i/N)), 4 + 4*math.sin(math.radians(90 + 180*i/N))) for i in range(N + 1)]
path = [(12, 0), (0, 0), (0, 8)] + arc + [(12, 0)]
per = sum(math.dist(path[i], path[i+1]) for i in range(len(path) - 1))
it = item(7, '12 cm by 8 cm', 'semicircle')
decide(it, [k for k, t in opts(it) if close(sp.N(val(t)), per, 1e-6)], f'perimeter {per}')
num(7, 32 + 4*sp.pi)   # also checks ordering and distinctness

# 08 right angle at Q, hypotenuse 20, tan P = QR/PQ = 3/4
a_, b_ = sp.symbols('a_ b_', positive=True)
s8 = sp.solve([a_**2 + b_**2 - 400, b_/a_ - F(3, 4)], [a_, b_], dict=True); assert len(s8) == 1
num(8, s8[0][b_], 'PQR=90', 'PR=20', r'\tan P=\frac34')

# 09 recurring decimal as an exact geometric series
rec = sp.Sum(45 / sp.Integer(100)**sp.Symbol('k', integer=True), (sp.Symbol('k', integer=True), 1, sp.oo)).doit()
assert abs(float(rec) - 0.454545454545) < 1e-10
num(9, rec * (1 + F(5, 6)), r'0.\dot{4}\dot{5}', r'1\frac56')

# 10 rearrangement: put each offered b back into the formula with random numbers
def rearr(bexpr):
    for _ in range(40):
        av, cv, Tv = random.uniform(5, 9), random.uniform(1, 3), random.uniform(.5, 2)
        bv = float(bexpr.subs({LOCALS['a']: av, LOCALS['c']: cv, LOCALS['T']: Tv}))
        inside = (av - bv) / (2*cv)
        if inside < 0 or not close(3*math.sqrt(inside), Tv): return False
    return True
cond(10, rearr, r'T=3\sqrt{\frac{a-b}{2c}}')

# 11 tangent line: discriminant, and count intersections for every option
k = sp.Symbol('k')
ks = sp.solve(sp.discriminant(x**2 - 4*x + 5 - (2*x + k), x), k); assert len(ks) == 1
num(11, ks[0], 'y=2x+k', 'y=x^2-4x+5')
cond(11, lambda v: len(sp.solve(x**2 - 4*x + 5 - (2*x + v), x)) == 1)

# 12 y = c / x^2, x -> 0.8x
y0 = F(1) / F(5)**2; y1 = F(1) / (F(5) * F(8, 10))**2
num(12, (y1 - y0) / y0 * 100, 'inversely proportional to the square', '20%')

# 13 circle theorem by coordinates: unit circle, A at the bottom, tangent along +x
O, A = (0.0, 0.0), (0.0, -1.0)
found = []
for i in range(1, 3600):
    B = rd(-90 + i/10)
    if close(ang(A, (1, -1), B), 64, 1e-7): found.append(B)
assert len(found) == 1; B = found[0]
ab = math.dist(A, B)
Cs = [rd(-90 + j/10) for j in range(1, 3600) if close(math.dist(rd(-90 + j/10), B), ab, 1e-7) and math.dist(rd(-90 + j/10), A) > 1e-3]
assert len(Cs) == 1
num(13, round(ang(A, O, Cs[0]), 6), 'TAB=64', 'AB=BC', 'OAC')

# 14 quadratic through (-1,0), (5,0), (0,10): maximum
qa, qb, qc = sp.symbols('qa qb qc')
f14 = qa*x**2 + qb*x + qc
co = sp.solve([f14.subs(x, -1), f14.subs(x, 5), f14.subs(x, 0) - 10], [qa, qb, qc])
g14 = f14.subs(co); assert co[qa] < 0
num(14, max(g14.subs(x, F(i, 100)) for i in range(-300, 800)), r'(-1,\,0)', r'(5,\,0)', r'(0,\,10)', 'maximum')

# 15 garden: brute force over half-metre dimensions
sol = [(l, w) for l in [F(i, 2) for i in range(7, 400)] for w in [F(j, 2) for j in range(5, 400)]
       if (l + 3)*(w - 2) == l*w and (l - 3)*(w + 3) == l*w]
assert len(sol) == 1
num(15, 2*sum(sol[0]), 'increased by 3 m', 'decreased by 2 m', 'decreased by 3 m', 'increased by 3 m', 'perimeter')

# 16 rational expression: compare every option at many exact points
e16 = (2*x**2 + 5*x - 3)/(4*x**2 - 1) / ((x**2 - 9)/(2*x + 1))
pts = [F(n, 7) for n in range(-60, 61) if F(n, 7) not in (3, -3, F(1, 2), F(-1, 2))]
cond(16, lambda v: all(e16.subs(x, p) == v.subs(x, p) for p in pts), r'\frac{2x^2+5x-3}{4x^2-1}\div\frac{x^2-9}{2x+1}')

# 17 sector: angle from the area, then arc + two radii
th = sp.solve(sp.Eq(sp.Symbol('t')/360 * sp.pi * 10**2, 30*sp.pi), sp.Symbol('t'))[0]
num(17, th/360 * 2*sp.pi*10 + 2*10, 'radius 10 cm', r'30\pi', 'perimeter')

# 18 +20% then -15%, final = original + 160
pr = [p for p in range(1, 100001) if F(p) * F(120, 100) * F(85, 100) == p + 160]
assert len(pr) == 1
num(18, pr[0], '20%', '15%', '160 tenge more', 'original price')

# 19 upper bound of speed: largest ratio over the corner values of both intervals
ds = (F(150) - 5, F(150) + 5); ts = (F(16) - F(1, 2), F(16) + F(1, 2))
num(19, max(d/t for d in ds for t in ts), '150 m', 'nearest 10 m', '16 seconds', 'nearest second', 'upper bound')

# 20 regular polygons: brute force
ns = [n for n in range(3, 2000) if F(180*(2*n - 2), 2*n) - F(180*(n - 2), n) == 15]
assert len(ns) == 1
num(20, ns[0], '$2n$ sides', '15^\\circ', '$n$ sides')

# 21 integers satisfying both inequalities
num(21, sum(1 for v in range(-1000, 1001) if 5 - 2*v <= 11 and F(3*v + 1, 2) < 8), r'5-2x\le11', r'\frac{3x+1}{2}<8')

# 22 quadratic sequence: interpolate, check it is quadratic, 20th term
n_ = sp.Symbol('n_')
poly = sp.interpolate([(1, 5), (2, 12), (3, 23), (4, 38)], n_)
assert sp.degree(poly, n_) == 2
num(22, poly.subs(n_, 20), '5, 12, 23, 38', '20th')

# 23 film orders: all 120 permutations
films = ['C1', 'C2', 'D', 'X', 'Y']
okp = 0
for p in itertools.permutations(films):
    i1, i2 = p.index('C1'), p.index('C2')
    if p.index('D') in (0, 4) and abs(i1 - i2) != 1: okp += 1
num(23, okp, 'Five different films', 'Two of them are comedies', 'documentary must be shown first or last', 'must not be shown one immediately after the other')

# 24 statements for a < b < 0: exhaustive exact grid, a statement "must be true" if it never fails
grid = [F(-i, 6) for i in range(1, 60)]
pairs = [(a, b) for a in grid for b in grid if a < b]
st = {1: lambda a, b: a*a > a*b, 2: lambda a, b: 1/a < 1/b, 3: lambda a, b: (a + b)**2 > (a - b)**2}
true = tuple(s for s in (1, 2, 3) if all(st[s](a, b) for a, b in pairs))
word(24, STATEMENTS[true], 'a<b<0', '1. $a^2>ab$', r'2. $\frac1a<\frac1b$', '3. $(a+b)^2>(a-b)^2$')

# 25 difference of squares of the roots
r1, r2 = sp.solve(x**2 - 6*x + 4, x)
num(25, sp.Abs(sp.expand(r1**2 - r2**2)), 'x^2-6x+4=0', 'positive difference between the squares')

# 26 count roots of 2cos^2 x = cos x on [0, 360]: exact test on a 0.25-degree grid + sign changes between
def f26(d): c = sp.cos(sp.pi * sp.Rational(d) / 180); return sp.simplify(2*c**2 - c)
zeros = [d for d in range(0, 361) if f26(d) == 0]
fl = lambda d: 2*math.cos(math.radians(d))**2 - math.cos(math.radians(d))
g = [i/4 for i in range(0, 1441)]
crossings = sum(1 for u, v in zip(g, g[1:]) if fl(u)*fl(v) < 0 and not any(u <= z <= v for z in zeros))
num(26, len(zeros) + crossings, r'2\cos^2x=\cos x', r'0^\circ\le x\le360^\circ')

# 27 similar strips: shoelace areas in real coordinates, scaled so that DEGF = 10
def shoe(P): return abs(sum(P[i][0]*P[(i+1) % len(P)][1] - P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P)))) / 2
A_, B_, C_ = (F(3), F(7)), (F(0), F(0)), (F(9), F(0))
on = lambda P, Q, t: (P[0] + (Q[0]-P[0])*t, P[1] + (Q[1]-P[1])*t)
AD, DF, FB = 4, 2, 2; AB = AD + DF + FB
D_, F_ = on(A_, B_, F(AD, AB)), on(A_, B_, F(AD + DF, AB))
E_, G_ = on(A_, C_, F(AD, AB)), on(A_, C_, F(AD + DF, AB))     # parallels cut AC in the same ratio
num(27, shoe([F_, G_, C_, B_]) * 10 / shoe([D_, E_, G_, F_]), '$AD=4$', '$DF=2$', '$FB=2$', '$DEGF$ is 10', '$FGCB$')

# 28 x^2 - kx + 36 = 0 with two different integer roots, k > 0
ks = [kk for kk in range(1, 2000) if len({r for r in range(-2000, 2001) if r*r - kk*r + 36 == 0}) == 2]
num(28, sum(ks), 'x^2-kx+36=0', 'positive integer', 'two different integer solutions', 'sum')

# 29 alloys: brute force over whole-kilogram mixtures, reduce to lowest terms
mix = {F(mx, my) for mx in range(1, 60) for my in range(1, 60)
       if F(3, 5)*mx + F(1, 4)*my == F(2, 5)*mx + F(3, 4)*my}
assert len(mix) == 1; rr = mix.pop()
word(29, f'${rr.numerator}:{rr.denominator}$', '$3:2$', '$1:3$', 'should X and Y', 'equal masses of copper and zinc')
vs = [F(*map(int, re.findall(r'\d+', t))) for k_, t in opts(ITEMS[29])]
if vs != sorted(vs) or len(set(vs)) != 5: errors.append('math-1-29: ratio options not ascending/distinct')

# 30 tower in 3-D coordinates (east, north, up): test each offered height
def tower(h):
    h = float(sp.N(h))
    A3 = (0, -h / math.tan(math.radians(30)), 0); B3 = (h / math.tan(math.radians(45)), 0, 0); T3 = (0, 0, h)
    elev = lambda P: math.degrees(math.atan2(T3[2], math.dist(P, (0, 0, 0))))
    return close(elev(A3), 30) and close(elev(B3), 45) and close(math.dist(A3, B3), 40)
cond(30, tower, 'due south', 'due east', '$30^\\circ$ from $A$', '$45^\\circ$ from $B$', '40 m')
num(30, 20)

# ---------- structure
want = dict(m_number=4, m_ratio=4, m_algebra=4, m_equations=6, m_graphs=4, m_angles=3, m_mensuration=3, m_trig=2)
got = collections.Counter(i['type'] for i in mock['items'])
if dict(got) != want: errors.append(f'type distribution {dict(got)}')
if len(mock['items']) != 30 or [i['id'] for i in mock['items']] != [f'{MOCK}-{k:02d}' for k in range(1, 31)]: errors.append('ids')
for k, it in ITEMS.items():
    if k not in checked: errors.append(f"{it['id']}: no independent check")
    keys = [o['key'] for o in it['options']]
    if set(it['whyWrong']) != set(keys) - {it['answer']}: errors.append(f"{it['id']}: whyWrong keys")
    for s in [it['question'], it['explanation'], *it['whyWrong'].values(), *(o['text'] for o in it['options'])]:
        if s.count('$') % 2: errors.append(f"{it['id']}: unbalanced $ in {s[:40]!r}")
    if 'image' in it and not (ROOT / 'app/public' / it['image']).exists(): errors.append(f"{it['id']}: image missing")
print(f'{MOCK}: {len(checked)}/30 items recomputed, answers', ''.join(ITEMS[k]['answer'] for k in sorted(ITEMS)))
print('\n'.join(errors) or 'OK')
sys.exit(1 if errors else 0)
