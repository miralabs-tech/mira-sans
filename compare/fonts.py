"""Holds a font against the reference, table by table, by content: python compare/fonts.py <reference.ttf> <other.ttf> [--shapes <units>]

GPOS and GSUB are held by effect: the same adjustment for every pair of glyphs, the same substitutions for every feature.
Ignored: head.created, head.modified and head.checkSumAdjustment; the copyright, which names the repository. loca only follows glyf and is not read.
With --shapes, two outlines are equal when no point of one is farther than that from the other: where they start and how
they are cut no longer count, nor do maxp and the boxes that follow from it."""
import io
import os
import sys

from fontTools.misc.xmlWriter import XMLWriter
from fontTools.ttLib import TTFont

SHOWN = 12
# With --shapes: the programs of the hinter, where the finisher of main writes the moves that put its operators back on their
# axis at small sizes, a fix the prototype does not have.
FINISHED = ("fpgm", "prep")
FOLLOW_POINTS = {"maxp": ("maxPoints", "maxCompositePoints", "maxSizeOfInstructions", "maxTwilightPoints", "maxStorage", "maxStackElements")}


def rings(font, name):
    """Each ring as its list of (x, y, on), started at its lowest leftmost point."""
    points, ends, flags = font["glyf"][name].getCoordinates(font["glyf"])
    out, start = [], 0
    for end in ends:
        ring = [(x, y, f & 1) for (x, y), f in zip(points[start:end + 1], flags[start:end + 1])]
        first = ring.index(min(p for p in ring if p[2]))
        out.append(tuple(ring[first:] + ring[:first]))
        start = end + 1
    return sorted(out)


def chords(ring):
    """Quadratic ring as short chords x0 y0 x1 y1, the form outlines.distance reads."""
    import numpy as np

    full = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        full.append(a)
        if not a[2] and not b[2]:
            full.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 1))
    pts, n, i = [], len(full), 0
    while i < n:
        a, b = full[i], full[(i + 1) % n]
        if b[2]:
            k = max(1, round(np.hypot(b[0] - a[0], b[1] - a[1]) / 6))
            pts += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
            i += 1
        else:
            c = full[(i + 2) % n]
            pts += [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1]) for t in (j / 12 for j in range(12))]
            i += 2
    return np.array([(*p, *q) for p, q in zip(pts, pts[1:] + pts[:1])], float)


def shapes(one, two, limit):
    """Names of the signs farther than the limit, and a line that sums up the rest."""
    import numpy as np

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from outlines import distance

    far, same, worst = [], 0, ("-", 0.0)
    for name in one.getGlyphOrder():
        a, b = rings(one, name) if one["glyf"][name].numberOfContours else [], rings(two, name) if two["glyf"][name].numberOfContours else []
        if a == b:
            same += 1
            continue
        d = distance(tuple(np.concatenate([chords(list(r)) for r in x]) if x else np.zeros((0, 4)) for x in (a, b)))
        worst = max(worst, (name, d), key=lambda x: x[1])
        if d > limit or len(a) != len(b):
            far.append(f"{name}: {len(a)} / {len(b)} rings, off by {d:.2f}")
    return far, f"{same} signs have the very same points, {len(one.getGlyphOrder()) - same - len(far)} the same shape within {limit} unit, worst {worst[0]} {worst[1]:.2f}"


def xml(font, tag):
    out = io.BytesIO()
    writer = XMLWriter(out)
    font[tag].toXML(writer, font)
    lines = out.getvalue().decode("utf-8").splitlines()
    if tag == "head":
        lines = [l for l in lines if not l.strip().startswith(("<created", "<modified", "<checkSumAdjustment"))]
    return {tag: lines}


def glyf(font):
    table, out = font["glyf"], {}
    for name in font.getGlyphOrder():
        g = table[name]
        g.expand(table)
        writer_out = io.BytesIO()
        if g.numberOfContours:
            g.toXML(XMLWriter(writer_out), font)
        box = tuple(getattr(g, k, 0) for k in ("xMin", "yMin", "xMax", "yMax")) if g.numberOfContours else ()
        out[f"glyf {name}"] = [f"contours {g.numberOfContours} box {box}", *writer_out.getvalue().decode("utf-8").splitlines()]
    return out


def cmap(font):
    out = {}
    for t in font["cmap"].tables:
        out[f"cmap {t.platformID},{t.platEncID} format {t.format} language {getattr(t, 'language', None)}"] = {f"{c:04X}": n for c, n in getattr(t, "cmap", {}).items()}
    return out


def name(font):
    return {"name": {f"{r.platformID},{r.platEncID},{r.langID:#x} id {r.nameID}": r.toUnicode() for r in font["name"].names if r.nameID}}


def value(record):
    if record is None:
        return (0, 0, 0, 0)
    return tuple(getattr(record, k, 0) or 0 for k in ("XPlacement", "YPlacement", "XAdvance", "YAdvance"))


def subtables(lookup):
    for sub in lookup.SubTable:
        if lookup.LookupType in (7, 9) and hasattr(sub, "ExtSubTable"):
            yield sub.ExtensionLookupType, sub.ExtSubTable
        else:
            yield lookup.LookupType, sub


