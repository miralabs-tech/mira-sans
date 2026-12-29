"""Holds a font against the reference, table by table, by content: python compare/fonts.py <reference.ttf> <other.ttf>

GPOS and GSUB are held by effect: the same adjustment for every pair of glyphs, the same substitutions for every feature.
Ignored: head.created, head.modified and head.checkSumAdjustment. loca only follows glyf and is not read."""
import io
import sys

from fontTools.misc.xmlWriter import XMLWriter
from fontTools.ttLib import TTFont

SHOWN = 12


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
    return {"name": {f"{r.platformID},{r.platEncID},{r.langID:#x} id {r.nameID}": r.toUnicode() for r in font["name"].names}}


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
    if len(sys.argv) != 3:
        sys.exit("usage: python compare/fonts.py <reference.ttf> <other.ttf>")
    one, two = content(sys.argv[1]), content(sys.argv[2])
    bad = [k for k in dict.fromkeys([*one, *two]) if one.get(k) != two.get(k)]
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
