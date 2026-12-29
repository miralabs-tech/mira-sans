"""Glyphs drawn from the construction of the miralabs m: square spurless corners, true-arc arches, one cut slope (0.64)."""
import math
import pathops
from geo import add, both, flipx, flipy, move, poly, rect, stroke, sub, tr, turn

U = 112  # one square of the logo grid, the SemiBold stem
X, C, A, D, OS = 532, 728, 784, -224, 0  # 4.75, 6.5, 7 and -2 squares
SLOPE = 0.64
BIG = 9999


def bounds(p):
    return p.bounds


def dg(p, x0, y0, x1, y1, w=None, lo=None, hi=None):
    """Diagonal bar with horizontal ends; x0/x1 are centres at y0/y1."""
    sin = abs(y1 - y0) / math.hypot(x1 - x0, y1 - y0)
    t = (w or p.s) * (p.c + (1 - p.c) * sin)
    hw = t / sin / 2
    return poly((x0 - hw, y0), (x0 + hw, y0), (x1 + hw, y1), (x1 - hw, y1))


def hw(p, dx, dy, w=None):
    sin = abs(dy) / math.hypot(dx, dy)
    return (w or p.s) * (p.c + (1 - p.c) * sin) / sin / 2


def shard(p, w=None, e=None):
    w = w or p.s
    e = e or 1.15 * p.s
    return poly((0, 0), (w, SLOPE * w), (w, SLOPE * w + e), (0, e))


def cut_foot(p, path, x0, x1, y):
    return sub(path, poly((x0 - 1, y - 400), (x1 + 1, y - 400), (x1 + 1, y + SLOPE * (x1 - x0 + 1)), (x0 - 1, y - SLOPE)))


def cut_top(p, path, x0, x1, y):
    return sub(path, poly((x0 - 1, y - SLOPE * (x1 - x0 + 1)), (x1 + 1, y + SLOPE), (x1 + 1, y + 400), (x0 - 1, y + 400)))


K = 0.565


def oval(x0, y0, x1, y1, k=K):
    p = pathops.Path()
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    pen = p.getPen()
    pen.moveTo((x1, cy))
    pen.curveTo((x1, cy + k * ry), (cx + k * rx, y1), (cx, y1))
    pen.curveTo((cx - k * rx, y1), (x0, cy + k * ry), (x0, cy))
    pen.curveTo((x0, cy - k * ry), (cx - k * rx, y0), (cx, y0))
    pen.curveTo((cx + k * rx, y0), (x1, cy - k * ry), (x1, cy))
    pen.closePath()
    return p


def half(x0, y0, x1, y1, rx, k=K):
    """Square on the left, half an ellipse on the right."""
    p = pathops.Path()
    cy, ry, xf = (y0 + y1) / 2, (y1 - y0) / 2, x1 - rx
    pen = p.getPen()
    pen.moveTo((x0, y0))
    pen.lineTo((xf, y0))
    pen.curveTo((xf + k * rx, y0), (x1, cy - k * ry), (x1, cy))
    pen.curveTo((x1, cy + k * ry), (xf + k * rx, y1), (xf, y1))
    pen.lineTo((x0, y1))
    pen.closePath()
    return p


def ring(p, W, y0, y1, r=BIG, r2=None, s=None, k=K):
    """Closed bowl: round both sides, or square on the side whose radius is 0."""
    s = s or p.s
    h = p.c * s
    r2 = r if r2 is None else r2
    if r and r2:
        return sub(oval(0, y0, W, y1, k), oval(s, y0 + h, W - s, y1 - h, k + 0.012))
    rx = min(0.64 * W, 0.60 * (y1 - y0))
    g = sub(half(0, y0, W, y1, rx, k), half(s, y0 + h, W - s, y1 - h, rx - s, k + 0.012))
    return g if r else flipx(g, W)


def spline(p, start, *segs, w=None, c=None):
    """Stroke a drawn centreline. A segment is one point (line) or three (curve)."""
    w, c = w or p.s, c or p.c
    q = pathops.Path()
    f = lambda v: (v[0], v[1] / c)
    pen = q.getPen()
    pen.moveTo(f(start))
    for g in segs:
        if len(g) == 3:
            pen.curveTo(*map(f, g))
        else:
            pen.lineTo(f(g[0]))
    pen.endPath()
    q.stroke(w, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 4)
    q.simplify(fix_winding=True, keep_starting_points=False)
    return tr(q, d=c)


def quad(a, b, vertical_first, k=K):
    """Quarter of an ellipse from a to b, leaving a vertically or horizontally."""
    (x0, y0), (x1, y1) = a, b
    if vertical_first:
        return ((x0, y0 + k * (y1 - y0)), (x1 - k * (x1 - x0), y1), b)
    return ((x0 + k * (x1 - x0), y0), (x1, y1 - k * (y1 - y0)), b)


# The slice of the logo: one bar, a slit, two parallel edges.


def drop(p, w=None, e=None):
    """The detached piece: vertical sides, both ends on the slope."""
    return shard(p, w or p.s, e or edge(p))


# ---------------------------------------------------------------- lowercase

def arch(p, W, y=X, x0=0.0):
    a, h = p.a, p.h
    return stroke([(x0 + a, y - h), (x0 + W - a, y - h, BIG if False else (W / 2 - a)), (x0 + W - a, 0)], p.s, p.c)


def g_n(p):
    W = Wn(p)
    a, h = p.a, p.h
    return stroke([(a, 0), (a, X - h), (W - a, X - h, W / 2 - a), (W - a, 0)], p.s, p.c)


def g_u(p):
    return turn(g_n(p), Wn(p), X)


def g_i0(p):
    return rect(0, 0, p.s, X)


def slashed(p, path, H, k=0.05):
    x0, y0, x1, y1 = path.bounds
    W = x1 - x0
    return add(path, dg(p, x0 + W * 0.02, -k * H - 10, x1 - W * 0.02, H + k * H + 10, p.s * 0.72))


def g_oslash(p):
    return slashed(p, g_o(p), X)


def g_thorn(p):
    return cut_foot(p, add(rect(0, D - 60, p.s, A), dbowl(p, Wn(p) + 14, 0, X)), 0, p.s, D)


def g_lslash(p):
    a = p.a
    return add(g_l(p), poly((-70, 0.62 * X), (p.s + 70, 0.62 * X + SLOPE * (p.s + 140)), (p.s + 70, 0.62 * X + SLOPE * (p.s + 140) + 1.7 * p.h), (-70, 0.62 * X + 1.7 * p.h)))


