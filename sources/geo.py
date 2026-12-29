"""Exact stroker for filleted polylines: lines and circular arcs only."""
import math
import pathops
from pathops import PathOp

KAPPA = lambda sweep: 4 / 3 * math.tan(sweep / 4)


def _unit(ax, ay, bx, by):
    d = math.hypot(bx - ax, by - ay)
    return (bx - ax) / d, (by - ay) / d


def contour(path, pts, sy=1.0):
    """Closed contour from (x, y, r) vertices; r rounds the vertex with a true arc. y is scaled by sy at the end."""
    n = len(pts)
    pts = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in pts]
    info = []
    for i in range(n):
        ax, ay, _ = pts[i - 1]
        bx, by, r = pts[i]
        cx, cy, _ = pts[(i + 1) % n]
        d1, d2 = _unit(ax, ay, bx, by), _unit(bx, by, cx, cy)
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        info.append([d1, d2, turn, r * abs(math.tan(turn / 2)) if r > 0 else 0.0])
    for _ in range(4):
        for i in range(n):
            j = (i + 1) % n
            seg = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
            tot = info[i][3] + info[j][3]
            if tot > seg + 1e-9:
                k = seg / tot
                info[i][3] *= k
                info[j][3] *= k
    pen = path.getPen()
    out = lambda x, y: (x, y * sy)
    started = False
    for i in range(n):
        x, y, _ = pts[i]
        d1, d2, turn, t = info[i]
        if t < 1e-6 or abs(turn) < 1e-6:
            (pen.lineTo if started else pen.moveTo)(out(x, y))
            started = True
            continue
        r = t / abs(math.tan(turn / 2))
        sx, sy_ = x - d1[0] * t, y - d1[1] * t
        (pen.lineTo if started else pen.moveTo)(out(sx, sy_))
        started = True
        s = 1 if turn > 0 else -1
        ox, oy = sx - d1[1] * r * s, sy_ + d1[0] * r * s
        a0 = math.atan2(sy_ - oy, sx - ox)
        cuts = [0.0]
        q = math.pi / 2
        k = math.floor(a0 / q)
        for m in range(-8, 9):
            da = (k + m) * q - a0
            if 1e-3 < da * s < abs(turn) - 1e-3:
                cuts.append(da * s)
        cuts = sorted(cuts) + [abs(turn)]
        for u, v in zip(cuts, cuts[1:]):
            b0, b1 = a0 + u * s, a0 + v * s
            h = KAPPA(v - u) * r * s
            p0 = (ox + r * math.cos(b0), oy + r * math.sin(b0))
            p1 = (ox + r * math.cos(b1), oy + r * math.sin(b1))
            pen.curveTo(out(p0[0] - h * math.sin(b0), p0[1] + h * math.cos(b0)),
                        out(p1[0] + h * math.sin(b1), p1[1] - h * math.cos(b1)), out(*p1))
    pen.closePath()


def _offset(pts, h, closed):
    n = len(pts)
    res = []
    for i in range(n):
        x, y = pts[i][0], pts[i][1]
        r = pts[i][2] if len(pts[i]) > 2 else 0.0
        has_prev, has_next = closed or i > 0, closed or i < n - 1
        d1 = _unit(*pts[i - 1][:2], x, y) if has_prev else None
        d2 = _unit(x, y, *pts[(i + 1) % n][:2]) if has_next else None
        if d1 is None or d2 is None:
            d = d1 or d2
            res.append((x - d[1] * h, y + d[0] * h, 0.0))
            continue
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        n1 = (-d1[1], d1[0])
        k = math.tan(turn / 2)
        res.append((x + h * n1[0] - h * k * d1[0], y + h * n1[1] - h * k * d1[1],
                    max(0.0, r - h * (1 if turn > 0 else -1)) if r > 0 else 0.0))
    return res


def clamp(pts, closed):
    """Largest radii that fit the centreline: neighbours share a segment, a smaller one leaves the rest to the other."""
    n = len(pts)
    seg = [math.hypot(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
    t, k = [0.0] * n, [0.0] * n
    for i in range(n):
        if not closed and i in (0, n - 1) or not pts[i][2]:
            continue
        d1, d2 = _unit(*pts[i - 1][:2], *pts[i][:2]), _unit(*pts[i][:2], *pts[(i + 1) % n][:2])
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        k[i] = abs(math.tan(turn / 2))
        t[i] = pts[i][2] * k[i]
    for _ in range(6):
        new = t[:]
        for i in range(n):
            if t[i]:
                for s, j in ((seg[i], (i + 1) % n), (seg[i - 1], i - 1)):
                    new[i] = min(new[i], max(s / 2, s - t[j]))
        t = new
    return [(p[0], p[1], t[i] / k[i] if k[i] > 1e-9 else 0.0) for i, p in enumerate(pts)]


def stroke(pts, w, c=1.0, closed=False):
    """Stroke a centreline given in final coordinates. c < 1 thins horizontals (stem w, bar c*w)."""
    p = [(q[0], q[1] / c, q[2] if len(q) > 2 else 0.0) for q in pts]
    p = clamp(p, closed)
    left, right = _offset(p, w / 2, closed), _offset(p, -w / 2, closed)
    path = pathops.Path()
    if closed:
        outer, inner = pathops.Path(), pathops.Path()
        contour(outer, left, c)
        contour(inner, right, c)
        big, small = (outer, inner) if abs(outer.area) > abs(inner.area) else (inner, outer)
        return sub(big, small)
    contour(path, left + right[::-1], c)
    return path


def poly(*pts):
    p = pathops.Path()
    contour(p, list(pts))
    return p


def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def add(*paths):
    res = paths[0]
    for p in paths[1:]:
        res = pathops.op(res, p, PathOp.UNION, fix_winding=True, keep_starting_points=False)
    return res


def sub(a, *bs):
    for b in bs:
        a = pathops.op(a, b, PathOp.DIFFERENCE, fix_winding=True, keep_starting_points=False)
    return a


def both(a, b):
    return pathops.op(a, b, PathOp.INTERSECTION, fix_winding=True, keep_starting_points=False)


def tr(p, a=1, b=0, c=0, d=1, e=0, f=0):
    return p.transform(a, b, c, d, e, f)


def move(p, dx, dy=0):
    return tr(p, e=dx, f=dy)


def flipx(p, w):
    return tr(p, a=-1, e=w)


def flipy(p, h):
    return tr(p, d=-1, f=h)


def turn(p, w, h):
    return tr(p, a=-1, d=-1, e=w, f=h)
