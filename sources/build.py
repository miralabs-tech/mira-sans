"""Builds the family: python sources/build.py  ->  fonts/MiraSans-*.ttf and .woff2

A variant of one's own, with its choices as the default shapes, goes to variants/:
    python sources/build.py --name "Mira Sans Web" --a round --zero slashed --weights Regular,Bold
"""
import argparse
import importlib.util
import os
import re
import unicodedata
from concurrent.futures import ProcessPoolExecutor

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

import glyphs as G
from geo import add, flipx, flipy, move, poly, rect, sub, tr, turn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMILY = "Mira Sans"
WEIGHTS = {  # stem, stem side bearing, counter of the n
    "Light": (300, 58, 90, 340),
    "Regular": (400, 85, 85, 324),
    "Medium": (500, 98, 81, 304),
    "SemiBold": (600, 112, 76, 280),  # the logo's own: stem 1, counter 2.5
    "Bold": (700, 136, 67, 268),
}
CHOICES = {"a": ("double", "round"), "zero": ("open", "slashed")}
OFL = "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org"


def weight(style):
    _, s, sb, cnt = WEIGHTS[style]
    return G.P(s, sb, 1.0 if s < 120 else 0.9, cnt=cnt)


def load(path):
    spec = importlib.util.spec_from_file_location("extra", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def glyph_set(p, pick=None, extra=None):
    """name -> (path, left bearing, right bearing, unicodes)"""
    pick = {k: v[0] for k, v in CHOICES.items()} | (pick or {})
    S = p.sb
    R, V, T, O = S * 0.60, S * 0.17, S * 0.34, S * 0.40
    CS, CR = S * 1.08, S * 0.80
    out = {}

    def put(name, path, l, r, *uni):
        x0 = path.bounds[0]
        out[name] = [move(path, l - x0), l, r, list(uni)]
        out[name].append(l - x0)

    low = dict(a=(R, S), b=(S, R), c=(R, O), d=(R, S), e=(R, O * 1.05), f=(T, V * 0.6), g=(R, S), h=(S, S), i=(S, S), j=(V, S), k=(S, S * 0.86), l=(S, O * 0.8), m=(S, S), n=(S, S), o=(R, R),
               p=(S, R), q=(R, S), r=(S, V * 0.8), s=(O, O), t=(T, O * 0.8), u=(S, S), v=(S * 0.88, S * 0.88), w=(S, S), x=(S * 0.86, S * 0.86), y=(S, S), z=(O, O))
    for c, (l, r) in low.items():
        put(c, getattr(G, "g_" + c)(p), l, r, ord(c))
    two = [G.g_a, G.g_a1] if pick["a"] == "double" else [G.g_a1, G.g_a]
    put("a", two[0](p), R, S, ord("a"))
    put("a.ss01", two[1](p), R, S)
    put("dotlessi", G.g_i0(p), S, S, 0x131)
    put("dotlessj", G.g_j0(p), V, S, 0x237)
    for n, (path, l, r, uni) in (load(extra).extra(p) if extra else {}).items():
        put(n, path, l, r, *uni)
    cap = dict(A=(CS, CS), B=(CS, R), C=(CR, O), D=(CS, CR), E=(CS, O), F=(CS, V), G=(CR, S * 0.92), H=(CS, CS), I=(CS, CS), J=(O, CS), K=(CS, S * 0.90), L=(CS, V), M=(CS, CS), N=(CS, CS), O=(CR, CR),
               P=(CS, O), Q=(CR, CR), R=(CS, S * 0.92), S=(O * 1.1, O * 1.1), T=(T * 0.8, T * 0.8), U=(CS, CS), V=(S * 0.92, S * 0.92), W=(CS, CS), X=(S * 0.92, S * 0.92), Y=(S * 0.92, S * 0.92), Z=(O, O))
    for c, (l, r) in cap.items():
        put(c, getattr(G, "g_" + c)(p), l, r, ord(c))

    adv = round(G.WF(p) + 2 * R * 1.06)
    fig = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    for i, n in enumerate(fig):
        g = getattr(G, f"f_{i}")(p)
        x0, _, x1, _ = g.bounds
        l = (adv - (x1 - x0)) / 2 + (-0.10 * p.s - 6 if i == 1 else 0)
        put(n, g, l, adv - (x1 - x0) - l, 48 + i)
    two = [G.f_0, G.f_0s] if pick["zero"] == "open" else [G.f_0s, G.f_0]
    for n, f, u in (("zero", two[0], (48,)), ("zero.alt", two[1], ())):
        g = f(p)
        put(n, g, (adv - g.bounds[2]) / 2, (adv - g.bounds[2]) / 2, *u)

    more = [
        ("germandbls", G.g_germandbls, S, R, 0xDF), ("ae", G.g_ae, R, O, 0xE6), ("oe", G.g_oe, R, O, 0x153), ("oslash", G.g_oslash, R * 0.8, R * 0.8, 0xF8),
        ("dcroat", G.g_dcroat, R, S * 0.5, 0x111), ("eth", G.g_eth, R, R, 0xF0), ("thorn", G.g_thorn, S, R, 0xFE), ("lslash", G.g_lslash, V, V, 0x142),
        ("AE", G.g_AE, CS, O, 0xC6), ("OE", G.g_OE, CR, O, 0x152), ("Oslash", G.g_Oslash, CR * 0.8, CR * 0.8, 0xD8), ("Eth", G.g_Eth, V, CR, 0xD0), ("Dcroat", G.g_Eth, V, CR, 0x110), ("Thorn", G.g_Thorn, CS, O, 0xDE), ("Lslash", G.g_Lslash, V, V, 0x141),
        ("question", G.g_question, O, O, 0x3F), ("exclam", G.g_exclam, S, S, 0x21), ("parenleft", G.paren, S * 0.8, O * 0.6, 0x28), ("bracketleft", G.bracket, S, O * 0.6, 0x5B), ("braceleft", G.brace, O * 0.7, O * 0.6, 0x7B),
        ("plus", G.g_plus, S * 0.75, S * 0.75, 0x2B), ("equal", G.g_equal, S * 0.75, S * 0.75, 0x3D), ("multiply", G.g_mult, S, S, 0xD7), ("divide", G.g_divide, S * 0.75, S * 0.75, 0xF7), ("less", G.g_less, S * 0.75, S * 0.75, 0x3C),
        ("asciitilde", G.g_tilde, S * 0.75, S * 0.75, 0x7E), ("asciicircum", G.g_circum, O, O, 0x5E), ("asterisk", G.g_aster, O, O, 0x2A), ("numbersign", G.g_hash, O, O, 0x23), ("percent", G.g_percent, R, R, 0x25),
        ("ampersand", G.g_amp, R, V, 0x26), ("at", G.g_at, R, R, 0x40), ("dollar", G.g_dollar, O * 1.1, O * 1.1, 0x24), ("Euro", G.g_euro, T, O, 0x20AC), ("sterling", G.g_sterling, O, O, 0xA3), ("yen", G.g_yen, V, V, 0xA5),
        ("section", G.g_section, O, O, 0xA7), ("paragraph", G.g_para, O, S, 0xB6), ("trademark", G.g_tm, O, O, 0x2122), ("arrowright", G.g_arrow, S, S, 0x2192), ("checkmark", G.g_check, O, O, 0x2713),
        ("guilsinglleft", G.g_guil, O, O * 0.8, 0x2039),
    ]
    for n, f, l, r, u in more:
        put(n, f(p), l, r, u)
    put("guillemotleft", G.g_guil(p, 2), O, O * 0.8, 0xAB)
    for a, b, u in (("parenleft", "parenright", 0x29), ("bracketleft", "bracketright", 0x5D), ("braceleft", "braceright", 0x7D), ("less", "greater", 0x3E), ("guilsinglleft", "guilsinglright", 0x203A), ("guillemotleft", "guillemotright", 0xBB), ("arrowright", "arrowleft", 0x2190)):
        put(b, flipx(out[a][0], 0), out[a][2], out[a][1], u)
    ar = G.g_arrow(p)
    cx, cy = (ar.bounds[0] + ar.bounds[2]) / 2, G.MATH
    up = tr(ar, a=0, b=1, c=-1, d=0, e=cx + cy, f=cy - cx)
    put("arrowup", up, S, S, 0x2191)
    put("arrowdown", flipy(up, 2 * cy), S, S, 0x2193)

    d = G.ds(p)
    PB = S * 0.72
    put("period", G.dot(p), PB, PB, 0x2E)
    put("comma", G.comma(p), PB, PB, 0x2C)
    put("colon", add(G.dot(p), G.dot_top(p)), PB * 1.1, PB * 1.1, 0x3A)
    put("semicolon", add(G.comma(p), G.dot_top(p)), PB * 1.1, PB * 1.1, 0x3B)
    put("periodcentered", G.dot(p, G.MATH - (G.pe(p) + G.SLOPE * d) / 2 - G.BASE * p.s), PB, PB, 0xB7, 0x2219)
    put("ellipsis", add(G.dot(p), G.dot(p, 0, d + 1.55 * PB), G.dot(p, 0, 2 * (d + 1.55 * PB))), PB, PB, 0x2026)
    gq = d + 46
    put("quotesingle", G.apostrophe(p), PB * 0.8, PB * 0.8, 0x27)
    put("quotedbl", add(G.quote(p), G.quote(p, gq)), PB, PB, 0x22)
    put("quoteright", G.apostrophe(p), PB * 0.6, PB * 0.6, 0x2019)
    put("quoteleft", flipx(G.apostrophe(p), 0), PB * 0.6, PB * 0.6, 0x2018)
    put("quotedblright", add(G.qr(p), G.qr(p, gq)), PB * 0.7, PB * 0.7, 0x201D)
    put("quotedblleft", add(G.ql(p), G.ql(p, gq)), PB * 0.7, PB * 0.7, 0x201C)
    put("quotesinglbase", G.low_quote(p), PB * 0.7, PB * 0.7, 0x201A)
    put("quotedblbase", add(G.low_quote(p), G.low_quote(p, gq)), PB * 0.7, PB * 0.7, 0x201E)
    for n, w, u in (("hyphen", 250 + p.s * 0.4, (0x2D, 0x2010, 0x2011, 0xAD)), ("endash", 500, (0x2013,)), ("emdash", 860, (0x2014,))):
        put(n, rect(0, 0.46 * G.X, w, 0.46 * G.X + p.s * 0.92), O * 1.1, O * 1.1, *u)
    put("minus", G.bar(p, G.MATH), S * 0.75, S * 0.75, 0x2212)
    put("underscore", rect(0, -120, 520, -120 + p.s * 0.8), 0, 0, 0x5F)
    put("bar", rect(0, G.D - 20, p.s * 0.86, G.A + 60), S * 1.2, S * 1.2, 0x7C)
    put("brokenbar", add(rect(0, G.D - 20, p.s * 0.86, 0.32 * G.C), rect(0, 0.52 * G.C, p.s * 0.86, G.A + 60)), S * 1.2, S * 1.2, 0xA6)
    sl = G.dg(p, 0, -90, 300, G.A + 30, p.s * 0.92)
    put("slash", sl, V, V, 0x2F, 0x2044)
    put("backslash", flipx(sl, 0), V, V, 0x5C)
    r = 86 + p.s * 0.3
    put("bullet", poly((0, G.MATH - r, r), (2 * r, G.MATH - r, r), (2 * r, G.MATH + r, r), (0, G.MATH + r, r)), S, S, 0x2022)
    put("degree", move(G.mk_ring(p), 0, G.C - G.mk_ring(p).bounds[3] + 14), O, O, 0xB0)
    put("plusminus", add(move(G.g_plus(p), 0, 60), G.bar(p, 40)), S * 0.75, S * 0.75, 0xB1)
    neq = add(G.g_equal(p), G.dg(p, G.mw(p) * 0.28, G.MATH - 225, G.mw(p) * 0.72, G.MATH + 225, p.s * 0.8))
    put("notequal", neq, S * 0.75, S * 0.75, 0x2260)
    le = add(move(G.g_less(p), 0, 62), G.bar(p, 18))
    put("lessequal", le, S * 0.75, S * 0.75, 0x2264)
    put("greaterequal", add(flipx(move(G.g_less(p), 0, 62), G.mw(p)), G.bar(p, 18)), S * 0.75, S * 0.75, 0x2265)
    t = move(G.g_tilde(p), 0, 0)
    put("approxequal", add(move(t, 0, 92), move(t, 0, -92)), S * 0.75, S * 0.75, 0x2248)
    put("exclamdown", turn(G.g_exclam(p), 0, G.X), S, S, 0xA1)
    put("questiondown", turn(G.g_question(p), 0, G.X), O, O, 0xBF)
    put("copyright", G.circled(p, G.g_C, 0.54), R, R, 0xA9)
    put("registered", G.circled(p, G.g_R, 0.54), R, R, 0xAE)
    for n, f, u in (("onesuperior", G.f_1, 0xB9), ("twosuperior", G.f_2, 0xB2), ("threesuperior", G.f_3, 0xB3)):
        g = G.small(p, f, 0.58)
        put(n, move(g, 0, G.C + 20 - g.bounds[3]), O * 0.7, O * 0.7, u)
    for n, f, u in (("ordfeminine", G.g_a, 0xAA), ("ordmasculine", G.g_o, 0xBA)):
        g = G.small(p, f, 0.62, 0, 0.82)
        put(n, move(g, 0, G.C + 10 - g.bounds[3]), O * 0.7, O * 0.7, u)
    for n, a, b, u in (("onehalf", G.f_1, G.f_2, 0xBD), ("onequarter", G.f_1, G.f_4, 0xBC), ("threequarters", G.f_3, G.f_4, 0xBE)):
        put(n, G.frac(p, a, b), O, O, u)
    cw = G.WF(p)
    cg = tr(G.g_c(p), d=1)
    m = (cg.bounds[0] + cg.bounds[2]) / 2
    put("cent", add(cg, rect(m - p.a * 0.92, G.X - 40, m + p.a * 0.92, G.X + 96), rect(m - p.a * 0.92, -96, m + p.a * 0.92, 40)), R, O, 0xA2)
    w = G.Wn(p)
    put("mu", G.cut_foot(p, add(turn(G.g_n(p), w, G.X), rect(0, G.D - 60, p.s, G.X)), 0, p.s, G.D), S, S, 0xB5, 0x3BC)

    marks = {0x301: G.mk_acute, 0x300: G.mk_grave, 0x302: G.mk_circ, 0x30C: G.mk_caron, 0x308: G.mk_dier, 0x307: G.mk_dot, 0x303: G.mk_tilde, 0x30A: G.mk_ring, 0x304: G.mk_macron, 0x306: G.mk_breve, 0x30B: G.mk_hung,
             0x327: G.mk_cedilla, 0x328: G.mk_ogonek, 0x326: G.mk_comma}
    by_uni = {u: n for n, v in out.items() for u in v[3]}
    ranges = list(range(0xC0, 0x180)) + [0x218, 0x219, 0x21A, 0x21B, 0x1E9E, 0x1EF2, 0x1EF3, 0x1E80, 0x1E81, 0x1E82, 0x1E83, 0x1E84, 0x1E85]
    for u in ranges:
        dec = unicodedata.normalize("NFD", chr(u))
        if u in by_uni or len(dec) != 2 or ord(dec[1]) not in marks or ord(dec[0]) not in by_uni:
            continue
        base, mark = dec[0], ord(dec[1])
        if base in "gG" and mark == 0x327 or base in "kKlLnNrR" and mark == 0x327:
            mark = 0x326
        src = {"i": "dotlessi", "j": "dotlessj"}.get(base, base) if mark not in (0x327, 0x328, 0x326) else base
        path, l, r, _, dx = out[src]
        x0, _, x1, _ = path.bounds
        cx = (x0 + x1) / 2
        if base == "j":
            cx = x1 - p.a
        if base in "dtlL" and mark == 0x30C:
            q = G.qr(p)
            gap = {"L": -0.32 * (x1 - x0), "t": -0.10 * (x1 - x0)}.get(base, 0.26 * p.s + 14)
            m2 = move(q, (x0 + p.s if base == "l" else x1) + gap - q.bounds[0], max(24, G.X + 36 - q.bounds[1]) if base == "t" else 24)
            n = f"uni{u:04X}"
            out[n] = [add(path, m2), l, 0.55 * r + (m2.bounds[2] - x1 if m2.bounds[2] > x1 else 0) - max(0, m2.bounds[2] - x1), [u], dx]
            continue
        m = marks[mark](p)
        if mark in (0x327, 0x326):
            y = 0
            if base == "g":
                m, y = move(turn(m, 0, 0), 0, 0), G.X + 40 - 70
        elif mark == 0x328:
            m = G.mk_ogonek(p, base in "aAuUiI")
            cx, y = x1 - (p.a if base in "aAuUiI" else (0.42 if base == "e" else 0.30) * (x1 - x0)), 0
        elif base == "l":
            cx, y = x0 + p.a, G.A + 46
        elif base == "h":
            y = G.A + 40
        else:
            y = (G.C + 52) if base.isupper() else (G.X + 84)
            if base.isupper():
                m = tr(m, d=0.90)
        if base in "gG" and mark == 0x326 and base == "g":
            m = move(m, -(m.bounds[0] + m.bounds[2]) / 2)
        out[f"uni{u:04X}"] = [add(path, move(m, cx, y)), l, r, [u], dx]
        if base == "a":
            alt, l2, r2, _, dx2 = out["a.ss01"]
            out[f"uni{u:04X}.ss01"] = [add(alt, move(m, cx - x1 + alt.bounds[2] if mark == 0x328 else (alt.bounds[0] + alt.bounds[2]) / 2, y)), l2, r2, [], dx2]
    return out, adv


def widths(gs):
    adv = {}
    for n, (path, l, r, *_x) in gs.items():
        base = path.bounds
        adv[n] = None
    return adv


def flat(path, n=10):
    segs, cur, start = [], None, None
    for v, pts in path.segments:
        if v == "moveTo":
            cur = start = pts[0]
        elif v == "lineTo":
            segs.append((cur, pts[0]))
            cur = pts[0]
        elif v == "curveTo":
            p0, (p1, p2, p3) = cur, pts
            prev = p0
            for i in range(1, n + 1):
                t = i / n
                q = tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))
                segs.append((prev, q))
                prev = q
            cur = p3
        elif v == "qCurveTo":
            for q in pts:
                segs.append((cur, q))
                cur = q
        elif v in ("closePath", "endPath") and cur != start:
            segs.append((cur, start))
    return segs