# ---------------------------------------------------------------- capitals


def g_Oslash(p):
    return slashed(p, g_O(p), C, 0.03)


def g_Lslash(p):
    return add(move(g_L(p), 70), poly((0, 0.33 * C), (p.s + 210, 0.33 * C + SLOPE * (p.s + 210)), (p.s + 210, 0.33 * C + SLOPE * (p.s + 210) + 1.8 * p.h), (0, 0.33 * C + 1.8 * p.h)))


# ---------------------------------------------------------------- figures (tabular, drawn on WF)

# ---------------------------------------------------------------- punctuation and symbols

def paren(p):
    t, b, w, a = A + 24, D + 24, 0.18 * 720 + p.s, p.a
    m = (t + b) / 2
    w2 = p.s * 0.92
    return stroke([(w - a, t), (a - 62, m, BIG), (w - a, b)], w2, 1.0)


def bracket(p):
    t, b, w = A + 24, D + 24, 150 + p.s
    v = p.s * 0.94
    k = p.h * 1.8
    return add(rect(0, b, v, t), rect(0, b, w, b + k), rect(0, t - k, w, t))


def brace(p):
    t, b, a = A + 24, D + 24, p.a
    m = (t + b) / 2
    x = 92 + a
    k = p.s * 0.92
    w = x + 118 + a
    up = stroke([(w, t - k / 2 * p.c), (x, t - k / 2 * p.c, 70), (x, m, 90), (0, m)], k, p.c)
    dn = stroke([(w, b + k / 2 * p.c), (x, b + k / 2 * p.c, 70), (x, m, 90), (0, m)], k, p.c)
    return add(up, dn)


MATH = 0.345 * 1000


def mw(p):
    return 430 + p.s * 0.5


def bar(p, y, W=None, t=None):
    t = t or p.s * 0.90
    return rect(0, y - t / 2, W or mw(p), y + t / 2)


def g_plus(p):
    W, t = mw(p), p.s * 0.90
    return add(bar(p, MATH), rect(W / 2 - t / 2, MATH - W / 2, W / 2 + t / 2, MATH + W / 2))


def g_equal(p):
    g = 62 + p.s * 0.52
    return add(bar(p, MATH + g), bar(p, MATH - g))


def g_mult(p):
    W = mw(p) * 0.86
    t = p.s * 0.90
    k = W / 2 - t * 0.35
    cx = W / 2
    return add(stroke([(cx - k, MATH - k), (cx + k, MATH + k)], t), stroke([(cx - k, MATH + k), (cx + k, MATH - k)], t))


def g_less(p):
    W = mw(p)
    t = p.s * 0.90
    return both(stroke([(W + 80, MATH + 262), (0, MATH), (W + 80, MATH - 262)], t), rect(-200, -200, W, 900))


def g_guil(p, n=1):
    w = 0.225 * 720
    one = chevron(p, w, 0.115 * X, 0.885 * X)
    x0, _, x1, _ = one.bounds
    one = move(one, -x0)
    return one if n == 1 else add(one, move(one, 0.165 * 720 + p.s * 1.0))


def g_circum(p):
    W = 380 + p.s * 0.4
    return both(stroke([(-60, 0.42 * C - 90), (W / 2, C + 10), (W + 60, 0.42 * C - 90)], p.s * 0.88), rect(-200, 0.52 * C, W + 200, C))


def g_aster(p):
    t, r, cy = p.s * 0.82, 158, C - 140
    parts = []
    for k in range(3):
        an = math.pi / 2 + k * math.pi / 3
        parts.append(stroke([(-r * math.cos(an), cy - r * math.sin(an)), (r * math.cos(an), cy + r * math.sin(an))], t))
    return add(*parts)


def g_hash(p):
    W, t = 560 + p.s * 0.4, p.s * 0.84
    sl = 0.15
    q = []
    for x in (0.33, 0.67):
        cx = x * W
        q.append(poly((cx - t / 2 - sl * C / 2, 0), (cx + t / 2 - sl * C / 2, 0), (cx + t / 2 + sl * C / 2, C), (cx - t / 2 + sl * C / 2, C)))
    for y in (0.34, 0.66):
        q.append(rect(-0.0, y * C - t * 0.46, W, y * C + t * 0.46))
    return add(*q)


def g_percent(p):
    r = 290 + p.s * 0.45
    q = P(p.s * 0.88, 0)
    a = ring(q, r, 0.46 * C, C + OS)
    W = 2 * r + 126
    return add(a, move(ring(q, r, -OS, 0.54 * C), W - r), dg(q, W * 0.27, 0, W * 0.73, C))


def g_dollar(p):
    b = g_S(p).bounds
    m, t = (b[0] + b[2]) / 2, p.a * 0.92
    return add(g_S(p), rect(m - t, C - 10, m + t, C + 92), rect(m - t, -92, m + t, 10))


def g_para(p):
    W = 470 + p.s
    s2 = p.s * 0.86
    body = both(add(flipx(dbowl(p, 300 + p.s, 0.40 * C, C), 300 + p.s), rect(150, 0.40 * C + p.h, 300, C - p.h)), rect(0, 0, 300 + p.s, C))
    left = pathops.Path()
    from geo import contour
    contour(left, [(300, C), (0, C, 0.29 * C), (0, 0.42 * C, 0.29 * C), (300, 0.42 * C)])
    x1 = 300 + s2 * 0.2
    return add(left, rect(x1 - s2, -90, x1, C), rect(x1 + 86, -90, x1 + 86 + s2, C), rect(x1 - 5, C - 2 * p.h, x1 + 90, C))


def small(p, f, k, y=0.0, boost=1.0):
    q = P(p.s / k * 0.84 * boost, 0, p.c, p.w)
    q.cnt = p.cnt
    g = f(q)
    x0 = g.bounds[0]
    return tr(g, a=k, d=k, e=-x0 * k, f=y)


def circled(p, f, k):
    W = 790
    q = P(p.s * 0.70, 0)
    r = ring(q, W, C / 2 - W / 2, C / 2 + W / 2)
    g = small(p, f, k, 0, 0.82)
    x0, y0, x1, y1 = g.bounds
    return add(r, move(g, W / 2 - (x0 + x1) / 2, C / 2 - (y0 + y1) / 2))


