"""Lays every letter and figure on the logo's grid: python sources/check_grid.py [out.json]. Lists what stands off the grid
and, with a path, writes the outlines there.

One square is one SemiBold stem (112 units), split in eighths. Checked on the SemiBold: the box of each sign and all its
upright and level edges. Cuts, diagonals and the ends they carry are free: the logo's slope (0.64) sets them. Exit 1 when something is off."""
import json
import math
import sys
import pathops
import build as B
import glyphs as G
from geo import tr
from fontTools.pens.svgPathPen import SVGPathPen

STEP = G.U / 8
SIGNS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
on = lambda v: abs(v - round(v / STEP) * STEP) < 0.75


def segments(path):
    cur = start = None
    for v, pts in path.segments:
        if v == "moveTo": cur = start = pts[0]
        elif v == "lineTo": yield "L", cur, pts[0], None, None; cur = pts[0]
        elif v == "curveTo": yield "C", cur, pts[2], pts[0], pts[1]; cur = pts[2]
        elif v in ("closePath", "endPath") and start and math.dist(cur, start) > 0.05: yield "L", cur, start, None, None; cur = start


def circles(path):
    """True circles the arcs of an outline belong to."""
    found = {}
    for k, p, q, c1, c2 in segments(path):
        if k != "C" or math.dist(p, q) < 30: continue
        t1, t2 = (c1[0] - p[0], c1[1] - p[1]), (q[0] - c2[0], q[1] - c2[1])
        det = t1[0] * t2[1] - t1[1] * t2[0]
        if abs(det) < 1e-6: continue
        d1, d2 = t1[0] * p[0] + t1[1] * p[1], t2[0] * q[0] + t2[1] * q[1]
        x, y = (d1 * t2[1] - d2 * t1[1]) / det, (t1[0] * d2 - t2[0] * d1) / det
        r1, r2 = math.dist((x, y), p), math.dist((x, y), q)
        if abs(r1 - r2) < 1.5: found[(round(x / 4), round(y / 4), round(r1 / 4))] = (round(x, 1), round(y, 1), round((r1 + r2) / 2, 1))
    return list(found.values())


if __name__ == "__main__":
    gs, _ = B.glyph_set(B.weight("SemiBold"))
    names = dict(zip("0123456789", ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]))
    out, off = {}, {}
    for ch in SIGNS:
        path, l, *_ = gs[names.get(ch, ch)]
        path = pathops.Path(tr(path, e=-l)); path.simplify(fix_winding=True, keep_starting_points=False)
        x0, y0, x1, y1 = path.bounds
        cut = [e for k, p, q, *_ in segments(path) if k == "L" and abs(p[0] - q[0]) > 1 and abs(p[1] - q[1]) > 1 for e in (p, q)]
        free = lambda i, v: any(abs(e[i] - v) < 0.3 for e in cut)
        bad = [f"{n} {v / G.U:.3f}" for n, i, v in (("left", 0, x0), ("right", 0, x1), ("bottom", 1, y0), ("top", 1, y1)) if not on(v) and not free(i, v)]
        for k, p, q, *_ in segments(path):
            if k == "L" and math.dist(p, q) > 0.2 * G.U:
                if abs(p[0] - q[0]) < 0.3 and not on(p[0]): bad.append(f"x {p[0] / G.U:.3f}")
                if abs(p[1] - q[1]) < 0.3 and not on(p[1]): bad.append(f"y {p[1] / G.U:.3f}")
        if bad: off[ch] = sorted(set(bad))
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip(".")); tr(path, d=-1).draw(pen)
        out[ch] = {"d": pen.getCommands(), "w": x1, "c": circles(path)}
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w") as f:
            json.dump(out, f)
    for ch, b in off.items(): print(ch, *b, sep="  ")
    print(len(SIGNS) - len(off), "signs on the grid (ends carried by a cut are free),", len(off), "off")
    sys.exit(bool(off))
