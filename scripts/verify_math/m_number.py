"""Recompute every m_number answer. Run: uv run --with sympy python scripts/verify_math/m_number.py
Each solver works from the numbers in the question and never sees the key; the option
texts in the JSON are parsed into values and exactly one must equal the solver's result.
m_ratio.py reuses value(), statements() and run()."""
import json, math, pathlib, re, sys
from fractions import Fraction as F
from itertools import permutations
from sympy import Rational as R, sqrt, sympify, simplify, symbols, divisors, isprime, N, pi, solve

ITEMS = pathlib.Path(__file__).resolve().parents[2] / 'content/items'

def value(text):
    """LaTeX/plain option text -> exact sympy value (units dropped, 'a decrease of' = minus)."""
    s = text.replace('$', '')
    sign = -1 if 'decrease' in s else 1
    s = re.sub(r'an? (decrease|increase) of|tenge|£|%', '', s)
    s = re.sub(r'(?<=\d) (?=\d{3}\b)', '', s)
    while '\\frac' in s:
        t = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'((\1)/(\2))', s)
        if t == s: s = re.sub(r'\\sqrt\{([^{}]*)\}', r'sqrt(\1)', s)
        else: s = t
    s = re.sub(r'\\sqrt\{([^{}]*)\}', r'sqrt(\1)', s)
    s = re.sub(r'\^\{([^{}]*)\}', r'**(\1)', s).replace('^', '**').replace('\\times', '*').replace(':', '/')
    s = re.sub(r'(\d)(?=sqrt|[Vx])', r'\1*', s)
    s = re.sub(r'(?<=V)(?=x)', '*', s)
    assert '\\' not in s, text
    return sign * sympify(s, rational=True)

def statements(text):
    """'I and III only' -> {1, 3}"""
    return frozenset({'I': 1, 'II': 2, 'III': 3}[w] for w in re.findall(r'\bI{1,3}\b', text))

def same(a, b):
    return a == b if isinstance(a, frozenset) or isinstance(b, frozenset) else simplify(a - b) == 0

def run(typ, prefix, solvers, parsers, ordered_skip=()):
    items = {i['id']: i for i in json.loads((ITEMS / f'{typ}.json').read_text())}
    bad = 0
    ids = [f'{prefix}-{n:02d}' for n in range(1, 21)]
    if list(items) != ids or [s.__name__ for s in solvers] != [f'q{n}' for n in range(1, 21)]:
        sys.exit(f'{typ}: ids or solvers do not cover 1..20')
    for n, (i, solve_) in enumerate(zip(ids, solvers), 1):
        it, truth, parse = items[i], solve_(), parsers.get(n, value)
        vals = {o['key']: parse(o['text']) for o in it['options']}
        hits = [k for k, v in vals.items() if same(v, truth)]
        dup = [(a, b) for a in vals for b in vals if a < b and same(vals[a], vals[b])]
        order = n in parsers or n in ordered_skip or all(N(a) < N(b) for a, b in zip(list(vals.values()), list(vals.values())[1:]))
        ok = hits == [it['answer']] and not dup and order
        bad += not ok
        print('ok  ' if ok else 'FAIL', i, 'computed', truth if not isinstance(truth, frozenset) else sorted(truth, key=str)[:4],
              '| key', it['answer'], '| match', hits, '' if not dup else f'duplicates {dup}', '' if order else 'options not in order')
    print(f'{typ}: {20 - bad}/20 verified')
    sys.exit(1 if bad else 0)

# ---- m_number ----
def q1():  # simulate second by second, metres -> km
    return R(sum(5 for _ in range(40 * 60)), 1000)
def q2():
    return next(n for n in range(1, 505) if math.isqrt(504 * n) ** 2 == 504 * n)
def q3():  # x = 8^(2/3) solves x^3 = 8^2; y = 25^(-1/2) solves 25 y^2 = 1
    x = next(x for x in range(1, 65) if x ** 3 == 64)
    y = next(R(1, d) for d in range(1, 26) if 25 * R(1, d) ** 2 == 1)
    return x * y
def q4():
    return R(2, 10) / R(4, 10 ** 7)