def g_tm(p):
    t = small(p, g_T, 0.46, 0)
    m = small(p, g_M, 0.46, 0)
    g = add(t, move(m, t.bounds[2] + 34))
    return move(g, 0, C - g.bounds[3])


def g_arrow(p):
    W, y, t = 780, MATH, p.s * 0.92
    hd = both(stroke([(W - 300, y + 300 * 1.0), (W, y), (W - 300, y - 300)], t), rect(-100, y - 236, W + 200, y + 236))
    tip = hd.bounds[2]
    return add(hd, rect(0, y - t / 2, tip - t * 0.8, y + t / 2))


def frac(p, a, b):
    n = small(p, a, 0.58, 0)
    d = small(p, b, 0.58, 0)
    n = move(n, 0, C - n.bounds[3])
    q = P(p.s * 0.80, 0)
    x = n.bounds[2]
    sl = dg(q, x - 30, 0, x + 250, C)
    return add(n, sl, move(d, x + 178))


# ---------------------------------------------------------------- marks, centred on x = 0, bottom at 0

def mk_acute(p):
    w, th = 158 + p.s * 0.45, 0.98 * p.s + 8
    return move(poly((0, 0), (w, SLOPE * w), (w, SLOPE * w + th), (0, th)), -w * 0.42)


def mk_grave(p):
    return flipx(mk_acute(p), 0)


def mk_circ(p):
    w, th = 132 + p.s * 0.42, 0.95 * p.s + 4
    k = SLOPE * w
    return poly((-w, 0), (0, k), (w, 0), (w, th), (0, k + th), (-w, th))


def mk_caron(p):
    g = mk_circ(p)
    return flipy(g, g.bounds[3])


def mk_ring(p):
    q = P(p.s * 0.72, 0)
    W = 176 + p.s * 0.7
    return move(ring(q, W, 0, W), -W / 2, -6)


def mk_macron(p):
    w = 160 + p.s * 0.2
    return rect(-w, 26, w, 26 + 1.7 * p.h)


def mk_breve(p):
    w, t = 142 + p.s * 0.3, p.s * 0.84
    return both(stroke([(-w, 230), (-w, t / 2, BIG), (w, t / 2, BIG), (w, 230)], t), rect(-400, 0, 400, 168))


def mk_hung(p):
    g = mk_acute(p)
    g = tr(g, a=0.72)
    k = 0.72 * (158 + p.s * 0.45) + 34 + p.s * 0.2
    return move(add(g, move(g, k)), -k / 2)


# ---------------------------------------------------------------- drawn with true curves


def g_i(p):
    return add(*sliced(p))


def g_exclam(p):
    y = BASE * p.s
    y1 = y + edge(p) + slit(p)
    return add(move(drop(p), 0, y), cut_foot(p, rect(0, -200, p.s, C), 0, p.s, y1))


def ds(p):
    return pw(p)


def dot(p, y=0.0, x=0.0):
    return move(drop(p, pw(p), pe(p)), x, y + BASE * p.s)


def dot_top(p, x=0.0):
    w = pw(p)
    return move(drop(p, w, pe(p)), x, X + 0.10 * p.s - pe(p) - SLOPE * w)


def qmark(p):
    w = pw(p) * 0.94
    e = 1.05 * p.s + 62
    return move(shard(p, w, e), 0, C + 26 - e - SLOPE * w)


def qr(p, x=0.0):
    return move(qmark(p), x)


def ql(p, x=0.0):
    return move(flipx(qmark(p), pw(p) * 0.94), x)


def quote(p, x=0.0):
    w = pw(p) * 0.88
    y = C - 0.95 * p.s - 128
    return poly((x, y), (x + w, y + SLOPE * w), (x + w, C + 14), (x, C + 14))


def mk_dier(p):
    w, g = p.s * 0.96, 62 + p.s * 0.46
    d = drop(p, w, edge(p) * 0.92)
    return move(add(move(d, -g / 2 - w), move(d, g / 2)), 0, 0)


def mk_dot(p):
    return move(drop(p, p.s), -p.a, 0)


def g_divide(p):
    W, w = mw(p), pw(p)
    d = drop(p, w, pe(p))
    mid = (pe(p) + SLOPE * w) / 2
    gap = 0.225 * 720 + p.s * 0.35
    return add(bar(p, MATH), move(d, W / 2 - w / 2, MATH + gap - mid), move(d, W / 2 - w / 2, MATH - gap - mid))


# ---------------------------------------------------------------- figures


# ---------------------------------------------------------------- letters


def g_at(p):
    q = P(p.s * 0.78, 0, p.c)
    W, y0, y1 = 900, -170, 740
    a, h = q.a, q.h
    cy = (y0 + y1) / 2
    xr, xs = W - a, 0.655 * W
    out = spline(q, (0.70 * W, y0 + 0.075 * (y1 - y0) + h), ((0.62 * W, y0 + h + 6), (0.56 * W, y0 + h), (0.50 * W, y0 + h)), quad((0.50 * W, y0 + h), (a, cy), False), quad((a, cy), (W / 2, y1 - h), True),
                 quad((W / 2, y1 - h), (xr, cy + 30), False), ((xr, cy - 130), (xr - 0.05 * W, 0.115 * C + h), (0.79 * W, 0.115 * C + h)), ((0.70 * W, 0.115 * C + h), (xs, 0.17 * C), (xs, 0.32 * C)), ((xs, 0.665 * C),))
    return add(out, move(ring(q, xs + a - 0.24 * W, 0.115 * C, 0.665 * C), 0.24 * W))


# ---------------------------------------------------------------- the m's arch, everywhere

def line(p, pts, s=None, closed=False):
    """Centreline with the m's corners: a vertex is square, or a true arc when it carries a radius."""
    return stroke(pts, s or p.s, p.c, closed)


def pill(p, W, y0, y1, s=None):
    """Closed round: the m's arch above, its mirror below, straight sides between."""
    s = s or p.s
    a, h = s / 2, p.c * s / 2
    r = W / 2 - a
    return line(p, [(a, y0 + h, r), (W - a, y0 + h, r), (W - a, y1 - h, r), (a, y1 - h, r)], s, True)


def dbowl(p, W, y0, y1):
    """Stem side square, far side round: the m's arch closed on its stem."""
    a, h = p.a, p.h
    r = min(W / 2 - a, (y1 - y0 - 2 * h) / 2 / p.c)
    return line(p, [(a, y0 + h), (W - a, y0 + h, r), (W - a, y1 - h, r), (a, y1 - h)], closed=True)