def pair_lookup(font, lookup):
    """(first, second) -> values of both glyphs: the first subtable that matches a pair wins."""
    out, order = {}, font.getGlyphOrder()
    for kind, sub in subtables(lookup):
        if kind != 2:
            raise ValueError(f"GPOS lookup type {kind} is not compared")
        if sub.Format == 1:
            for first, pairs in zip(sub.Coverage.glyphs, sub.PairSet):
                for r in pairs.PairValueRecord:
                    out.setdefault((first, r.SecondGlyph), value(r.Value1) + value(getattr(r, "Value2", None)))
        else:
            one, two = sub.ClassDef1.classDefs, sub.ClassDef2.classDefs
            for first in sub.Coverage.glyphs:
                row = sub.Class1Record[one.get(first, 0)].Class2Record
                for second in order:
                    r = row[two.get(second, 0)]
                    out.setdefault((first, second), value(getattr(r, "Value1", None)) + value(getattr(r, "Value2", None)))
    return out


def single_lookup(lookup):
    out = {}
    for kind, sub in subtables(lookup):
        if kind != 1:
            raise ValueError(f"GSUB lookup type {kind} is not compared")
        for a, b in sub.mapping.items():
            out.setdefault(a, b)
    return out


def layout(font, tag):
    table = font[tag].table
    features, lookups = table.FeatureList.FeatureRecord, table.LookupList.Lookup
    out = {}
    for script in table.ScriptList.ScriptRecord:
        systems = [("dflt", script.Script.DefaultLangSys)] + [(r.LangSysTag, r.LangSys) for r in script.Script.LangSysRecord]
        for language, system in systems:
            if system is None:
                continue
            where = f"{tag} {script.ScriptTag}/{language}"
            out[f"{where} features"] = [f"required {system.ReqFeatureIndex}"] + sorted(features[i].FeatureTag for i in system.FeatureIndex)
            for i in system.FeatureIndex:
                record = features[i]
                params = record.Feature.FeatureParams
                if params is not None:
                    named = {k: v for k, v in vars(params).items() if k.endswith("NameID")}
                    out[f"{where} {record.FeatureTag} params"] = {k: font["name"].getDebugName(v) if v else v for k, v in named.items()}
                effect = {}
                for index in sorted(record.Feature.LookupListIndex):
                    lookup = lookups[index]
                    if tag == "GPOS":
                        for pair, v in pair_lookup(font, lookup).items():
                            effect[pair] = tuple(a + b for a, b in zip(effect.get(pair, (0,) * 8), v))
                    else:
                        step = single_lookup(lookup)
                        for g in font.getGlyphOrder():
                            now = effect.get(g, g)
                            if now in step:
                                effect[g] = step[now]
                if tag == "GPOS":
                    effect = {f"{a} {b}": v for (a, b), v in effect.items() if any(v)}
                out[f"{where} {record.FeatureTag} effect"] = effect
    return out


def content(path):
    font = TTFont(path)
    out = {"tables": sorted(t for t in font.keys() if t != "GlyphOrder"), "glyph order": font.getGlyphOrder()}
    for tag in out["tables"]:
        if tag == "loca":
            continue
        if tag in ("GPOS", "GSUB"):
            out.update(layout(font, tag))
        elif tag == "glyf":
            out.update(glyf(font))
        elif tag == "cmap":
            out.update(cmap(font))
        elif tag == "name":
            out.update(name(font))
        else:
            out.update(xml(font, tag))
    return out


def differences(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return [f"{k}: {a.get(k, 'absent')} / {b.get(k, 'absent')}" for k in sorted(set(a) | set(b), key=str) if a.get(k) != b.get(k)]
    if isinstance(a, list) and isinstance(b, list):
        out = [f"item {i}: {x} / {y}" for i, (x, y) in enumerate(zip(a, b)) if x != y]
        if len(a) != len(b):
            out.append(f"length: {len(a)} / {len(b)}")
        return out
    return [f"{a} / {b}"]


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5) or len(sys.argv) == 5 and sys.argv[3] != "--shapes":
        sys.exit("usage: python compare/fonts.py <reference.ttf> <other.ttf> [--shapes <units>]")
    one, two = content(sys.argv[1]), content(sys.argv[2])
    bad = [k for k in dict.fromkeys([*one, *two]) if one.get(k) != two.get(k)]
    if len(sys.argv) == 5:
        far, summary = shapes(TTFont(sys.argv[1]), TTFont(sys.argv[2]), float(sys.argv[4]))
        for line in far:
            print("SHAPE", line)
        print(summary)
        follows = lambda k: k.startswith("glyf ") or k in FOLLOW_POINTS and all(any(f in l for f in FOLLOW_POINTS[k]) for l in differences(one[k], two[k]))
        bad = [k for k in bad if not follows(k) and k not in FINISHED] + far
    for key in bad[:40]:
        found = differences(one.get(key, "absent"), two.get(key, "absent"))
        print(f"DIFFERS {key} ({len(found)})")
        for line in found[:SHOWN]:
            print("   ", line)
    if len(bad) > 40:
        print(f"... and {len(bad) - 40} more: {', '.join(bad[40:])}")
    pairs = sum(len(v) for k, v in one.items() if k.startswith("GPOS latn") and k.endswith("effect"))
    print(f"{len(bad)} differences" if bad else f"same content: {len(one['glyph order'])} glyphs, {len(one['tables'])} tables, {pairs} adjusted pairs")
    sys.exit(1 if bad else 0)