T_GRID = [F(k, 1000) for k in range(36500, 36901)]
def q5():  # set of true temperatures (0.001 grid) whose truncation is 36.7
    return frozenset(t for t in T_GRID if F(math.floor(t * 10), 10) == F(367, 10))
def p5(text):
    lo, op1, op2, hi = re.fullmatch(r'\$([\d.]+) (<|\\le) T (<|\\le) ([\d.]+)\$', text).groups()
    lo, hi = F(lo), F(hi)
    return frozenset(t for t in T_GRID if (lo < t or (op1 != '<' and t == lo)) and (t < hi or (op2 != '<' and t == hi)))
def q6():  # geometric series 0.4 + 0.05 + 0.005 + ...
    return R(4, 10) + R(5, 100) / (1 - R(1, 10))
def q7():
    d = lambda a, b: sympify(a) ** b * sympify(b) ** R(-1, 2)
    return d(16, d(1, 16))
def q8():
    return 6 / (3 - sqrt(3)) - sqrt(12)
def q9():  # lengths in mm below the open upper bound, every admissible piece length
    return max(L // p for L in range(11500, 12500) for p in range(350, 450))
def q10():
    return sum(1 for m in range(0, 18 * 60 + 1) if m % 12 == m % 18 == m % 20 == 0)
def q11():
    return sum(1 for a, b, c in permutations((0, 2, 3, 5, 7), 3) if a and (100 * a + 10 * b + c) % 5 == 0)
def q12():
    V, x, h = symbols('V x h', positive=True)
    return solve(x * 60 * h - 1000 * V, h)[0]          # litres in = litres needed
def p12(text):
    V, x = symbols('V x', positive=True)
    return value(text).subs({symbols('V'): V, symbols('x'): x})
def q13():
    force = 800 * R(30, 100) * R(50, 100)
    return force / (20 * 30)
def q14():  # the option nearest to the true value, by ratio
    true = float(sqrt(82) * R(197, 10) ** 2 / (R(502, 10000) * pi ** 2))
    opts = [value(o['text']) for o in json.loads((ITEMS / 'm_number.json').read_text())[13]['options']]
    best = sorted(opts, key=lambda v: abs(math.log(float(v) / true)))
    assert abs(float(best[0]) / true - 1) < 0.05 and abs(math.log(float(best[1]) / true)) > 1
    return best[0]
def q15():
    P = [p for p in range(3, 120) if isprime(p)]
    pairs = [(p, q) for p in P for q in P if p != q]
    s = {1: all(not isprime(p * q + 1) for p, q in pairs), 2: all(isprime(p + q + 1) for p, q in pairs),
         3: all(len(divisors(p * p * q)) == 6 for p, q in pairs)}
    return frozenset(k for k, v in s.items() if v)
def q16():
    return min(b - a for a in range(1, 721) for b in range(a, 721) if math.gcd(a, b) == 12 and math.lcm(a, b) == 720)
def q17():
    w = 3 - sqrt(5)
    return simplify((w ** 2 + (8 / w) ** 2).radsimp().expand())
def q18():
    n = 6 ** 4 * 10 ** 3
    return sum(1 for c in range(1, 200) if n % c ** 3 == 0)
def q19():
    rec = lambda a, b: R(10 * a + b, 100) / (1 - R(1, 100))
    return max(rec(a, b) for a in range(10) for b in range(10) if rec(a, b) + rec(b, a) == R(4, 3))
def q20():
    def exp10(v):
        e = 0
        while v >= 10: v /= 10; e += 1
        while v < 1: v *= 10; e -= 1
        return e
    ab = [F(k, 10) for k in range(10, 100, 3)] + [F(99, 10), F(9999, 1000)]
    s = {1: True, 2: True, 3: True}
    for a in ab:
        for b in ab:
            for m in range(-2, 3):
                for n in range(-2, 3):
                    p, q = a * F(10) ** m, b * F(10) ** n
                    s[1] &= exp10(p / q) == m - n
                    s[2] &= m <= n or p > q
                    s[3] &= exp10(p * q) in (m + n, m + n + 1)
    return frozenset(k for k, v in s.items() if v)

if __name__ == '__main__':
    run('m_number', 'mnu', [globals()[f'q{n}'] for n in range(1, 21)], {5: p5, 12: p12, 15: statements, 20: statements})
