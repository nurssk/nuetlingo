"""Recompute every m_equations answer from the question text itself.
Run: ~/.local/bin/uv run -q --with sympy python scripts/verify_math/m_equations.py"""
import json, math, pathlib, re, sys
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor, rationalize

ROOT = pathlib.Path(__file__).resolve().parents[2]
ITEMS = {i['id']: i for i in json.loads((ROOT / 'content/items/m_equations.json').read_text())}
SYM = {c: sp.Symbol(c, real=True) for c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'}
TR = standard_transformations + (convert_xor, rationalize, implicit_multiplication_application)

def group(s, i):
    """s[i] == '{' -> (content, index after the closing brace)"""
    depth = 0
    for j in range(i, len(s)):
        depth += (s[j] == '{') - (s[j] == '}')
        if depth == 0: return s[i+1:j], j + 1
    raise ValueError(s)

def plain(s):
    s = s.replace(r'\left', '').replace(r'\right', '').replace(r'\times', '*').replace(r'\div', '/')
    out, i = '', 0
    while i < len(s):
        if s.startswith(r'\frac', i):
            a, j = group(s, i + 5); b, i = group(s, j); out += f'((({plain(a)}))/(({plain(b)})))'
        elif s.startswith(r'\sqrt', i):
            a, i = group(s, i + 5); out += f' sqrt({plain(a)})'
        elif s[i] == '{':
            a, i = group(s, i); out += f'({plain(a)})'
        else: out += s[i]; i += 1
    return out

def tex(s):
    s = re.sub(r'(?<=\d) (?=\d{3})', '', s.strip().strip('$'))
    s = re.sub(r'(?<=[A-Za-z0-9)])(?=[A-Za-z(])', ' ', re.sub(r'(sqrt)', '@', plain(s))).replace('@', 'sqrt')
    return parse_expr(s, local_dict={**SYM, 'sqrt': sp.sqrt}, transformations=TR)

def rel(s):
    """'l=r' or 'l\\equiv r' -> (l, r)"""
    return tuple(tex(p) for p in re.split(r'=|\\equiv', s))

def same(a, b):
    """equal at many positive points (and symbolically, when sympy manages it)"""
    syms = sorted(a.free_symbols | b.free_symbols, key=str)
    hits = 0
    for k in range(12):
        sub = {s: sp.Rational(7 + 3*k + 5*n*n, 4 + n) for n, s in enumerate(syms)}
        va, vb = complex(sp.N(a.subs(sub))), complex(sp.N(b.subs(sub)))
        if not (math.isfinite(abs(va)) and math.isfinite(abs(vb))): continue
        if abs(va - vb) > 1e-9 * max(1, abs(va), abs(vb)): return False
        hits += 1
    assert hits >= 8, 'too few usable sample points'
    return True

def maths(i): return re.findall(r'\$([^$]+)\$', ITEMS[i]['question'])
def opts(i): return {o['key']: o['text'] for o in ITEMS[i]['options']}
def rhs(t): return tex(t.strip('$').split('=')[-1])

results = {}
def value(i, v): results[i] = [k for k, t in opts(i).items() if same(rhs(t), sp.sympify(v))]
def solve1(i, n=0, *syms):
    l, r = rel(maths(i)[n]); return sp.solve(l - r, *syms)

OPS = {r'\leq': lambda a, b: a <= b, r'\geq': lambda a, b: a >= b, '<': lambda a, b: a < b, '>': lambda a, b: a > b}
def ineq(t, sub):
    """truth of a (chained) inequality such as -1<k\\leq4 at a point"""
    p = re.split(r'(\\leq|\\geq|<|>)', t.strip('$ ')); e = [tex(q).subs(sub) for q in p[::2]]
    return all(bool(OPS[o](e[n], e[n+1])) for n, o in enumerate(p[1::2]))
def cond(t, sub):
    """'$..$ or $..$' / '$..$, $..$'"""
    parts = re.findall(r'\$([^$]+)\$', t); f = any if ' or ' in t else all
    return f(ineq(p, sub) for p in parts)
def listed(t): return {tex(p.split('=')[1]) for p in re.findall(r'\$([^$]+)\$', t) if '=' in p}

x, y, k = SYM['x'], SYM['y'], SYM['k']
Q = sp.Rational
grid = sorted({Q(p, 30) for p in range(-600, 601, 2)} | {Q(p, d) for d in (1, 2, 5) for p in range(-20*d, 20*d + 1)})

# linear equation
s = solve1('meq-01'); assert len(s) == 1; value('meq-01', s[0])

m = maths('meq-02'); s = sp.solve([l - r for l, r in map(rel, m[2:4])], [x, y], dict=True); assert len(s) == 1
value('meq-02', tex(m[4]).subs(s[0]))

s = [v for v in solve1('meq-03') if v > 0]; assert len(s) == 1; value('meq-03', s[0])

# inequality: each option must agree with the original at every grid point
src = maths('meq-04')[0]; truth = [ineq(src, {x: v}) for v in grid]
results['meq-04'] = [key for key, t in opts('meq-04').items() if [cond(t, {x: v}) for v in grid] == truth]

# climbing passes: brute force; numbers read from the text
dif, na, nc, tot = map(int, re.findall(r'\d+', ITEMS['meq-05']['question'])); assert (dif, na, nc, tot) == (800, 3, 2, 8400)
s = [c for c in range(1, 8400) if na*(c + dif) + nc*c == tot]; assert len(s) == 1; value('meq-05', s[0])

# exactly one real solution, tested for each option's k
def n_real(e): return len(sp.real_roots(sp.Poly(e, x), multiple=False))
l, r = rel(maths('meq-06')[0])
results['meq-06'] = [key for key, t in opts('meq-06').items() if n_real((l - r).subs(k, tex(t))) == 1]

m = maths('meq-07'); s = sp.solve([l - r for l, r in map(rel, m[:2])], [x, y], dict=True); assert len(s) == 2
value('meq-07', sum(d[y] for d in s))

m = maths('meq-08'); p, q = solve1('meq-08'); value('meq-08', sp.expand(tex(m[3]).subs({SYM['p']: p, SYM['q']: q})))

# minibus: brute force over group sizes
t9 = ITEMS['meq-09']['question']; assert all(w in t9 for w in ('72 000', '3 of them did not come', '2000 tenge more'))
s = [Q(72000, n - 3) for n in range(4, 5000) if Q(72000, n - 3) - Q(72000, n) == 2000]; assert len(s) == 1
value('meq-09', s[0])

r1, r2 = solve1('meq-10'); value('meq-10', sp.expand(((r1 - r2) / 2)**2)); assert (r1 + r2).is_rational

src = maths('meq-11')[1]; value('meq-11', sum(ineq(src, {x: v}) for v in range(-200, 201)))

# least value: exhaustive grid over the rectangle (x = 0 and all end points are grid points)
m = maths('meq-12'); X = [v for v in grid if ineq(m[0], {x: v})]; Y = [v for v in grid if ineq(m[1], {y: v})]
f = sp.lambdify((x, y), tex(m[2])); lo = min(f(u, v) for u in X for v in Y)
bx, by = (re.split(r'\\leq', t) for t in m[:2]); c = [f(u, v) for u in (tex(bx[0]), tex(bx[2]), 0) for v in (tex(by[0]), tex(by[2]))]
assert lo == min(c); value('meq-12', lo)

# region: membership in the polygon actually drawn in the SVG, against each option
svg = (ROOT / 'app/public' / ITEMS['meq-13']['image']).read_text(); tag = re.search(r'<polygon id="region"[^>]*>', svg).group()
sc, ox, oy = (int(re.search(f'data-{a}="(\\d+)"', tag).group(1)) for a in ('scale', 'ox', 'oy'))
V = [((Q(a) - ox)/sc, (oy - Q(b))/sc) for a, b in (p.split(',') for p in re.search('points="([^"]+)"', tag).group(1).split())]
for n in range(1, 7):  # the printed axis labels sit at the assumed scale
    assert f'<text x="{ox + sc*n}" y="{oy + 19}" text-anchor="middle">{n}</text>' in svg
    assert f'y="{oy - sc*n + 5}" text-anchor="end">{n}</text>' in svg
def inside(p):
    z = [(V[(n+1) % 3][0]-V[n][0])*(p[1]-V[n][1]) - (V[(n+1) % 3][1]-V[n][1])*(p[0]-V[n][0]) for n in range(3)]
    return all(c >= 0 for c in z) or all(c <= 0 for c in z)
pts = [(Q(a, 4), Q(b, 4)) for a in range(-8, 33) for b in range(-8, 29)] + V
truth = [inside(p) for p in pts]; assert 50 < sum(truth) < len(pts)
results['meq-13'] = [key for key, t in opts('meq-13').items() if [cond(t, {x: p[0], y: p[1]}) for p in pts] == truth]

l, r = rel(maths('meq-14')[0]); K = [v for v in grid if abs(v) <= 8][::3] + [Q(v) for v in range(-8, 9)]
truth = [n_real((l - r).subs(k, v)) == 0 for v in K]
results['meq-14'] = [key for key, t in opts('meq-14').items() if [cond(t, {k: v}) for v in K] == truth]

l, r = (tex(p) for p in maths('meq-15')[0].split('='))
cand = set(sp.solve(sp.numer(l) - sp.numer(r), x))
assert sp.denom(l) == sp.denom(r); true = {c for c in cand if sp.denom(l).subs(x, c) != 0}
results['meq-15'] = [key for key, t in opts('meq-15').items() if listed(t) == true]

m = maths('meq-16'); e = rel(m[0])[1] - rel(m[1])[1]
results['meq-16'] = [key for key, t in opts('meq-16').items() if n_real(e.subs(k, tex(t))) == 1]

# no solution: linsolve at every critical k (zero determinant); other k always give a solution
m = maths('meq-17')[1:3]; E = [l - r for l, r in map(rel, m)]
det = sp.Matrix([[e.coeff(v) for v in (x, y)] for e in map(sp.expand, E)]).det()
bad = {c for c in sp.solve(det, k) if sp.linsolve([e.subs(k, c) for e in E], x, y) == sp.S.EmptySet}
assert all(sp.linsolve([e.subs(k, c) for e in E], x, y) != sp.S.EmptySet for c in range(-12, 13) if c not in bad)
results['meq-17'] = [key for key, t in opts('meq-17').items() if listed(t) == bad]

l, r = rel(maths('meq-18')[0]); ok = []
for key, t in opts('meq-18').items():
    s = sp.solve((l - r).subs(k, tex(t)), x)
    if tex(t) > 0 and len(s) == 2 and any(sp.simplify(a - 2*b) == 0 for a, b in (s, s[::-1])): ok.append(key)
results['meq-18'] = ok

e = tex(maths('meq-19')[0]); g = sp.denom(e)                  # max of 1/quadratic: exact range of t = e(x)
T = sp.Symbol('T', real=True)                                  # T*g(x) - 30 = 0 has real x <=> disc >= 0
assert sp.discriminant(g, x) < 0
best = max(sp.solve(sp.discriminant(T*g - sp.numer(e), x), T)); assert all(e.subs(x, v) <= best for v in grid[::5]); assert best in {e.subs(x, v) for v in range(-20, 21)}
value('meq-19', best)

l, r = rel(maths('meq-20')[0]); u = sp.Symbol('u', positive=True)
h = sp.lambdify(x, l - r); s = [v for v in range(-10, 11) if (l - r).subs(x, v) == 0]
changes = sum(h(a/64 + .003) * h((a+1)/64 + .003) < 0 for a in range(-640, 640)); assert changes == len(s) == 2
value('meq-20', sum(s))

def report(items, results):
    bad = 0
    for i, it in items.items():
        got = results.get(i)
        texts = [o['text'] for o in it['options']]
        ok = got == [it['answer']] and len(set(texts)) == len(texts)
        bad += not ok
        print(('ok  ' if ok else 'FAIL'), i, 'computed', got, 'key', it['answer'])
    print(f'{len(items) - bad}/{len(items)} verified'); return bad
if __name__ == '__main__':
    sys.exit(1 if report(ITEMS, results) or len(ITEMS) != 20 else 0)