def reach(p, r):
    """Height, above the centre of an arch of centreline radius r, where the logo's slope cuts it square."""
    return r * p.c * SLOPE / math.hypot(1, SLOPE)


def mouth(W, a, yt, yb, side=1):
    """Opening of a round on its right (side=1) or left: two cuts on the logo's slope, at heights yt and yb of the stroke."""
    x = W - a if side > 0 else a
    n = (yt - yb) / (2 * SLOPE)
    k = lambda d: x + side * d
    return poly((k(-n), (yt + yb) / 2), (k(400), yb - SLOPE * 400), (k(400), yt + SLOPE * 400))


def below(x, y, slope):
    """Half-plane under the line of given slope through (x, y)."""
    f = lambda u: y + slope * (u - x)
    return poly((-900, f(-900)), (1900, f(1900)), (1900, -3000), (-900, -3000))


def above(x, y, slope):
    f = lambda u: y + slope * (u - x)
    return poly((-900, f(-900)), (1900, f(1900)), (1900, 3000), (-900, 3000))


def left_of(x):
    return rect(-900, -900, x, 1900)


def right_of(x):
    return rect(x, -900, 1900, 1900)


def slant(p, xl, y0, xr, y1, w=None):
    """Diagonal whose left edge meets (xl, y0) and right edge meets (xr, y1), so it lands on the corners it joins."""
    k = 0.0
    for _ in range(30):
        k = hw(p, (xr - k) - (xl + k), y1 - y0, w)
    return dg(p, xl + k, y0, xr - k, y1, w)


def e_cut(p, W, y0, y1, y):
    """Opening of the e: under its bar, down to a cut on the logo's slope."""
    x = W - p.a
    yb = y - p.h - max(74, 0.21 * (y1 - y0) - 0.10 * p.s) - 0.10 * p.s
    return both(rect(W * 0.5, -300, W + 300, y - p.h), above(x, yb, -SLOPE))


# ---------------------------------------------------------------- capitals: the m's arch at cap height


def g_N(p):
    W, a, h = WH(p), p.a, p.h
    return line(p, [(a, 0), (a, C - h), (W - a, C - h, W / 2 - a), (W - a, 0)])


def g_U(p):
    return turn(g_N(p), WH(p), C)


def g_V(p):
    return point(p, WH(p), C, 360)


# ---------------------------------------------------------------- figures: same arch, same cuts


def f_0s(p):
    W = WF(p)
    t = 0.78 * p.h
    y = lambda x: 0.5 * C + SLOPE * (x - W / 2)
    core = poly((p.a, y(p.a) - t), (W - p.a, y(W - p.a) - t), (W - p.a, y(W - p.a) + t), (p.a, y(p.a) + t))
    return add(f_0(p), core)


# ---------------------------------------------------------------- marks below

def mk_cedilla(p):
    """The logo's shard, hung under the letter as it hangs under the m."""
    w = 0.92 * p.s + 10
    top, low = -0.72 * slit(p), -140 - 0.1 * p.s
    return poly((-w / 2, top - SLOPE * w / 2), (w / 2, top + SLOPE * w / 2), (w / 2, low), (-w / 2, low - SLOPE * w))


# ---------------------------------------------------------------- the rest, on the same arch


def g_section(p):
    q = P(p.s * 0.88, 0, p.c)
    W, a, h = 0.86 * p.cnt + 1.5 * p.s, q.a, q.h
    T, B = C + OS - h, -0.19 * C + h
    u, xl, xr, cx = (T - B) / 3, a, W - a, W / 2
    R = min(cx - a, 0.54 * u / p.c)
    one = line(q, [(cx, T), (xl, T, BIG), (xl, T - u, BIG), (xr, T - u, BIG), (xr, T - 2 * u, BIG), (cx, T - 2 * u)])
    two = line(q, [(cx, T - u), (xl, T - u, BIG), (xl, B + u, BIG), (xr, B + u, BIG), (xr, B, BIG), (cx, B)])
    return add(one, two, end_right(q, xr, T, R, cx - 2), end_low(q, xl, B, R, cx + 2))


def g_euro(p):
    W = WF(p) + 0.12 * p.cnt
    k = min(1.55 * p.h, 76)
    base = move(sub(pill(p, W, -OS, C + OS), mouth(W, p.a, 0.735 * C, 0.265 * C)), 58)
    f = lambda y: poly((0, y), (0.66 * W, y), (0.66 * W + SLOPE * k, y + k), (0, y + k))
    return add(base, f(0.5 * C - 26 - k), f(0.5 * C + 26))


def end_right(p, x, T, r, x0, k=1.0):
    """Arch from (x0, T) to the right, ending on the logo's slope, square to its stroke."""
    c = math.cos(math.atan(SLOPE))
    g = line(p, [(x0, T), (x, T, r), (x, T - 1.5 * r * p.c)])
    return sub(g, both(right_of(x - 0.75 * r), below(x - r * (1 - c), T - r * p.c + k * reach(p, r), SLOPE)))


def end_left(p, x, T, r, x0, k=1.0):
    return flipx(end_right(p, -x, T, r, -x0, k), 0)


def end_low(p, x, B, r, x0, k=1.0):
    """Same end under a bowl, on its left."""
    return tr(end_right(p, -x, -B, r, -x0, k), a=-1, d=-1)


def g_eth(p):
    W, a, h, top = Wo(p), p.a, p.h, 0.94 * X
    st = line(p, [(0.24 * W, A - h), (W - a, A - h, W / 2 - a), (W - a, (top - OS) / 2)])
    t = min(1.5 * h, 62)
    x0, x1, y = 0.34 * W, 0.92 * W, A - 2 * h - t - 32
    return add(pill(p, W, -OS, top), st, poly((x0, y), (x1, y + SLOPE * (x1 - x0)), (x1, y + SLOPE * (x1 - x0) + t), (x0, y + t)))


def chevron(p, w, y0, y1, t=None):
    m, k = (y0 + y1) / 2, (y1 - y0) / 2 / w
    return both(stroke([(3 * w, m + 3 * w * k), (0, m), (3 * w, m - 3 * w * k)], t or p.s * 0.92), rect(-300, y0, 4 * w, y1))


