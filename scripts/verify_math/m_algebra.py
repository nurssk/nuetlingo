"""Recompute every m_algebra answer from the question text itself.
Run: ~/.local/bin/uv run -q --with sympy python scripts/verify_math/m_algebra.py"""
import itertools, json, math, pathlib, re, sys
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor, rationalize

ROOT = pathlib.Path(__file__).resolve().parents[2]
ITEMS = {i['id']: i for i in json.loads((ROOT / 'content/items/m_algebra.json').read_text())}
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
def value(i, v, get=tex, skip=()):
    results[i] = [k for k, t in opts(i).items() if t not in skip and same(get(t), sp.sympify(v))]
def subject(i, var, formula):
    """the true rearrangement is found by solve(), each option is ALSO substituted back into the formula"""
    for t in opts(i).values(): assert t.strip('$').split('=')[0] == var, (i, t)
    l, r = rel(formula); s = SYM[var]
    sq = (lambda e: e) if not (l - r).has(sp.sqrt) and not any(p.exp == sp.Rational(1, 2) for p in (l-r).atoms(sp.Pow)) else None
    if sq: sols = sp.solve(l - r, s)
    else:  # isolate the root by hand, square both sides
        root = next(p for p in (l - r).atoms(sp.Pow) if p.exp == sp.Rational(1, 2))
        iso = sp.solve((l - r).subs(root, sp.Symbol('R_')), sp.Symbol('R_'))[0]
        sols = sp.solve(iso**2 - root.base, s)
    assert len(sols) == 1, (i, sols)
    value(i, sols[0], rhs)

x, n, a, b = SYM['x'], SYM['n'], SYM['a'], SYM['b']

for i in ('mal-01', 'mal-02', 'mal-06', 'mal-19'): value(i, sp.cancel(tex(maths(i)[0])))
for i in ('mal-07', 'mal-09'): value(i, tex(maths(i)[2 if i == 'mal-07' else 0]))

q = tex(maths('mal-03')[0])                                   # factor <=> zero remainder
results['mal-03'] = [k for k, t in opts('mal-03').items() if sp.rem(q, tex(t), x) == 0]

m = maths('mal-04')                                           # values are read from the text
vals = dict(rel(p) for p in m[3:]); assert len(vals) == 4
value('mal-04', rel(m[1])[1].subs(vals))

subject('mal-05', 'b', maths('mal-05')[1])
subject('mal-10', 'q', maths('mal-10')[1])
subject('mal-11', 'h', maths('mal-11')[0])
subject('mal-16', 'x', maths('mal-16')[0])
# mal-16 / mal-11: substitute every option back into the ORIGINAL formula (root included)
for i, var, sub in (('mal-16', 'x', {'a': 2, 'b': 3}), ('mal-11', 'h', {'a': 7, 'v': 5, 'c': 2})):
    l, r = rel(maths(i)[0]); sub = {SYM[k]: v for k, v in sub.items()}; ok = []
    for k, t in opts(i).items():
        try: ok += [k] if abs(complex(sp.N((l - r).subs(SYM[var], rhs(t)).subs(sub)))) < 1e-9 else []
        except TypeError: pass
    assert ok == results[i], (i, ok)

e = tex(maths('mal-08')[0]); v8 = {sp.nsimplify(e.subs(n, k)) for k in range(-6, 9)}
assert len(v8) == 1, v8                                       # so "depends on n" is false
value('mal-08', v8.pop(), skip=(ITEMS['mal-08']['options'][4]['text'],))

l, r = rel(maths('mal-12')[0]); c = SYM['c']
s = sp.solve(sp.Poly(l - r, x).coeffs(), [a, b, c], dict=True); assert len(s) == 1
value('mal-12', tex(maths('mal-12')[5]).subs(s[0]))

# must be true: hunt for counterexamples over rationals
grid = sorted({sp.Rational(p, d) for p in range(-9, 10) for d in (1, 2, 3)} - {0})
def holds(t, va, vb):
    op = '<' if '<' in t else '>'; L, R_ = (tex(p).subs({a: va, b: vb}) for p in t.strip('$').split(op))
    return bool(L < R_) if op == '<' else bool(L > R_)
pairs = [(p, q_) for p in grid[::3] + [1, 2, -1] for q_ in grid[::3] + [1, -1, -2] if p > q_]
results['mal-13'] = [k for k, t in opts('mal-13').items() if all(holds(t, *p) for p in pairs)]

y = SYM['y']; m = maths('mal-14')
s = sp.solve([l - r for l, r in map(rel, m[:2])], [x, y], dict=True); assert len(s) == 1
value('mal-14', tex(m[2]).subs(s[0]))

l, r = rel(maths('mal-15')[1]); value('mal-15', 1 / sp.together(r))

m = maths('mal-17'); l, r = rel(m[0]); e = tex(m[1])          # several concrete (a, b) satisfying the condition
vs = set()
for va in (sp.Rational(1, 7), sp.Rational(2, 3), sp.Rational(-1, 5), 3):
    for vb in sp.solve((l - r).subs(a, va), b): vs.add(sp.nsimplify(e.subs({a: va, b: vb})))
assert len(vs) == 1, vs; value('mal-17', vs.pop())

e = tex(maths('mal-18')[1])                                   # brute force: options dividing every value; take the largest
f = [int(e.subs(n, k)) for k in range(1, 60)]; g = math.gcd(*f)
value('mal-18', g)

m = maths('mal-20'); l, r = (tex(p) for p in m[0].split(r'\equiv')); A, B = SYM['A'], SYM['B']
s = sp.solve([(l - r).subs(x, k) for k in (2, 5)], [A, B], dict=True)[0]
assert sp.simplify((l - r).subs(s)) == 0
value('mal-20', tex(m[3]).subs(s))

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