LEVELS = list(range(-180, 760, 20))


def profile(path):
    lo, hi = {}, {}
    segs = flat(path)
    for y in LEVELS:
        yy = y + 0.37
        xs = [a[0] + (yy - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in segs if (a[1] > yy) != (b[1] > yy)]
        if xs:
            lo[y], hi[y] = min(xs), max(xs)
    return lo, hi


def kern_pairs(gs, adv, p):
    prof = {}
    lc, uc = list("abcdefghijklmnopqrstuvwxyz"), list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    pun = ["period", "comma", "hyphen", "quoteright", "quoteleft", "colon", "slash", "parenright", "guillemotright", "guillemotleft"]
    for n in lc + uc + pun:
        prof[n] = profile(gs[n][0])
    cap = 2 * p.sb * 1.75

    def metric(a, b, top):
        g, n = 0.0, 0
        mn = 1e9
        ha, lb = prof[a][1], prof[b][0]
        for y in LEVELS:
            if y < 0 or y > top:
                continue
            ga = adv[a] - ha[y] if y in ha else cap
            gb = lb[y] if y in lb else cap
            if y in ha and y in lb:
                mn = min(mn, ga + gb)
            g += min(ga + gb, cap)
            n += 1
        return g / n, mn

    ref = {G.X: (metric("n", "n", G.X)[0] + metric("o", "o", G.X)[0] + metric("n", "o", G.X)[0]) / 3,
           G.C: (metric("H", "H", G.C)[0] + metric("O", "O", G.C)[0] + metric("H", "O", G.C)[0]) / 3}
    hot_l = set("rvwyxkftzcLTVWYAPFKXRDOQUJ") | {"period", "comma", "hyphen", "quoteright", "quoteleft", "slash", "guillemotleft"}
    hot_r = set("vwyxTVWYAXJjz") | {"period", "comma", "hyphen", "quoteright", "quoteleft", "slash", "guillemotright"}
    pairs = []
    for a in prof:
        for b in prof:
            if a not in hot_l and b not in hot_r or (a in pun and b in pun):
                continue
            if a in lc and b in uc:
                continue
            if b in pun and a not in set("rvwyTVWYPFDOQAL") or a in pun and b not in set("vwyTVWYAXJ"):
                continue
            both_uc = a in uc and (b in uc or b in pun)
            top = G.C if both_uc or b in uc else G.X
            got, mn = metric(a, b, top)
            k = (ref[top] - got) * (0.95 if top == G.X else 0.80)
            if k > 0:
                k *= 0.35
            if mn < 1e9:
                upright = a in "kvwxyKRVWXY" and b not in pun or b in "vwxyVWXY" and a not in pun
                k = max(k, (1.35 if upright else 0.62) * p.sb - mn)
            if a in pun or b in pun:
                k *= 0.72
            k = max(k, -0.115 * 1000)
            if abs(k) >= 7:
                pairs.append((a, b, round(k)))
    return pairs


def build(style, family=FAMILY, pick=None, extra=None):
    wt, s, sb, cnt = WEIGHTS[style]
    p = weight(style)
    gs, _ = glyph_set(p, pick, extra)
    adv, tt, cmap = {}, {}, {}
    ref_adv = {}
    for n, v in gs.items():
        path, l, r, uni, dx = v
        ref_adv[n] = path.bounds[2] + r
    # accented letters keep the advance of their base
    for n, v in gs.items():
        if n.startswith("uni"):
            dec = unicodedata.normalize("NFD", chr(int(n[3:7], 16)))
            base = {"i": "dotlessi", "j": "dotlessj"}.get(dec[0], dec[0]) + n[7:]
            ref_adv[n] = ref_adv[base] + (0.9 * G.ds(p) if dec[0] in "dl" and dec[1] == "\u030c" else 0)
    order = [".notdef", "space"] + list(gs)
    sp = round(0.205 * 1000 + 0.35 * sb)
    adv[".notdef"], adv["space"] = 600, sp
    pen = TTGlyphPen(None)
    nd = sub(rect(60, 0, 540, G.C), rect(60 + s, s, 540 - s, G.C - s))
    nd.draw(Cu2QuPen(pen, 0.6, reverse_direction=False))
    tt[".notdef"], tt["space"] = pen.glyph(), TTGlyphPen(None).glyph()
    cmap.update({32: "space", 0xA0: "space"})
    for n, v in gs.items():
        path = pathops.Path(v[0])
        path.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
        pen = TTGlyphPen(None)
        path.draw(Cu2QuPen(pen, 0.6, reverse_direction=False))
        tt[n] = pen.glyph(dropImpliedOnCurves=False)
        adv[n] = round(ref_adv[n])
        for u in v[3]:
            cmap[u] = n
    for n, w, u in (("thinspace", 0.62, 0x2009), ("nnbsp", 0.62, 0x202F), ("figurespace", 0, 0x2007)):
        tt[n], adv[n] = TTGlyphPen(None).glyph(), round(sp * w) if w else adv["zero"]
        order.append(n)
        cmap[u] = n
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(tt)
    fb.setupHorizontalMetrics({n: (adv[n], getattr(tt[n], "xMin", 0) or 0) for n in order})
    fb.setupHorizontalHeader(ascent=960, descent=-240)
    ribbi = style in ("Regular", "Bold")
    fb.setupNameTable({
        "copyright": "Copyright 2026 The Mira Sans Project Authors (https://github.com/miralabs-tech/mira-sans)", "familyName": family if ribbi else f"{family} {style}", "styleName": style if ribbi else "Regular",
        "uniqueFontIdentifier": f"0.100;{family} {style}", "fullName": f"{family} {style}", "version": "Version 0.100", "psName": f"{family.replace(' ', '')}-{style}",
        "manufacturer": "miralabs-tech", "vendorURL": "https://www.miralabs.tech", **({"licenseDescription": "Contains glyphs outside the SIL Open Font License: not for redistribution."} if extra else {"licenseDescription": OFL, "licenseInfoURL": "https://openfontlicense.org"}), "typographicFamily": family, "typographicSubfamily": style})
    fb.setupOS2(version=4, sTypoAscender=960, sTypoDescender=-240, sTypoLineGap=0, usWinAscent=1120, usWinDescent=270, sxHeight=G.X, sCapHeight=G.C, usWeightClass=wt, achVendID="MIRA", fsType=0,
                fsSelection=(1 << 7) | (0x20 if style == "Bold" else 0x40), yStrikeoutPosition=300, yStrikeoutSize=round(s * 0.8))
    fb.setupPost(underlinePosition=-110, underlineThickness=round(s * 0.8))
    fb.font["head"].macStyle = 1 if style == "Bold" else 0
    fb.font["head"].fontRevision = 0.1
    ks = kern_pairs(gs, adv, p)
    acc = {}
    for u, n in cmap.items():
        dec = unicodedata.normalize("NFD", chr(u))
        if len(dec) == 2 and dec[0].isalpha() and n.startswith("uni") and dec[1] != "\u030c":
            acc.setdefault(dec[0], []).append(n)
    fea = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    acc["a"] = acc.get("a", []) + [n for n in gs if n.startswith("uni") and n.endswith(".ss01")]
    one = lambda n: "[a a.ss01]" if n == "a" else n
    grp = lambda n: f"[{' '.join([n] + ['a.ss01'] * (n == 'a') + acc.get(n, []))}]"
    # An uppercase first letter keeps accented lowercase farther away: the marks would touch it.
    left = {}
    for a, b, k in ks:
        left.setdefault(a, []).append((b, k))
    fea.append("feature kern {")
    for a, b, k in ks:
        tall = a in "TVWYFP" and b in "aceimnopqrsuvwxyz"
        fea.append(f"  enum pos {grp(a)} {one(b)} {k};")
        if acc.get(b):
            fea.append(f"  enum pos {grp(a)} [{' '.join(acc[b])}] {round(k * (0.45 if tall else 1))};")
    wide = [n for u, n in cmap.items() if n.startswith("uni") and unicodedata.normalize("NFD", chr(u))[0] == "i"]
    fea.append(f"  enum pos [quotesingle quoteright] [{' '.join(wide)}] 46;")
    fea.append("} kern;")
    alts = " ".join(f"sub {n[:-5]} by {n};" for n in gs if n.endswith(".ss01"))
    label = "Round a" if gs["a"][0].bounds[0] == 0 and (pick or {}).get("a") != "round" else "Double-storey a"
    fea += [f'feature ss01 {{ featureNames {{ name "{label}"; }}; {alts} }} ss01;', "feature zero { sub zero by zero.alt; } zero;"]
    addOpenTypeFeaturesFromString(fb.font, "\n".join(fea))
    folder = os.path.join(ROOT, "fonts" if family == FAMILY else os.path.join("variants", re.sub(r"[^A-Za-z0-9]", "", family)))
    os.makedirs(folder, exist_ok=True)
    f = os.path.join(folder, f"{re.sub(r'[^A-Za-z0-9]', '', family)}-{style}")
    raw = f + ".raw.ttf"
    fb.save(raw)
    from ttfautohint import ttfautohint
    ttfautohint(in_file=raw, out_file=f + ".ttf", hinting_range_min=8, hinting_range_max=48)
    os.remove(raw)
    from fontTools.ttLib import TTFont
    t = TTFont(f + ".ttf")
    t.flavor = "woff2"
    t.save(f + ".woff2")
    return f"{style}: {len(order)} glyphs, {len(cmap)} characters, {len(ks)} kerning pairs, ttf {os.path.getsize(f + '.ttf') // 1024} kB, woff2 {os.path.getsize(f + '.woff2') // 1024} kB"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Builds Mira Sans, or a variant whose choices become the default shapes.")
    ap.add_argument("--name", help="name of the variant, required as soon as a choice changes")
    ap.add_argument("--weights", default=",".join(WEIGHTS), help="comma-separated list")
    ap.add_argument("--extra", help="Python file whose extra(p) returns more glyphs, kept out of this repository")
    for k, v in CHOICES.items():
        ap.add_argument(f"--{k}", choices=v, default=v[0], help=f"default shape: {v[0]}")
    o = ap.parse_args()
    pick = {k: getattr(o, k) for k in CHOICES}
    if (o.extra or any(pick[k] != v[0] for k, v in CHOICES.items())) and o.name in (None, FAMILY):
        ap.error('a variant needs a name of its own: --name "Mira Sans Web"')
    want = [g.strip() for g in o.weights.split(",")]
    if bad := [g for g in want if g not in WEIGHTS]:
        ap.error(f"unknown weight: {', '.join(bad)} (choose from {', '.join(WEIGHTS)})")
    with ProcessPoolExecutor(5) as ex:
        for line in ex.map(build, want, [o.name or FAMILY] * len(want), [pick] * len(want), [o.extra] * len(want)):
            print(line)