def g_tilde(p):
    W, t = mw(p), p.s * 0.9
    k = 238 / (0.27 * W + 40)
    return both(stroke([(-240, MATH - 120 - 200 * k), (W * 0.27, MATH + 118, 96), (W * 0.73, MATH - 118, 96), (W + 240, MATH + 120 + 200 * k)], t, 1.0), rect(4, -300, W - 4, 1100))


def g_check(p):
    x = 0.27 * 640
    return both(stroke([(-60, 0.50 * C), (x, 0.12 * C), (x + 700, 0.12 * C + 700)], p.s), rect(0, -100, 900, 0.80 * C))


def g_yen(p):
    y = g_Y(p)
    m, k, g = (y.bounds[0] + y.bounds[2]) / 2, min(1.5 * p.h, 78), 50
    f = lambda t: rect(m - 188, t - k, m + 188, t)
    return add(y, f(0.40 * C - 30), f(0.40 * C - 30 - k - g))


def g_amp(p):
    W = 0.96 * WO(p) + 0.75 * p.s
    a, h = p.a, p.h
    T, B = C + OS - h, h - OS
    q, d = (0.235 * W, 0.625 * C), (0.235 * W - W - 20, 0.625 * C + 40)
    pth = spline(p, (q[0] - 1.4 * d[0], q[1] - 1.4 * d[1]), (q,), ((q[0] + 0.12 * d[0], q[1] + 0.12 * d[1]), (0.165 * W, T), (0.40 * W, T)), quad((0.40 * W, T), (0.605 * W, 0.795 * C), False),
                 ((0.605 * W, 0.56 * C), (a, 0.52 * C), (a, 0.245 * C)), quad((a, 0.245 * C), (0.36 * W, B), True), ((0.64 * W, B), (0.80 * W, 0.20 * C), (0.845 * W, 0.44 * C)))
    return both(pth, add(rect(-50, -OS, 0.7 * W, C + 20), rect(0.7 * W - 1, 0, 2 * W, C + 20)))


def mk_tilde(p):
    t, w = p.s * 0.86, 172 + p.s * 0.3
    k = 162 / (0.56 * w + 40)
    g = both(stroke([(-w - 240, -40 - 200 * k), (-w * 0.44, 122, 60), (w * 0.44, 18, 60), (w + 240, 180 + 200 * k)], t), rect(-w, -900, w, 1200))
    return move(g, 0, -g.bounds[1] + 14)


def flush(p, d):
    """Radius of an end whose outer corner stands at distance d from the centre of its arc."""
    return d * math.hypot(1, SLOPE) - p.a


def cross(p, W, H, k, r):
    """Two v point to point: upright ends, the same shoulder, k the steepness of the crossing."""
    a = p.a
    y = H / 2 - (W / 2 - a) * k
    f = lambda x0, x1: line(p, [(x0, 0), (x0, y, r), (x1, H - y, r), (x1, H)])
    return add(f(a, W - a), f(W - a, a))


def point(p, W, H, r):
    """Upright sides, an arch, then a point on the steep of the logo's cut: a v that is never a u."""
    a = p.a
    y = (W / 2 - a) / SLOPE
    return both(line(p, [(a, H), (a, y, r), (W / 2, 0), (W - a, y, r), (W - a, H)]), rect(-50, 0, W + 50, H))


class P:
    """A weight: stem s, side bearing sb, bar contrast c, counter cnt. On the logo's grid a stem is 1 and a counter 2.5."""
    def __init__(self, s, sb, c=1.0, w=1.0, cnt=280.0):
        self.s, self.sb, self.c, self.w, self.cnt = s, sb, c, w, cnt
        self.a, self.h = s / 2, c * s / 2

    @property
    def k(self):
        return self.cnt / 2.5


def span(p, i, j):
    """Width of i stems and j squares of counter."""
    return i * p.s + j * p.k * p.w


def slit(p):
    return 45 + 0.25 * p.s


def edge(p):
    return min(p.s + 17, 146)


def stem(p, x, top, y0=0.0):
    """Upright whose top is cut like the bar of the i."""
    return cut_top(p, rect(x, y0, x + p.s, top + 200), x, x + p.s, top)


def nib(p, W, y0, y1, side=1):
    """What the logo's cut takes off the end of a bar: right end at W, or left end at W with side=-1."""
    d = SLOPE * (y1 - y0)
    if side > 0:
        return poly((W - d, y0), (W, y1), (W + 90, y1 + 1), (W + 90, y0 - 1), (W - d, y0 - 1))
    return poly((W, y0), (W + d, y1), (W + d, y1 + 1), (W - 90, y1 + 1), (W - 90, y0))


def Wn(p):
    return span(p, 2, 2.5)


def Wo(p):
    return span(p, 2, 2.75)


def g_m(p):
    a, h, step = p.a, p.h, p.s + p.cnt
    l = line(p, [(a, 0), (a, X - h), (a + step, X - h, step / 2), (a + step, 0)])
    q = line(p, [(a + step, 0), (a + step, X - h, step / 2), (a + 2 * step, X - h, step / 2), (a + 2 * step, 0)])
    return add(l, q)


def g_w(p):
    return turn(g_m(p), 3 * p.s + 2 * p.cnt, X)


def g_h(p):
    return add(stem(p, 0, A), arch(p, Wn(p)))


def g_b(p):
    return add(stem(p, 0, A), dbowl(p, Wn(p), 0, X))


def g_d(p):
    W = Wn(p)
    return add(stem(p, W - p.s, A), flipx(dbowl(p, W, 0, X), W))


def g_p(p):
    return cut_foot(p, add(rect(0, D - 60, p.s, X), dbowl(p, Wn(p), 0, X)), 0, p.s, D)


def g_q(p):
    W = Wn(p)
    return cut_foot(p, add(rect(W - p.s, D - 60, W, X), flipx(dbowl(p, W, 0, X), W)), W - p.s, W, D)


def g_a1(p):
    return flipx(dbowl(p, Wn(p), 0, X), Wn(p))


def g_g(p):
    W, a, h = Wn(p), p.a, p.h
    return add(g_a1(p), sub(line(p, [(W - a, X), (W - a, D + h, -(D + h) / p.c), (0, D + h)]), nib(p, 0, D, D + 2 * h, -1)))


def g_y(p):
    """The u, on the foot of the g."""
    W, a, h = Wn(p), p.a, p.h
    return add(g_u(p), sub(line(p, [(W - a, X), (W - a, D + h, -(D + h) / p.c), (0, D + h)]), nib(p, 0, D, D + 2 * h, -1)))


