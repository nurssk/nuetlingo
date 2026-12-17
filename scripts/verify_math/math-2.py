"""Independent re-computation of every answer in content/mocks/math-2.json.

Run:  ~/.local/bin/uv run -q --with sympy python scripts/verify_math/math-2.py
Each check derives the answer from the numbers in the stem (sympy, brute force or numeric
coordinates), compares it with the keyed option, and checks that no other option matches.
Exits non-zero on any mismatch.
"""
import json, math, pathlib, re, sys, itertools, random, collections
from fractions import Fraction as F
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor, rationalize

MOCK = 'math-2'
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
# 01 order of operations with mixed numbers
num(1, (2 + F(1, 3)) - (1 + F(1, 2)) / F(9, 4), r'2\frac13-1\frac12\div\frac94')

# 02 expansion: polynomial identity for each option
e2 = sp.expand((3*x - 2)**2 - (x + 1)*(9*x - 4))
cond(2, lambda v: sp.expand(v - e2) == 0, '(3x-2)^2-(x+1)(9x-4)')

# 03 perpendicular line: every option is tested for gradient and for the point
def line(t):
    m = re.fullmatch(r'\$(\d*)x([+-]\d*)y=(-?\d+)\$', t.strip())
    return (int(m.group(1) or 1), int(m.group(2) + ('1' if m.group(2) in '+-' else '')), int(m.group(3)))
def perp(abc):
    a, b, c = abc
    return 2*a + 3*b == 0 and a*4 + b*(-1) == c          # normals (2,3) and (a,b) perpendicular; passes through (4,-1)
cond(3, perp, '2x+3y=12', 'perpendicular', r'(4,\,-1)', parse=line)

# 04 parallelogram in coordinates, E = second point of BC at distance AB from A
B, C = (0.0, 0.0), (7.0, 0.0)
found = []
for t in range(1, 1800):
    A = (4.2*rd(t/10)[0], 4.2*rd(t/10)[1]); D = (A[0] + 7, A[1])
    if close(ang(C, B, D), 112, 1e-7): found.append(A)
assert len(found) == 1; A = found[0]
Es = [(e/100000, 0.0) for e in range(1, 700000) if abs(math.dist(A, (e/100000, 0.0)) - 4.2) < 2e-6]
assert Es and max(p[0] for p in Es) - min(p[0] for p in Es) < 1e-3
num(4, round(ang(A, B, Es[0]), 3), 'parallelogram', 'BCD=112', '$AE=AB$', 'BAE')

# 05 word equation: test every option, and solve
cond(5, lambda v: 3*(v + 7) == 5*v - 5, 'Adding 7', 'multiplying the result by 3', 'multiplying the number by 5', 'subtracting 5')
num(5, sp.solve(sp.Eq(3*(x + 7), 5*x - 5), x)[0])

# 06 map scale 1:50000, 6 cm^2 -> km^2 through real centimetres
cm_per_km = 100 * 1000
num(6, F(6 * 50000**2, cm_per_km**2), r'1:50\,000', '6 cm²', 'km²')

# 07 pool: integrate the depth along the length numerically, then litres / rate
n = 100000
vol = sum((1 + (2 - 1)*(i + .5)/n) * (10/n) for i in range(n)) * 5          # m^3
hours = vol * 1000 / 500 / 60
it = item(7, '10 m long', '5 m wide', '1 m', '2 m', '500 litres per minute', 'hours')
decide(it, [k for k, t in opts(it) if close(sp.N(val(t)), hours, 1e-6)], f'{hours} h')
num(7, F(5, 2))

# 08 inequality: compare each option's solution set with the original on an exact grid
def ineq(t):
    m = re.fullmatch(r'\$x([<>])(.+)\$', t.strip()); return m.group(1), val('$' + m.group(2) + '$')
grid = [F(i, 20) for i in range(-400, 401)]
orig = [7 - 3*(g + 2) > 2*g - 9 for g in grid]
cond(8, lambda sv: [(g < sv[1]) if sv[0] == '<' else (g > sv[1]) for g in grid] == orig, '7-3(x+2)>2x-9', parse=ineq)

# 09 factors of 720 that are multiples of 12
num(9, sum(1 for d in range(1, 721) if 720 % d == 0 and d % 12 == 0), '720', 'multiples of 12')

# 10 make q the subject: substitute each option into the original relation
def subj(qe):
    for _ in range(40):
        pv, rv = F(random.randint(1, 9)), F(random.randint(40, 90))
        qv = qe.subs({LOCALS['p']: pv, LOCALS['r']: rv})
        if qv == 0 or 1/pv != 2/qv + 3/rv: return False
    return True
cond(10, subj, r'\frac1p=\frac2q+\frac3r')

# 11 speed-time graph: for each offered deceleration, V = 10d and the area must be 420
def area(d):
    V = float(d) * (30 - 20)
    f = lambda t: V*t/8 if t < 8 else V if t < 20 else V*(30 - t)/10
    n = 30000
    return close(sum(f((i + .5)*30/n) for i in range(n)) * 30/n, 420, 1e-3)
cond(11, area, '420 m', '30 seconds', 'last 10 seconds')
num(11, 2)

