"""Finds stray corners in the drawn outlines: python sources/check_outlines.py. Exit 1 when any is left."""
import math, sys
from concurrent.futures import ProcessPoolExecutor
import pathops
import build as B
import glyphs as G

def nodes(path):
    out, cur, contour = [], None, []
    for v, pts in path.segments:
        if v == "moveTo": contour = [("M", pts[0], pts[0], pts[0])]
        elif v == "lineTo": contour.append(("L", pts[0], None, None))
        elif v == "curveTo": contour.append(("C", pts[-1], pts[0], pts[-2]))
        elif v == "qCurveTo": contour.append(("C", pts[-1], pts[0], pts[-2] if len(pts) > 1 else pts[0]))
        elif v in ("closePath", "endPath"): out.append(contour)
    return out

def scan(path):
    found = []
    for c in nodes(path):
        p0 = c[0][1]; segs, cur = [], p0
        for k, e, a, b in c[1:]:
            if math.dist(cur, e) > 0.05: segs.append((k, cur, e, a if k == "C" else e, b if k == "C" else cur))
            cur = e
        if math.dist(cur, p0) > 0.05: segs.append(("L", cur, p0, p0, cur))
        n = len(segs)
        def ang(u, v): return math.atan2(v[1] - u[1], v[0] - u[0])
        turns = []
        for i in range(n):
            s, t = segs[i], segs[(i + 1) % n]
            i_dir = ang(s[4], s[2]) if math.dist(s[4], s[2]) > 0.05 else ang(s[1], s[2])
            o_dir = ang(t[1], t[3]) if math.dist(t[1], t[3]) > 0.05 else ang(t[1], t[2])
            d = math.degrees((o_dir - i_dir + math.pi) % (2 * math.pi) - math.pi)
            turns.append(d)
        for i in range(n):
            s = segs[i]; L = math.dist(s[1], s[2]); a, b = turns[i - 1], turns[i]
            if 0.5 < L < 14 and abs(a) > 6 and abs(b) > 6: found.append(("nub", round(L, 1), tuple(map(round, s[2]))))
            if 2.5 < abs(b) < 14 : found.append(("kink", round(b, 1), tuple(map(round, s[2]))))
    return found

def check(style):
    p = B.weight(style)
    out = []
    for n, v in B.glyph_set(p)[0].items():
        q = pathops.Path(v[0]); q.simplify(fix_winding=True, keep_starting_points=False)
        out += [(n, style, *f) for f in scan(q)]
    return out

if __name__ == "__main__":
    bad = {}
    with ProcessPoolExecutor(5) as ex:
        for l in ex.map(check, B.WEIGHTS):
            for n, *f in l: bad.setdefault(n, []).append(f)
    for n, l in bad.items(): print(n, *l[:4], f"(+{len(l) - 4})" if len(l) > 4 else "")
    print(len(bad), "glyphs with stray corners, 5 weights checked, accented letters included")
    sys.exit(bool(bad))