def g_f(p):
    x, W = span(p, 0.5, 0.5), span(p, 1, 2)
    top = sub(line(p, [(x, 0), (x, A - p.h, span(p, 0.5, 0.75)), (W, A - p.h)]), nib(p, W, A - 2 * p.h, A))
    return add(top, rect(0, X - 2 * p.h, W, X))


def g_t(p):
    x, W = span(p, 0.5, 0.5), span(p, 1, 2)
    st = line(p, [(x, 6 * U + 200), (x, p.h, span(p, 0.5, 0.75)), (W, p.h)])
    return add(cut_top(p, st, x - p.a, x + p.a, 6 * U), rect(0, X - 2 * p.h, W, X))


def g_l(p):
    st = line(p, [(p.a, A + 200), (p.a, p.h, span(p, 0.5, 0.5)), (span(p, 1, 1), p.h)])
    return cut_top(p, st, 0, p.s, A)


ITOP = 4.89


def sliced(p, x=0.0):
    """Bar cut under the x-height, and its piece above the slit."""
    top = ITOP * U
    return stem(p, x, top), move(drop(p), x, top + slit(p) - SLOPE * p.s)


def g_j(p):
    x = p.k
    st = line(p, [(x + p.a, X + 200), (x + p.a, D + p.h, span(p, 0.5, 0.5)), (0, D + p.h)])
    return add(cut_top(p, st, x, x + p.s, ITOP * U), sliced(p, x)[1])


def g_j0(p):
    x = p.k
    return line(p, [(x + p.a, X), (x + p.a, D + p.h, span(p, 0.5, 0.5)), (0, D + p.h)])


def g_r(p):
    """The circle of the o, set on a stem and stopped by the logo's cut."""
    r = Wo(p) / 2 - p.a
    return add(rect(0, 0, p.s, X), end_right(p, span(p, 0.5, 0.5) + r, X - p.h, r, 0))


def g_o(p):
    return pill(p, Wo(p), 0, X)


def g_c(p):
    W = Wo(p)
    r = min(W / 2 - p.a, (X - 2 * p.h) / 2 / p.c)
    d = X / 2 - p.h - r * p.c + SLOPE * r * p.c
    return sub(pill(p, W, 0, X), mouth(W, p.a, X / 2 + d, X / 2 - d))


def e_tail(p, body, W, y):
    """Under the bar the round opens, and its end comes back to the right edge, cut on the logo's slope."""
    x = W - span(p, 0.5, 1)
    r = flush(p, W - x)
    tail = tr(end_right(p, x + r, -p.h, r, W / 2 - 2), d=-1)
    return add(sub(body, rect(W / 2, -50, W + 50, y - p.h)), tail, rect(p.a, y - p.h, W - p.a, y + p.h))


def g_e(p):
    return e_tail(p, g_o(p), Wo(p), ebar(p))


def e_half(p, W, H, y):
    return e_tail(p, dbowl(p, W, 0, H), W, y)


def ebar(p):
    return X / 2


def g_a(p):
    W, a, h = span(p, 2, 2.25), p.a, p.h
    r, T, y, q = W / 2 - a, X - h, 2.75 * U - h, flush(p, W / 2)
    top = line(p, [(W / 2, T), (W - a, T, r), (W - a, 0)])
    bowl = line(p, [(W - a, y), (a, y, BIG), (a, h, BIG), (W - a, h)])
    return add(top, end_left(p, W / 2 - q, T, q, W / 2 + 2), bowl)


def esh(p, W, y0, y1, m):
    """S made of four arcs on a level spine; both ends come back to the edge, cut on the logo's slope."""
    a, h, cx = p.a, p.h, W / 2
    T, B, q = y1 - h, y0 + h, flush(p, W / 2)
    body = line(p, [(cx, T), (a, T, BIG), (a, m, BIG), (W - a, m, BIG), (W - a, B, BIG), (cx, B)])
    return add(body, end_right(p, cx + q, T, q, cx - 2), end_low(p, cx - q, B, q, cx + 2))


def g_s(p):
    return esh(p, span(p, 2, 2), 0, X, X / 2)


def g_v(p):
    return point(p, Wn(p), X, 300)


def g_x(p):
    return cross(p, span(p, 2, 2.25), X, 1.0, 260)


def g_z(p):
    return zed(p, span(p, 2, 2), X)


def zed(p, W, H):
    b = 2 * p.h
    return add(sub(rect(0, H - b, W, H), nib(p, 0, H - b, H, -1)), rect(0, 0, W, b), slant(p, 0, b, W, H - b))


def kay(p, W, H, top, m):
    """Stem, and the right half of an arch over its mirror."""
    a = p.a
    r = min(W - 3 * a, (H - m) / p.c, m / p.c, span(p, 0.5, 2.25))
    f = lambda y: line(p, [(a, m), (W - a, m, r), (W - a, y)])
    return add(stem(p, 0, top), f(H), f(0))


def g_k(p):
    return kay(p, span(p, 2, 2.25), X, A, X / 2)


def g_ae(p):
    return add(g_a(p), move(e_half(p, Wn(p), X, ebar(p)), span(p, 1, 2.25)))


def g_oe(p):
    return add(g_a1(p), move(e_half(p, Wn(p), X, ebar(p)), span(p, 1, 2.5)))


def g_dcroat(p):
    W = Wn(p)
    return add(g_d(p), rect(W - p.s - 1.4 * p.k, 5.125 * U, W + 0.35 * p.k, 5.125 * U + 1.6 * p.h))


# ---------------------------------------------------------------- capitals

MID = 3.375


def WH(p):
    return span(p, 2, 3)


def WO(p):
    return span(p, 2, 3.25)


def cw(p):
    return 3 * p.k * p.w


def g_A(p):
    W, a, h, y = WH(p), p.a, p.h, 2 * U
    return add(line(p, [(a, 0), (a, C - h), (W - a, C - h, W / 2 - a), (W - a, 0)]), rect(a, y - h, W - a, y + h))


def g_B(p):
    m = MID * U
    return add(dbowl(p, span(p, 2, 2.5), m - p.h, C), dbowl(p, span(p, 2, 2.75), 0, m + p.h))


def g_D(p):
    return dbowl(p, WH(p), 0, C)


