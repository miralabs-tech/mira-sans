"""Holds outlines against the reference: python compare/outlines.py <reference> <other> [limit]   (.glyphs or .ops files of dump.py)

Two outlines are the same shape when no point of one is farther than the limit (0.5 unit) from the other, whatever
their starting points and cuts. Prints every sign that differs, then the worst distance. Exit 1 when one differs."""
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

STEP = 6.0


def read(path):
    """key -> (header, chords): each outline as short chords x0 y0 x1 y1"""
    out, key, head, chords, cur, start, n, part = {}, None, None, [], None, None, 0, ""

    def flush():
        if key is not None:
            out[key] = (head, np.array(chords, float).reshape(-1, 4))

    def walk(f, length):
        k = max(1, math.ceil(length / STEP))
        pts = [f(i / k) for i in range(k + 1)]
        chords.extend((*a, *b) for a, b in zip(pts, pts[1:]))

    with open(path) as lines:
        for line in lines:
            w = line.split()
            if w[0] == "G":
                flush()
                key, head, chords = w[1], w[2:], []
            elif w[0] == "O":
                flush()
                n += 1
                key, head, chords, part = f"{n} {w[1]}", w[1:], [], ""
            elif w[0] in "ABR" and len(w) == 1:
                part = w[0]
            elif part in ("A", "B"):
                continue
            elif w[0] == "M":
                cur = start = (float(w[1]), float(w[2]))
            elif w[0] == "Z":
                if math.dist(cur, start) > 1e-6:
                    a, b = cur, start
                    walk(lambda t: (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), math.dist(a, b))
            else:
                v = list(map(float, w[1:]))
                q = [cur, *zip(v[::2], v[1::2])]
                if w[0] == "L":
                    walk(lambda t: tuple((1 - t) * a + t * b for a, b in zip(*q)), math.dist(*q))
                else:
                    walk(lambda t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(*q)), sum(math.dist(a, b) for a, b in zip(q, q[1:])))
                cur = q[-1]
    flush()
    return out


def far(a, b):
    """Largest distance from the ends and middles of the chords of a to the chords of b."""
    p = np.concatenate([a[:, :2], (a[:, :2] + a[:, 2:]) / 2])
    d = b[:, 2:] - b[:, :2]
    size = np.maximum((d * d).sum(1), 1e-12)
    v = p[:, None, :] - b[None, :, :2]
    t = np.clip((v * d).sum(-1) / size, 0, 1)
    e = v - t[..., None] * d
    return math.sqrt(float((e * e).sum(-1).min(1).max()))


def distance(pair):
    a, b = pair
    if not len(a) or not len(b):
        return 0.0 if len(a) == len(b) else math.inf
    return max(far(a, b), far(b, a))


if __name__ == "__main__":
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    ref, other = read(sys.argv[1]), read(sys.argv[2])
    shared = [k for k in ref if k in other]
    with ProcessPoolExecutor(8) as pool:
        far_by = dict(zip(shared, pool.map(distance, ((ref[k][1], other[k][1]) for k in shared), chunksize=16)))
    bad = 0
    for key, (head, _) in ref.items():
        if key not in other:
            bad += 1
            print(key, "missing")
            continue
        theirs = other[key][0]
        same = len(head) == len(theirs) and all(x == y or i < 3 and abs(float(x) - float(y)) <= 0.01 for i, (x, y) in enumerate(zip(head, theirs)))
        if far_by[key] > limit or not same:
            bad += 1
            print(key, f"off by {far_by[key]:.3f}", "" if same else f"header {' '.join(head)} instead of {' '.join(theirs)}")
    extra = [k for k in other if k not in ref]
    top = max(far_by, key=far_by.get, default="-")
    print(len(ref), "outlines,", bad, "different,", len(extra), "extra, worst", top, f"{far_by.get(top, 0):.3f}")
    sys.exit(bool(bad or extra))
