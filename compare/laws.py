"""Holds the results of generator/ops.lur against their own inputs, without Skia:
python compare/laws.py <inputs.glyphs> <results.simple>   python compare/laws.py --pairs <in.ops> <out.ops>   python compare/laws.py --areas <out.ops>

Every ring is closed and has no side shorter than 0.02 unit; just right of the middle of every side the winding is -1 and just
left of it 0, so that no side lies on another and the directions are right; points all around the sides of the operands are in
the result exactly when the operation says so; and area(union) = area(A) + area(B) - area(intersection), within 0.5.
--pairs writes, for every pair of an .ops file, its union, difference and intersection, then each operand alone: opscheck
runs them and --areas checks them.
Exit 1 when a law is broken."""
import math
import sys

import numpy as np

T = np.linspace(0, 1, 257)[:, None]
BASE = np.hstack([(1 - T) ** 3, 3 * (1 - T) ** 2 * T, 3 * (1 - T) * T * T, T ** 3])
RULES = {"union": lambda a, b: a | b, "difference": lambda a, b: a & ~b, "intersection": lambda a, b: a & b}


def read(path):
    """[(key, {part: rings})], a ring being a list of sides, a side its 2 or 4 points"""
    out, part = [], ""
    for line in open(path):
        w = line.split()
        if w[0] in "GO":
            out.append((f"{len(out) + 1} {w[1]}", {"R": []}))
            part = "R"
        elif len(w) == 1 and w[0] in "ABR":
            part = w[0]
            out[-1][1][part] = []
        elif w[0] == "M":
            cur = (float(w[1]), float(w[2]))
            out[-1][1][part].append([])
        elif w[0] != "Z":
            v = list(map(float, w[1:]))
            side = [cur, *zip(v[::2], v[1::2])]
            out[-1][1][part][-1].append(side)
            cur = side[-1]
    return out


def chords(rings):
    out = []
    for r in rings:
        for s in r:
            p = BASE @ np.array(s) if len(s) == 4 else np.array(s)
            out.append(np.hstack([p[:-1], p[1:]]))
        if r and r[-1][-1] != r[0][0]:
            out.append(np.array([[*r[-1][-1], *r[0][0]]]))
    return np.vstack(out) if out else np.zeros((0, 4))


def winding(c, p):
    x, y = p[:, :1], p[:, 1:]
    up, down = (c[:, 1] <= y) & (c[:, 3] > y), (c[:, 1] > y) & (c[:, 3] <= y)
    left = (c[:, 2] - c[:, 0]) * (y - c[:, 1]) - (x - c[:, 0]) * (c[:, 3] - c[:, 1])
    return (up & (left > 0)).sum(1) - (down & (left < 0)).sum(1)


def beside(rings, gap):
    """points left then right of the middles of the sides"""
    out = []
    for r in rings:
        for s in r:
            q = np.array(s)
            m = q.mean(0) if len(s) == 2 else np.array([1, 3, 3, 1]) @ q / 8
            d = q[1] - q[0] if len(s) == 2 else q[3] + q[2] - q[1] - q[0]
            out.append((m, np.array([-d[1], d[0]]) / max(math.hypot(*d), 1e-12)))
    if not out:
        return np.zeros((0, 2)), np.zeros((0, 2))
    m, n = np.array([v[0] for v in out]), np.array([v[1] for v in out])
    return m + gap * n, m - gap * n


def away(c, p, gap):
    d = c[:, 2:] - c[:, :2]
    v = p[:, None] - c[None, :, :2]
    t = np.clip((v * d).sum(-1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    e = v - t[..., None] * d
    return (e * e).sum(-1).min(1) > gap * gap if len(c) else np.ones(len(p), bool)


def area(rings):
    """Exact, cubics included; positive when clockwise."""
    total = 0.0
    for r in rings:
        for s in r:
            a, b, c, d = s if len(s) == 4 else (s[0], s[0], s[1], s[1])
            cross = lambda p, q: p[0] * q[1] - q[0] * p[1]
            total -= (cross(a, d) / 2 if len(s) == 2 else (6 * cross(a, b) + 3 * cross(a, c) + cross(a, d) + 3 * cross(b, c) + 3 * cross(b, d) + 6 * cross(c, d)) / 20)
    return total


def check(key, parts, rule):
    bad = []
    r = chords(parts["R"])
    for ring in parts["R"]:
        if ring[-1][-1] != ring[0][0]:
            bad.append("open ring")
        short = min(math.dist(s[0], s[-1]) for s in ring)
        if short < 0.02 - 2e-6:
            bad.append(f"side of {short:.4f}")
    left, right = beside(parts["R"], 0.004)
    for name, p, want in (("left", left, 0), ("right", right, -1)):
        got = winding(r, p)
        for i in np.nonzero(got != want)[0]:
            bad.append(f"winding {got[i]} on the {name} of ({p[i][0]:.3f}, {p[i][1]:.3f})")
    owners = [chords(parts[k]) for k in "AB" if k in parts]
    every = np.vstack(owners)
    p = np.vstack([v for k in "AB" if k in parts for gap in (0.05, 1, 10) for v in beside(parts[k], gap)])
    p = p[away(every, p, 0.03)]
    told = rule(*[winding(c, p) != 0 for c in owners])
    for i in np.nonzero((winding(r, p) != 0) != told)[0]:
        bad.append(f"({p[i][0]:.3f}, {p[i][1]:.3f}) is on the wrong side")
    return bad, len(p), area(parts["R"])


def pairs(source, target):
    with open(target, "w", newline="\n") as f:
        for block in open(source).read().split("\nO "):
            a, b = block.split("\nA\n", 1)[1].split("\nR", 1)[0].split("\nB\n", 1)
            for name in RULES:
                f.write(f"O {name}\nA\n{a}\nB\n{b}\nR\n")
            for alone in (a, b):
                f.write(f"O union\nA\n{alone}\nB\nR\n")


def main(argv):
    if argv[0] == "--pairs":
        pairs(*argv[1:])
        return 0
    laws = argv[0] == "--areas"
    found = read(argv[-1])
    inputs = read(argv[0]) if len(argv) == 2 and not laws else None
    bad = points = 0
    sizes, worst = [], 0.0
    for i, (key, parts) in enumerate(found):
        if inputs:
            parts["A"] = inputs[i][1]["R"]
        wrong, n, size = check(key, parts, (lambda a: a) if inputs else RULES[key.split()[1]])
        points += n
        sizes.append(size)
        if laws and i % 5 == 4:
            union, _, both, a, b = sizes[-5:]
            off = abs(union - a - b + both)
            worst = max(worst, off)
            if off > 0.5:
                wrong.append(f"the areas of the pair are off by {off:.3f}")
        for w in wrong:
            print(key, w)
        bad += bool(wrong)
    print(len(found), "outlines,", bad, "break a law,", points, "points" + (f", areas within {worst:.4f}" if laws else ""))
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
