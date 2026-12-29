"""Measures the Python prototype against the LurLang generator: python compare/bench.py <checkout of main, built>.

Prints the tables of generator/BENCH.md on main: time, files, exactness of the curves, shape of the code.
Exactness: how far the curves of a finished file stand from the outline its generator drew, before the rounding to the
grid and the quadratics of TrueType. Both outlines are sampled; the distance is the one to the nearest point.
"""
import glob, os, re, statistics, subprocess, sys, tempfile, time

import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS = ["Light", "Regular", "Medium", "SemiBold", "Bold"]
EXE = ".exe" if os.name == "nt" else ""


def drawn(text):
    """The outlines of a .glyphs dump, by name, each a list of sides given by their points."""
    out, sides, at, start = {}, None, None, None
    for row in text.splitlines():
        words = row.split()
        if words[0] == "G":
            sides = out[words[1]] = []
            continue
        points = np.array(words[1:], float).reshape(-1, 2)
        if words[0] == "M":
            at = start = points[0]
        elif words[0] == "Z":
            sides.append(np.array([at, start]))
        else:
            sides.append(np.vstack([at, points]))
            at = points[-1]
    return out


def finished(font, name):
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[name].draw(pen)
    sides, at, start = [], None, None
    for op, args in pen.value:
        points = [np.array(p, float) for p in args if p is not None]
        if op == "moveTo":
            at = start = points[0]
        elif op == "lineTo":
            sides.append(np.array([at, points[0]]))
            at = points[0]
        elif op == "qCurveTo":
            for i, control in enumerate(points[:-1]):
                end = points[-1] if i == len(points) - 2 else (control + points[i + 1]) / 2
                sides.append(np.array([at, control, end]))
                at = end
        elif op == "closePath":
            sides.append(np.array([at, start]))
    return sides


def sampled(sides, step):
    out = []
    for s in sides:
        n = max(2, int(np.linalg.norm(np.diff(s, axis=0), axis=1).sum() / step))
        t = np.linspace(0, 1, n)[:, None]
        level = [np.repeat(p[None], n, 0) for p in s]
        while len(level) > 1:
            level = [a * (1 - t) + b * t for a, b in zip(level, level[1:])]
        out.append(level[0])
    return np.vstack(out)


def curved(sides):
    return [s for s in sides if len(s) > 2]


def exactness(dumps, files):
    worst, all_points = {}, []
    for w in WEIGHTS:
        outline = drawn(dumps[w])
        font = TTFont(files[w])
        order = font.getGlyphOrder()
        for name, sides in outline.items():
            arcs = curved(finished(font, name)) if name in order else []
            if not arcs:
                continue
            left = min(p[0] for s in sides for p in s)
            offset = np.array([font["hmtx"][name][1] - left, 0.0])
            tree = cKDTree(sampled([s + offset for s in sides], 0.1))
            far, _ = tree.query(sampled(arcs, 2.0))
            all_points.append(far)
            worst[w, name] = far.max()
    far = np.concatenate(all_points)
    top = sorted(worst.items(), key=lambda kv: -kv[1])[:4]
    return far.mean(), np.percentile(far, 99), top


def timed(command, cwd, runs):
    spent = []
    for _ in range(runs + 1):
        start = time.perf_counter()
        subprocess.run(command, cwd=cwd, check=True, stdout=subprocess.DEVNULL)
        spent.append(time.perf_counter() - start)
    return statistics.median(spent[1:])


def shape(paths, function):
    lines = [line.rstrip("\n") for p in paths for line in open(p, encoding="utf-8")]
    lengths = []
    for p in paths:
        rows = open(p, encoding="utf-8").read().split("\n")
        for i, row in enumerate(rows):
            m = re.match(function, row)
            if not m:
                continue
            indent, n = len(m.group(1)), 1
            for later in rows[i + 1:]:
                if later.strip() and len(later) - len(later.lstrip()) <= indent:
                    break
                n += 1 if later.strip() else 0
            lengths.append(n)
    return len(paths), len(lines), sum(len(line) > 120 for line in lines), max(lengths), max(len(line) for line in lines)


def main(checkout):
    build, finish = os.path.join(checkout, "build", "mirasans" + EXE), os.path.join(checkout, "finisher", "build", "finish" + EXE)
    python = [sys.executable, os.path.join(HERE, "sources", "build.py")]
    with tempfile.TemporaryDirectory() as work:
        lur = [build, "--finish", finish]
        subprocess.run(lur, cwd=work, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(python, check=True, stdout=subprocess.DEVNULL)
        print("time, five weights finished: Python %.2f s, LurLang %.2f s" % (timed(python, HERE, 7), timed(lur, work, 7)))
        print("time, one weight:            Python %.2f s, LurLang %.2f s" % (timed(python + ["--weights", "Regular"], HERE, 7), timed(lur + ["--weights", "Regular"], work, 7)))

        families = {"Python": {w: os.path.join(HERE, "fonts", f"MiraSans-{w}.ttf") for w in WEIGHTS},
                    "LurLang": {w: glob.glob(os.path.join(work, "fonts", "**", f"MiraSans-{w}.ttf"), recursive=True)[0] for w in WEIGHTS}}
        reference = os.path.join(work, "reference")
        subprocess.run([sys.executable, os.path.join(HERE, "compare", "dump.py"), reference], check=True, stdout=subprocess.DEVNULL)
        dumps = {"Python": {w: open(os.path.join(reference, f"{w}.glyphs"), encoding="utf-8").read() for w in WEIGHTS},
                 "LurLang": {w: subprocess.run([os.path.join(checkout, "build", "draw" + EXE), w], check=True, capture_output=True).stdout.decode() for w in WEIGHTS}}
        for name, files in families.items():
            fonts = [TTFont(f) for f in files.values()]
            points = sum(len(f["glyf"][g].coordinates) for f in fonts for g in f.getGlyphOrder() if f["glyf"][g].numberOfContours > 0)
            ttf, woff2 = (sum(os.path.getsize(f[:-3] + e) for f in files.values()) / 1000 for e in ("ttf", "woff2"))
            mean, high, top = exactness(dumps[name], files)
            print(f"{name}: {points} points, {ttf:.0f} kB of ttf, {woff2:.1f} kB of woff2; from the drawn curve: mean {mean:.3f}, 99 % under {high:.3f}, worst "
                  + ", ".join(f"{far:.2f} ({n} {w})" for (w, n), far in top))

    print("code, without the tables of OpenType constants: files, lines, lines over 120 columns, longest function, longest line")
    print("  Python ", shape([os.path.join(HERE, "sources", f) for f in ("build.py", "glyphs.py", "geo.py")], r"( *)def "))
    print("  LurLang", shape([p for p in glob.glob(os.path.join(checkout, "generator", "**", "*.lur"), recursive=True) if not p.endswith("data.lur")], r"( *)(?:export |private )*function "))


if __name__ == "__main__":
    main(sys.argv[1])
