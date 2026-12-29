"""Writes what the Python generator draws, for the LurLang one to be held against: python compare/dump.py <out dir>

<Weight>.glyphs   every sign: G <name> <left> <right> <advance> <unicodes>, then its outline
<Weight>.simple   the same signs without overlap, outer rings clockwise, as they go to the TrueType converter
<Weight>.ops      every union, difference and intersection: O <op>, then A, B and R, each followed by an outline
An outline is a list of lines M x y, L x y, C x1 y1 x2 y2 x y and Z, in font units."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sources"))
import pathops

NAMES = {pathops.PathOp.UNION: "union", pathops.PathOp.DIFFERENCE: "difference", pathops.PathOp.INTERSECTION: "intersection"}
CODES = {"moveTo": "M", "lineTo": "L", "curveTo": "C"}
calls = []
real = pathops.op


def lines(path):
    """Skia turns some cubics into quadratics: they are written back as the cubics they equal."""
    out, cur = [], None
    for verb, pts in path.segments:
        if verb in ("closePath", "endPath"):
            out.append("Z")
            continue
        if verb == "qCurveTo":
            *off, end = pts
            ends = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(off, off[1:])] + [end]
            for c, e in zip(off, ends):
                out.append("C" + "".join(f" {v:.6f}" for p, q in ((cur, c), (e, c)) for v in (p[0] + (q[0] - p[0]) * 2 / 3, p[1] + (q[1] - p[1]) * 2 / 3)) + f" {e[0]:.6f} {e[1]:.6f}")
                cur = e
            continue
        out.append(CODES[verb] + "".join(f" {v:.6f}" for p in pts for v in p))
        cur = pts[-1]
    return out


def op(a, b, kind, **options):
    result = real(a, b, kind, **options)
    calls.append([f"O {NAMES[kind]}", "A", *lines(a), "B", *lines(b), "R", *lines(result)])
    return result


pathops.op = op
import unicodedata

import build as B

if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for style in B.WEIGHTS:
        calls.clear()
        p = B.weight(style)
        gs, _ = B.glyph_set(p)
        advance = {n: v[0].bounds[2] + v[2] for n, v in gs.items()}
        for n in gs:
            if n.startswith("uni"):
                dec = unicodedata.normalize("NFD", chr(int(n[3:7], 16)))
                base = {"i": "dotlessi", "j": "dotlessj"}.get(dec[0], dec[0]) + n[7:]
                advance[n] = advance[base] + (0.9 * B.G.ds(p) if dec[0] in "dl" and dec[1] == "\u030c" else 0)
        with open(os.path.join(sys.argv[1], style + ".glyphs"), "w", newline="\n") as f:
            for n, (path, l, r, uni, _) in gs.items():
                print("\n".join([f"G {n} {l:.6f} {r:.6f} {round(advance[n])} {','.join(f'{u:04X}' for u in uni) or '-'}", *lines(path)]), file=f)
        with open(os.path.join(sys.argv[1], style + ".simple"), "w", newline="\n") as f:
            for n, (path, l, r, uni, _) in gs.items():
                clean = pathops.Path(path)
                clean.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
                print("\n".join([f"G {n} {l:.6f} {r:.6f} {round(advance[n])} {','.join(f'{u:04X}' for u in uni) or '-'}", *lines(clean)]), file=f)
        with open(os.path.join(sys.argv[1], style + ".ops"), "w", newline="\n") as f:
            for c in calls:
                print("\n".join(c), file=f)
        print(style, len(gs), "signs,", len(calls), "operations")
