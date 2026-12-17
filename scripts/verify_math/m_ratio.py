"""Recompute every m_ratio answer. Run: uv run --with sympy python scripts/verify_math/m_ratio.py
Solvers work from the numbers in the question and never see the key (see m_number.run)."""
from fractions import Fraction as F
from sympy import Rational as R, sqrt, symbols, solve, Eq
from m_number import run, statements

k, t, u = symbols('k t u', positive=True)

def q1():
    part = solve(Eq(7 * k - 2 * k, 4500), k)[0]
    return 3 * part
def q2():
    return R(14 * 25000, 100 * 1000)       # cm -> m -> km
def q3():
    return next(p for p in range(1, 100001) if 100 * p - 15 * p == 100 * 10200)
def q4():
    return (R(5, 100) * 200 + R(15, 100) * 300) / (200 + 300) * 100
def q5():
    rate = R(1, 8 * 15)                    # pool per pump-hour
    return 1 / (5 * rate)
def q6():
    total, years = R(800), 0
    while total < 1016: total += 800 * R(45, 1000); years += 1
    assert total == 1016
    return years
def q7():
    v = R(100)
    for pct in (20, 20, -25, -25): v += v * R(pct, 100)
    return v - 100
def q8():
    cu = R(3, 5) * 20 + R(1, 5) * 30
    zn = R(2, 5) * 20 + R(4, 5) * 30
    return cu / zn
def q9():
    rate = solve(Eq(t ** 2, R(64, 100)), t)[0]
    return solve(Eq(u * rate ** 3, 25600), u)[0]
def q10():                                 # work with s = sqrt(x): y = c s^3
    c = R(54, 3 ** 3)
    s = solve(Eq(c * t ** 3, 16), t)
    assert len(s) == 1
    return s[0] ** 2
def q11():
    return (1 / sqrt(1 + R(5625, 10000)) - 1) * 100
def q12():                                 # search all whole-number libraries
    hits = {n + tb + m for tb in range(31, 2000) for m in [tb - 30] if 5 * tb == 6 * m for n in [R(3 * tb, 4)]}
    assert len(hits) == 1
    return hits.pop()
def q13():
    r = R(100); q = r * R(60, 100)
    return solve(Eq(R(3, 5) * u, R(75, 100) * q), u)[0]
def q14():
    cm2_per_km2 = (1000 * 100) ** 2
    return R(6 * cm2_per_km2, 50000 ** 2)
def q15():
    z = lambda x, y: R(7) * x ** 2 / y     # any constant and starting values
    return (z(R(6), R(5) * R(16, 10)) / z(R(3), R(5)) - 1) * 100
def q16():
    P, r = symbols('P r', positive=True)
    sol = solve([Eq(P * r, 60), Eq(P * (1 + r) * r, 63)], [P, r], dict=True)
    assert len(sol) == 1
    return sol[0][P] * (1 + sol[0][r]) ** 2
def q17():                                 # 100 kg fresh, lose w kg of water
    w = solve(Eq((84 - u) / (100 - u), R(20, 100)), u)[0]
    return w
def q18():
    hits = [(b, g) for b in range(10, 2000) for g in [R(4 * b, 5)] if g == int(g) and 4 * (b - 10) == 3 * (g + 8)]
    assert len(hits) == 1
    return sum(hits[0])
def q19():
    s = {1: True, 2: True, 3: True}
    for x in range(1, 50):
        for c in (F(1), F(37), F(1000)):
            def a_b(x): b = c * (1 - F(x, 100)); return b * (1 + F(x, 100)), b
            a, b = a_b(x); a2, _ = a_b(2 * x)
            s[1] &= a < c
            s[2] &= b == a * (1 - F(x, 100))
            s[3] &= c - a2 == 2 * (c - a)
    return frozenset(i for i, v in s.items() if v)
def q20():
    juice, water = R(1), R(0)
    for _ in range(3):
        juice, water = juice - juice / 4, water - water / 4 + R(1, 4)
    assert juice + water == 1
    return juice / water

if __name__ == '__main__':
    run('m_ratio', 'mra', [globals()[f'q{n}'] for n in range(1, 21)], {19: statements})
