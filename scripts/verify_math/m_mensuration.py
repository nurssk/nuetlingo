"""Recompute every m_mensuration answer by measuring: polygonised outlines, numeric integration, brute force.
Run: ~/.local/bin/uv run -q --with sympy python scripts/verify_math/m_mensuration.py"""
import itertools, json, math, pathlib, re, sys
import sympy as sp
ITEMS = {i['id']: i for i in json.loads((pathlib.Path(__file__).resolve().parents[2] / 'content/items/m_mensuration.json').read_text())}
pi = math.pi
def arc(c, r, a, b, n=40000): return [(c[0]+r*math.cos(math.radians(a+(b-a)*i/n)), c[1]+r*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]
def area(p): return abs(sum(p[i-1][0]*p[i][1]-p[i][0]*p[i-1][1] for i in range(len(p))))/2
def path(p): return sum(math.dist(p[i], p[i+1]) for i in range(len(p)-1))
def perim(p): return path(p+p[:1])
def integ(f, a, b, n=4000):                 # Simpson
    h = (b-a)/n; return h/3*(f(a)+f(b)+sum((4 if i % 2 else 2)*f(a+i*h) for i in range(1, n)))
def revolve(r, a, b): return integ(lambda z: pi*r(z)**2, a, b)
def solve(f, a, b):
    fa = f(a); assert fa*f(b) < 0
    for _ in range(200):
        m = (a+b)/2
        if fa*f(m) <= 0: b = m
        else: a, fa = m, f(m)
    return (a+b)/2
def meet(p, u, q, v):
    d = u[1]*v[0]-u[0]*v[1]; w = (q[0]-p[0], q[1]-p[1]); t = (w[1]*v[0]-w[0]*v[1])/d
    return (p[0]+t*u[0], p[1]+t*u[1])
def ang(p, q, r):
    u, v = (p[0]-q[0], p[1]-q[1]), (r[0]-q[0], r[1]-q[1]); return abs(math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0], u[0]*v[0]+u[1]*v[1])))
O = (0, 0)
def sphere_vol(r): return revolve(lambda z: math.sqrt(max(r*r-z*z, 0)), -r, r)
def surface(pts):                           # area of revolution of a polyline (r, z) about the z axis, by frusta
    return sum(pi*(p[0]+q[0])*math.dist(p, q) for p, q in zip(pts, pts[1:]))

def q01():
    T = area([(0, 0), (13, 0), (9, 6), (2, 6)]); return solve(lambda h: area([(0, 0), (8, 0), (11, h), (3, h)])-T, .01, 100)
def q02(): return perim([(0, 6), (12, 6)]+arc((12, 3), 3, 90, -90)+[(12, 0), (0, 0)]+arc((0, 3), 3, -90, 90))
def q03(): return perim([O]+arc(O, 9, 0, 80))
def q04(): V = revolve(lambda z: 4, 0, 9); return solve(lambda h: revolve(lambda z: 6, 0, h)-V, .01, 100)
def q05():
    r = []
    for al, sl in ((70, 40), (110, 25)):    # any direction of AB; slope of AC fixed by DE = 6
        A = (0, 0); u = (math.cos(math.radians(al)), math.sin(math.radians(al))); D, B = (4*u[0], 4*u[1]), (10*u[0], 10*u[1])
        E = (D[0]+6, D[1]); C = meet(A, E, B, (1, 0)); r.append(math.dist(B, C))
    assert abs(r[0]-r[1]) < 1e-9; return r[0]
def q06():                                  # count unit cells under the front elevation, times depth
    return sum(1 for x in range(10) for y in range(5) for z in range(7) if z < (7 if x < 4 else 3))
def q07():
    H = arc(O, 6, 0, 360, 6)[:6]; A = H[4]; assert math.dist(A, H[5]) - 6 < 1e-9
    a1 = math.degrees(math.atan2(H[5][1]-A[1], H[5][0]-A[0])); a2 = math.degrees(math.atan2(H[3][1]-A[1], H[3][0]-A[0]))
    S = arc(A, 6, a1, a2); assert max(math.hypot(*p) for p in S) < 6+1e-6     # arc stays inside
    return area([H[3], H[2], H[1], H[0], H[5]]+S)
def q08():
    r = path(arc(O, 10, 0, 216))/(2*pi); h = solve(lambda h: math.hypot(r, h)-10, 0, 10); return revolve(lambda z: r*z/h, 0, h)
def q09():                                  # similar bodies modelled as boxes 1 x 2 x c scaled to the given areas
    out = []
    for c in (1, 3.7):
        S = lambda k: 2*k*k*(2+c+2*c); V = lambda k: k**3*2*c
        a, b = solve(lambda k: S(k)-45, 0, 99), solve(lambda k: S(k)-80, 0, 99); out.append(135*V(b)/V(a))
    assert abs(out[0]-out[1]) < 1e-6; return out[0]