def g_E(p):
    W, m, h = span(p, 1, 3), MID * U, p.h
    mid = sub(rect(0, m - h, span(p, 1, 2.75), m + h), nib(p, span(p, 1, 2.75), m - h, m + h))
    return add(rect(0, 0, p.s, C), rect(0, 0, W, 2 * h), rect(0, C - 2 * h, W, C), mid)


def g_F(p):
    W, m, h = span(p, 1, 3), 3 * U, p.h
    mid = sub(rect(0, m - h, span(p, 1, 2.75), m + h), nib(p, span(p, 1, 2.75), m - h, m + h))
    return add(rect(0, 0, p.s, C), rect(0, C - 2 * h, W, C), mid)


def g_H(p):
    W, m = WH(p), MID * U
    return add(stem(p, 0, C), rect(W - p.s, 0, W, C), rect(p.a, m - p.h, W, m + p.h))


def g_I(p):
    return stem(p, 0, C)


def g_J(p):
    W, a, B = span(p, 2, 2), p.a, p.h
    q = flush(p, W / 2)
    return add(line(p, [(W - a, C), (W - a, B, W / 2 - a), (W / 2 - 2, B)]), end_low(p, W / 2 - q, B, q, W / 2 + 2))


def g_K(p):
    return kay(p, span(p, 2, 2.75), C, C, MID * U)


def g_L(p):
    return add(stem(p, 0, C), rect(0, 0, span(p, 1, 2.75), 2 * p.h))


def g_M(p):
    a, h, step = p.a, p.h, p.s + p.cnt * p.w
    return add(line(p, [(a, 0), (a, C - h), (a + step, C - h, step / 2), (a + step, 0)]),
               line(p, [(a + step, 0), (a + step, C - h, step / 2), (a + 2 * step, C - h, step / 2), (a + 2 * step, 0)]))


def g_W(p):
    return turn(g_M(p), 3 * p.s + 2 * p.cnt * p.w, C)


def g_O(p):
    return pill(p, WO(p), 0, C)


def g_C(p):
    W = WH(p)
    return sub(pill(p, W, 0, C), mouth(W, p.a, 4.5 * U, 2 * U))


def g_G(p):
    W, y = WO(p), 3.25 * U
    gap = both(rect(W * 0.5, y, W + 300, C), below(W - p.a, 4.5 * U, SLOPE))
    return add(sub(pill(p, W, 0, C), gap), rect(span(p, 1, 1.75), y - 2 * p.h, W - p.a, y))


def g_P(p):
    return add(rect(0, 0, p.s, C), dbowl(p, span(p, 2, 2.75), 3 * U - p.h, C))


def g_Q(p):
    """The O and the logo's shard, set across it."""
    x0, w = span(p, 1, 1.75), p.s
    y0, y1 = -1.25 * U, 2.25 * U - SLOPE * w
    return add(g_O(p), poly((x0, y0), (x0 + w, y0 + SLOPE * w), (x0 + w, y1 + SLOPE * w), (x0, y1)))


def g_R(p):
    """The bowl of the P on an arch, as the two arches of the m meet."""
    W, a, m = span(p, 2, 2.75), p.a, 3 * U
    leg = line(p, [(a, m), (W - a, m, min(span(p, 0.5, 1.75), m / p.c)), (W - a, 0)])
    return add(rect(0, 0, p.s, C), dbowl(p, W, m - p.h, C), leg)


def g_S(p):
    return esh(p, span(p, 2, 2.5), 0, C, MID * U)


def g_T(p):
    W = span(p, 1, 4)
    return add(sub(rect(0, C - 2 * p.h, W, C), nib(p, 0, C - 2 * p.h, C, -1)), rect(W / 2 - p.a, 0, W / 2 + p.a, C))


def g_Y(p):
    W, a, y = WH(p), p.a, 2.5 * U + p.h
    r = min(W / 2 - a, (C - y) / p.c)
    return add(line(p, [(a, C), (a, y, r), (W - a, y, r), (W - a, C)]), rect(W / 2 - a, 0, W / 2 + a, y))


def g_Z(p):
    return zed(p, span(p, 2, 2.5), C)


def g_X(p):
    return cross(p, WH(p), C, 1.25, 330)


def g_AE(p):
    w1, a, h, y = span(p, 1, 3), p.a, p.h, 2 * U
    return add(move(g_E(p), w1), line(p, [(a, 0), (a, C - h, w1 / 2), (w1 + p.s, C - h)]), rect(a, y - h, w1 + a, y + h))


def g_OE(p):
    w1 = WH(p)
    return add(flipx(dbowl(p, w1, 0, C), w1), move(g_E(p), w1 - p.s))


def g_Eth(p):
    m = MID * U
    return add(move(g_D(p), 0.5 * p.k), rect(0, m - p.h, span(p, 1, 1.75), m + p.h))


def g_Thorn(p):
    return add(stem(p, 0, C), dbowl(p, span(p, 2, 2.75), 1.25 * U, 5.25 * U))


# ---------------------------------------------------------------- figures

def WF(p):
    return span(p, 2, 2.5)


def f_0(p):
    return pill(p, WF(p), 0, C)


def f_1(p):
    """Stem cut like the bar of the i; the flag runs on the same cut."""
    f = 1.25 * p.k
    top = lambda x: C - SLOPE * (f + p.s - x)
    flag = poly((0, top(0) - 2 * p.h), (f + 1, top(f + 1) - 2 * p.h), (f + 1, top(f + 1)), (0, top(0)))
    return add(stem(p, f, C), flag)


def f_2(p):
    W, a, h = WF(p), p.a, p.h
    T, b, xr, ym, cx = C - h, 2 * h, W - a, 3.75 * U, W / 2
    k = p.s
    for _ in range(30):
        k = p.a * math.hypot(xr - k, (ym - b) / p.c) / ((ym - b) / p.c)
    ux, uy, r = xr - k, ym - b, flush(p, cx)
    st = line(p, [(cx, T), (xr, T, xr - cx), (xr, ym, 0.55 * (xr - cx)), (k - ux, b - uy)])
    return add(both(st, rect(-50, b, W + 50, C + 50)), end_left(p, cx - r, T, r, cx + 2), rect(0, 0, W, b))