# 12 depreciation: year by year
v = F(100); v -= v*F(10, 100)
for _ in range(2): v -= v*F(20, 100)
num(12, 100 - v, 'loses 10%', 'next two years', '20%')

# 13 line and curve: intersection points and distance
y = sp.Symbol('y')
pts = sp.solve([2*x - y - 3, x**2 - x*y + y**2 - 9], [x, y]); assert len(pts) == 2
num(13, sp.sqrt((pts[0][0] - pts[1][0])**2 + (pts[0][1] - pts[1][1])**2), '2x-y=3', 'x^2-xy+y^2=9')

# 14 vectors: real coordinates for a and b, then express AN in the basis (a, b)
av, bv = sp.Matrix([2, 5]), sp.Matrix([8, 1])
Mv = av + (bv - av) * F(1, 1 + 3); Nv = Mv / 2
ANv = Nv - av
def vec(e): return sp.simplify(e.subs({LOCALS['a']: 0, LOCALS['b']: 0})) == 0 and (e.coeff(LOCALS['a'])*av + e.coeff(LOCALS['b'])*bv) == ANv
cond(14, vec, 'AM:MB=1:3', 'midpoint of $OM$', r'\overrightarrow{AN}')

# 15 surds
num(15, sp.Integer(6)/(3 - sp.sqrt(3)) - sp.sqrt(27), r'\frac{6}{3-\sqrt3}-\sqrt{27}')

# 16 enlargement then rotation, done with matrices
P, Cn = sp.Matrix([5, 2]), sp.Matrix([2, 1])
img = Cn + (-2)*(P - Cn)
th = -sp.pi/2                                           # clockwise
img = sp.Matrix([[sp.cos(th), -sp.sin(th)], [sp.sin(th), sp.cos(th)]]) * img
def pt(t): return tuple(int(v) for v in re.findall(r'-?\d+', t.replace('\\,', '')))
cond(16, lambda p: p == tuple(img), r'P(5,\,2)', 'scale factor $-2$', r'centre $(2,\,1)$', 'clockwise about the origin', parse=pt)

# 17 frame: test every option, and solve
cond(17, lambda w: (15 + 2*w)*(10 + 2*w) == 2*15*10, '15 cm by 10 cm', 'uniform width', 'twice the area')
num(17, [s for s in sp.solve((15 + 2*x)*(10 + 2*x) - 300, x) if s > 0][0])

# 18 cylinder + hemisphere: surface measured numerically (rings of the surface of revolution)
def rev(f, df, lo, hi, n=200000):       # area of the surface obtained by rotating r=f(z)
    h = (hi - lo)/n
    return sum(2*math.pi*f(lo + (i + .5)*h)*math.sqrt(1 + df(lo + (i + .5)*h)**2)*h for i in range(n))
side = rev(lambda z: 3, lambda z: 0, 0, 10)
dome = rev(lambda z: math.sqrt(9 - z*z), lambda z: -z/math.sqrt(9 - z*z), 0, 3 - 1e-9)
base = sum(2*math.pi*(i + .5)*3/100000*3/100000 for i in range(100000))
it = item(18, 'radius 3 cm', 'height 10 cm', 'hemisphere of radius 3 cm', 'one end', 'total surface area')
decide(it, [k for k, t in opts(it) if close(sp.N(val(t)), side + dome + base, 1e-2)], f'{(side + dome + base)/math.pi} pi')
num(18, 87*sp.pi)

# 19 rational equation: sum of the solutions
num(19, sum(sp.solve(sp.Eq(2/x + 3/(x + 1), 2), x)), r'\frac2x+\frac{3}{x+1}=2', 'sum')

# 20 club: brute force
cl = [(a, c) for a in range(7, 2000) for c in range(1, 1200) if 3*a == 5*c and 5*(a - 6) == 7*(c + 6)]
assert len(cl) == 1
num(20, cl[0][0] - 6 + cl[0][1] + 6, '$5:3$', '6 adults leave', '6 children join', '$7:5$', 'now')

# 21 indices: numeric comparison at several positive x
def idx(e): return all(abs(float(e.subs(x, v)) - (27*v**6)**(2/3) * (9*v**4)**(-1/2)) < 1e-9*max(1, v**6) for v in (0.5, 1.0, 1.7, 2.0, 3.1))
cond(21, idx, r'(27x^6)^{\frac23}\times(9x^4)^{-\frac12}')

# 22 exponential through (-2, 9)
kk = sp.Symbol('kk', positive=True)
kv = sp.solve(sp.Eq(kk**-2, 9), kk); assert len(kv) == 1
num(22, kv[0]**sp.Rational(3, 2), 'y=k^x', r'(-2,\,9)', r'x=\frac32')

# 23 numbers 5a3b divisible by 12
num(23, sum(1 for a in range(10) for b in range(10) if (5000 + 100*a + 30 + b) % 12 == 0), '5a3b', 'divisible by 12')