def q10(): V = 6*sphere_vol(2); return solve(lambda h: revolve(lambda z: 4, 0, h)-V, .01, 100)
def q11(): return surface([(0, 0), (3, 0), (3, 7)]+[(x, y) for x, y in arc((0, 7), 3, 0, 90)])
def q12():
    T = [(0, 0), (8, 0), (0, 6)]; L = 360/area(T); return 2*area(T)+perim(T)*L
def q13():                                  # all 3^9 height maps with every cell >= 1
    front, side = (3, 1, 2), (2, 3, 1); best = 0; least = 99
    for h in itertools.product((1, 2, 3), repeat=9):
        if all(max(h[c::3]) == front[c] for c in range(3)) and all(max(h[3*r:3*r+3]) == side[r] for r in range(3)): best = max(best, sum(h)); least = min(least, sum(h))
    print('   (mme-13 least =', least, ')'); return best
def tangent_pts(d, R):                      # contact points seen from (d,0): tangent direction passes through T
    t = solve(lambda a: math.cos(math.radians(a))*d-R, 0, 180); return t, (R*math.cos(math.radians(t)), R*math.sin(math.radians(t)))
def q14():
    d = solve(lambda d: 2*ang(tangent_pts(d, 6)[1], (d, 0), O)-60, 6.001, 99); t, A = tangent_pts(d, 6)
    assert abs(A[0]*(d-A[0])-A[1]*A[1]) < 1e-9
    return perim([(d, 0)]+arc(O, 6, t, -t))
def q15(): return revolve(lambda z: 9*z/12, 4, 12)
def q16():
    res = []
    for s in (0, 2.5):                      # slant of the trapezium must not matter
        def fig(h): A, B, C, D = (s, h), (s+6, h), (9, 0), (0, 0); return A, B, C, D, meet(A, (C[0]-A[0], C[1]-A[1]), D, (B[0], B[1]))
        h = solve(lambda h: area([fig(h)[0], fig(h)[1], fig(h)[4]])-20, .1, 999); res.append(area(list(fig(h)[:4])))
    assert abs(res[0]-res[1]) < 1e-6; return res[0]
def q17():                                  # centre (0,r); distance to the slant line through (0,8),(6,0) equals r
    dist = lambda x, y: abs(8*x+6*y-48)/math.hypot(8, 6); r = solve(lambda r: dist(0, r)-r, .01, 7.9)
    return sphere_vol(r)/revolve(lambda z: 6*z/8, 0, 8)
def q18():                                  # centre on the bisector at distance c; radius = distance to OB = distance to arc
    c = solve(lambda c: c*math.sin(math.radians(30))-(12-c), 0, 12); r = 12-c
    return area([O]+arc(O, 12, 0, 60))-area(arc(O, r, 0, 360)[:-1])
def q19():
    vol = lambda d: revolve(lambda z: .7*z, 0, d); return 2*vol(3)/vol(1)-2
def q20():
    L = solve(lambda L: L/4-max(4, L/3)/min(4, L/3), 4.0001, 11.9)  # longer/shorter equal for both rectangles
    for x in [4.001+i*.001 for i in range(100000)]:                  # no second solution
        assert abs(x/4-max(4, x/3)/min(4, x/3)) > 1e-6 or abs(x-L) < .01
    return 4*L

def parse(t):
    t = t.replace('$', '').replace(r'\pi', '*pi'); t = re.sub(r'(\d+)\\frac', r'\1+\\frac', t)
    t = re.sub(r'\\frac\{(\d+)\}\{(\d+)\}', r'(\1/\2)', t); t = re.sub(r'\\sqrt\{(\d+)\}', r'*sqrt(\1)', t)
    return sp.sympify(t, rational=True)
bad = 0
assert len(ITEMS) == 20
for n in range(1, 21):
    i = ITEMS[f'mme-{n:02d}']; v = globals()[f'q{n:02d}'](); vals = {o['key']: float(parse(o['text'])) for o in i['options']}
    hit = [k for k, x in vals.items() if abs(x-v) < 1e-5*max(1, abs(v))]; order = list(vals.values()) == sorted(vals.values())
    good = hit == [i['answer']] and order; bad += not good
    print(i['id'], 'computed', round(v, 6), 'matches', hit, 'key', i['answer'], 'OK' if good else 'MISMATCH', '' if order else 'OPTIONS NOT IN SIZE ORDER')
print('ALL OK' if not bad else f'{bad} MISMATCH'); sys.exit(bool(bad))