def f_3(p):
    W, a, h, m = WF(p), p.a, p.h, MID * U
    T, B, xu, xm, cx = C - h, h, span(p, 1.5, 2.25), span(p, 0.5, 1.25), W / 2
    q = flush(p, cx)
    up = line(p, [(cx - 1, T), (xu, T, BIG), (xu, m, BIG), (xm, m)])
    lo = line(p, [(xm, m), (W - a, m, BIG), (W - a, B, BIG), (cx - 1, B)])
    return add(up, lo, end_left(p, cx - q, T, q, cx + 2), end_low(p, cx - q, B, q, cx + 2))


def f_4(p):
    x, y, b = span(p, 1, 2), 1.25 * U, 2 * p.h
    W = span(p, 2, 2.75)
    g = add(rect(x, 0, x + p.s, C), rect(0, y, W, y + b), slant(p, 0, y + b, x + p.s, C))
    return cut_top(p, g, 0, x + p.s, C)


def f_5(p):
    W, a, h, w = WF(p), p.a, p.h, span(p, 2, 2.25)
    B, m, cx = h, 4 * U - h, W / 2
    q = flush(p, cx)
    top = sub(rect(0, C - 2 * h, w, C), nib(p, w, C - 2 * h, C))
    st = line(p, [(a, C), (a, m), (W - a, m, BIG), (W - a, B, BIG), (cx - 1, B)])
    return add(top, st, end_low(p, cx - q, B, q, cx + 2))


def f_6(p):
    W, a = WF(p), p.a
    T, r, top, q = C - p.h, W / 2 - a, 4 * U, flush(p, W / 2)
    return add(line(p, [(a, top / 2), (a, T, r), (W / 2 + 2, T)]), end_right(p, W / 2 + q, T, q, W / 2 - 2), pill(p, W, 0, top))


def f_9(p):
    return turn(f_6(p), WF(p), C)


def f_7(p):
    W, b = span(p, 2, 2.25), 2 * p.h
    return add(sub(rect(0, C - b, W, C), nib(p, 0, C - b, C, -1)), slant(p, 0.75 * p.k, 0, W, C - b))


def f_8(p):
    W, m = WF(p), MID * U
    return add(move(pill(p, span(p, 2, 2.25), m - p.h, C), 0.125 * p.k), pill(p, W, 0, m + p.h))


# ---------------------------------------------------------------- punctuation on the grid

BASE = -0.25


def pw(p):
    return 1.2 * p.s + 5.6


def pe(p):
    return 0.9 * p.s + 11.2


def disc(cx, cy, r):
    return poly((cx - r, cy - r, r), (cx + r, cy - r, r), (cx + r, cy + r, r), (cx - r, cy + r, r))


def comma(p, y=0.0, x=0.0):
    """The dot, whole, and a horn under its right half: two true arcs that leave it upright, stopped by the logo's cut as the arm of the r."""
    w, y0 = pw(p), BASE * p.s
    xi = 0.44 * w
    yi, yb = y0 + SLOPE * xi, y0 + SLOPE * w - 0.25 * p.s
    xt, yt = 0.12 * p.s, y0 - 0.6 * p.s - 56
    r1 = ((w - xt) ** 2 + (yb - yt) ** 2) / (2 * (w - xt))
    r2 = ((xi - xt) ** 2 + (yi - yt) ** 2) / (2 * (xi - xt))
    horn = add(rect(xi, yb, w, y0 + SLOPE * w), both(disc(w - r1, yb, r1), rect(xi - 900, yt - 9, w, yb)))
    horn = sub(horn, disc(xi - r2, yi, r2), rect(xi - 1900, yt - 99, xi - r2, yb + 99))
    return move(both(add(dot(p), horn), above(xt, yt + 0.16 * p.s + 8, SLOPE)), x, y)


def low_quote(p, x=0.0):
    tail = 0.84 * p.s + 14
    return move(drop(p, pw(p), pe(p) + tail), x, BASE * p.s - tail)


def apostrophe(p):
    """Between the upright tick and the acute: the tick's left flank, the acute's slanted top, a right flank leaning to a foot on the logo's cut."""
    w, h, top = pw(p), 93 + 1.475 * p.s, C + 26
    f = 0.42 * w
    return poly((0, top - h), (f, top - h + SLOPE * f), (w, top), (0, top - SLOPE * w))


def g_question(p):
    W, a, h = span(p, 2, 2.25), p.a, p.h
    r, T, y1 = W / 2 - a, C - h, BASE * p.s + edge(p) + slit(p)
    ym, xs, q = max(3 * U, y1 + SLOPE * p.s + h + 26), W / 2, flush(p, W / 2)
    st = line(p, [(xs, T), (W - a, T, r), (W - a, ym, r), (xs, ym), (xs, -200)])
    return add(cut_foot(p, st, xs - a, xs + a, y1), end_left(p, xs - q, T, q, xs + 2), move(drop(p), xs - a, BASE * p.s))


def g_germandbls(p):
    W, a, h = span(p, 2, 2.75), p.a, p.h
    T, m, xu = A - h, 2.875 * U, span(p, 1.5, 2.5)
    up = line(p, [(a, 0), (a, T, (xu - a) / 2), (xu, T, BIG), (xu, m, BIG), (span(p, 1, 1), m)])
    lo = line(p, [(span(p, 1, 1), m), (W - a, m, BIG), (W - a, h, BIG), (span(p, 1, 0.75), h)])
    return add(up, lo)


def g_sterling(p):
    W, a, h = span(p, 2, 2.75), p.a, p.h
    T, x = C - h, span(p, 0.5, 0.75)
    cx = (x + W - a) / 2
    q = flush(p, W - cx)
    st = line(p, [(x, h), (x, T, cx - x), (cx + 2, T)])
    return add(st, end_right(p, cx + q, T, q, cx - 2), rect(0, 0, W, 2 * h), rect(0, 3 * U - h, span(p, 1, 2.25), 3 * U + h))


def mk_comma(p):
    return mk_cedilla(p)


def mk_ogonek(p, stem=False):
    """Leaves the letter flush with its right edge, turns once, ends flat."""
    k = 82 / 118
    t = min(0.26 * p.s + 32.6, p.s / math.hypot(1, k))
    x, yb = p.a - t / 2 * math.hypot(1, k), -218 + t / 2
    g = line(P(t, 0, 1.0), [(x + 26 * k, 26), (x - 92 * k, -92, 60), (x - 92 * k, yb, 74), (x + 62, yb)])
    return both(g, rect(-400, -400, 400, 0)) if stem else g