# 24 multiples of 8 for every n up to 5000
ex = {1: lambda n: (n + 1)**2 - (n - 1)**2, 2: lambda n: (2*n + 3)**2 - (2*n - 1)**2, 3: lambda n: (2*n + 1)**2 - 1}
true = tuple(s for s in (1, 2, 3) if all(ex[s](n) % 8 == 0 for n in range(1, 5001)))
word(24, STATEMENTS[true], 'multiple of 8', '1. $(n+1)^2-(n-1)^2$', '2. $(2n+3)^2-(2n-1)^2$', '3. $(2n+1)^2-1$')

# 25 similar solids: area factor 1.44 -> volume factor
kf = sp.sqrt(F(144, 100))
num(25, (kf**3 - 1) * 100, '44% greater', 'similar', 'mass')

# 26 cyclic quadrilateral: build the figure for each offered angle BAD and test whether A, B, C, D are concyclic
def cyclic(xv):
    xv = float(xv); A, B = (0.0, 0.0), (1.0, 0.0); D = (1.25*rd(xv)[0], 1.25*rd(xv)[1])
    Fp = meet(D, rd(-44), A, (1, 0))                    # DF meets line AB at 44 degrees
    Ep = meet(B, rd(xv + 30), A, rd(xv))                # BE meets line AD at 30 degrees
    if not (Fp[0] > 1 and math.hypot(*Ep) > 1.25): return False
    if not (close(ang(Fp, A, D), 44, 1e-7) and close(ang(Ep, A, B), 30, 1e-7)): return False
    Cp = meet(B, (Ep[0] - B[0], Ep[1] - B[1]), D, (Fp[0] - D[0], Fp[1] - D[1]))
    cx = 0.5; cy = (D[0]**2 + D[1]**2 - D[0]) / (2*D[1])
    return close(math.dist(Cp, (cx, cy)), math.hypot(cx, cy), 1e-9)
cond(26, cyclic, 'AEB=30', 'AFD=44', 'BAD', 'points on a circle')

# 27 cubic: touches at -1 (f = f' = 0), crosses at 2, f(0) = -4
c3, c2, c1, c0 = sp.symbols('c3 c2 c1 c0')
f27 = c3*x**3 + c2*x**2 + c1*x + c0
co = sp.solve([f27.subs(x, -1), sp.diff(f27, x).subs(x, -1), f27.subs(x, 2), f27.subs(x, 0) + 4], [c3, c2, c1, c0])
num(27, f27.subs(co).subs(x, 3), r'touches the $x$-axis at $(-1,\,0)$', r'$(2,\,0)$', r'$(0,\,-4)$', 'f(3)')

# 28 range of x^2 - xy on the rectangle: exact grid (step 1/8) gives min and max; continuity fills the interval
gx = [F(i, 8) for i in range(-32, 25)]; gy = [F(j, 8) for j in range(-16, 33)]
vals = [a*a - a*b for a in gx for b in gy]
lo, hi = min(vals), max(vals)
fine = min(a*a - a*b for a in [F(i, 64) for i in range(-256, 193)] for b in (F(-2), F(4)))   # finer in x, extreme y
assert fine == lo
def rng(t): return tuple(int(v) for v in re.findall(r'(-?\d+)\\le', t) + re.findall(r'\\le(-?\d+)', t))
cond(28, lambda p: p == (lo, hi), r'-4\le x\le3', r'-2\le y\le4', 'x^2-xy', parse=rng)

# 29 lens between the two arcs: numeric area of {inside circle A} and {inside circle C}, both of radius 6
A = (0.0, 0.0); B = (6*rd(-30)[0], 6*rd(-30)[1]); D = (6*rd(30)[0], 6*rd(30)[1]); C = (B[0] + D[0], B[1] + D[1])
assert close(math.dist(B, C), 6) and close(math.dist(C, D), 6) and close(ang(A, B, D), 60)
n = 400000; x0, x1 = C[0] - 6, 6.0; h = (x1 - x0)/n; lens = 0
for i in range(n):
    xx = x0 + (i + .5)*h
    lens += 2*min(math.sqrt(max(36 - xx*xx, 0)), math.sqrt(max(36 - (xx - C[0])**2, 0)))*h
it = item(29, 'rhombus with side 6 cm', 'BAD=60', 'centre $A$', 'centre $C$', 'between the two arcs')
decide(it, [k for k, t in opts(it) if close(sp.N(val(t)), lens, 1e-4)], f'area {lens}')
num(29, 12*sp.pi - 18*sp.sqrt(3))

# 30 bearings with coordinates (east, north)
step = lambda P, dist, brg: (P[0] + dist*math.sin(math.radians(brg)), P[1] + dist*math.cos(math.radians(brg)))
A = (0.0, 0.0); B = step(A, 8*math.sqrt(3), 50); C = step(B, 8, 140)
brg = math.degrees(math.atan2(A[0] - C[0], A[1] - C[1])) % 360
b30 = [int(re.search(r'\d+', t).group()) for k_, t in opts(ITEMS[30])]
if b30 != sorted(set(b30)): errors.append('math-2-30: options not ascending/distinct')
cond(30, lambda b: close(b, brg, 1e-6), r'8\sqrt3', '050', '8 km', '140', 'bearing of $A$ from $C$', parse=lambda t: int(re.search(r'\d+', t).group()))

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
