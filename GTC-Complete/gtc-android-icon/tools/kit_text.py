#!/usr/bin/env python3
"""
GTC · type engine

Two jobs only, done properly:

  latin(text, size)   Inter, HarfBuzz-shaped (real kerning), emitted as <path> outlines
  arabic(text, size)  Noto Kufi Arabic, HarfBuzz-shaped — contextual joining, ligatures,
                      mark positioning — emitted as <path> outlines

Why HarfBuzz and not `for ch in text`: Arabic letters change shape by position, and Inter
kerns. Iterating characters produces disconnected, wrong Arabic and loose Latin. Everything
here is shaped first, then outlined, so the SVG contains no font dependency at all.

Bilingual runs: HarfBuzz shapes one direction at a time, so an Arabic line that contains a
number (`سعة الخزان 50.000 %`) is split into bidi runs — Arabic runs shaped right-to-left,
numeric/latin runs shaped left-to-right — and the runs are then laid out from the right edge.
Without this the figures come out reversed (`% 000.05`), which is a real bug, not a detail.
"""
import functools
import pathlib

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONTS = pathlib.Path(__file__).resolve().parent / "fonts"
FACES = {
    "bold": "Inter-Bold.ttf",
    "medium": "Inter-Medium.ttf",
    "arabic": "Kufam-500.ttf",          # geometric Kufi: chosen by measurement (see typeface-selection.md)
    "arabic_alt": "ReemKufi-600.ttf",   # wider, more calligraphic — used for large display only
    "arabic_fallback": "NotoKufiArabic-500.ttf",
}
FEATURES = {"kern": True, "liga": True, "calt": True, "rlig": True, "mark": True, "mkmk": True}


@functools.lru_cache(maxsize=8)
def _face(name):
    path = FONTS / FACES[name]
    tt = TTFont(str(path))
    blob = hb.Blob.from_file_path(str(path))
    face = hb.Face(blob)
    return tt, tt["head"].unitsPerEm, tt.getGlyphSet(), hb.Font(face)


def _shaped_runs(text, face_name):
    tt, upem, gs, font = _face(face_name)
    buf = hb.Buffer()
    buf.add_str(text)
    is_ar = face_name.startswith("arabic")
    buf.direction = "rtl" if is_ar else "ltr"
    buf.script = "Arab" if is_ar else "Latn"
    buf.language = "ar" if is_ar else "en"
    hb.shape(font, buf, FEATURES)
    out, x = [], 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((tt.getGlyphName(info.codepoint), x + pos.x_offset, pos.y_offset,
                    pos.x_advance))
        x += pos.x_advance
    return out, x, upem, gs


def outline(text, size, face="bold", tracking=0.0, anchor="start", x=0.0, y=0.0):
    """Return (svg_paths, advance_width). y is the baseline. tracking is in px per gap."""
    runs, advance, upem, gs = _shaped_runs(text, face)
    s = size / upem
    parts = []
    for i, (gname, gx, gy, adv) in enumerate(runs):
        pen = SVGPathPen(gs)
        # harfbuzz y grows upward; SVG grows downward
        tpen = TransformPen(pen, (s, 0, 0, -s, x + gx * s + i * tracking, y - gy * s))
        gs[gname].draw(tpen)
        d = pen.getCommands()
        if d:
            parts.append(f'<path d="{d}"/>')
    total = advance * s + tracking * max(len(runs) - 1, 0)
    if anchor == "middle":
        shift = -total / 2
    elif anchor == "end":
        shift = -total
    else:
        shift = 0.0
    if shift:
        parts = [f'<g transform="translate({shift:.3f},0)">' + "".join(parts) + "</g>"]
    return "".join(parts), total


def latin(text, size, weight="bold", tracking=0.0, anchor="start", x=0.0, y=0.0):
    return outline(text, size, weight, tracking, anchor, x, y)


# ── bidi: which characters belong to a left-to-right run inside an Arabic line
def _bidi_class(ch):
    """A · Arabic letter · D · digit or decimal mark · L · latin letter · N · neutral"""
    o = ord(ch)
    if 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFDFF \
            or 0xFE70 <= o <= 0xFEFF or (ch.isalpha() and not ch.isascii()):
        return "A"
    if ch.isdigit() or ch in ",.":
        return "D"
    if ch.isascii() and ch.isalpha():
        return "L"
    return "N"


def _bidi_runs(text):
    """Split a line into [(text, ltr)] runs and order them for an RTL paragraph.

    A deliberate simplification of UAX#9 that is correct for the strings this kit sets:
    a digit / latin chunk stays left-to-right (`50.000 %`, `2.4 m³`), Arabic words stay
    right-to-left, and the runs are then laid out from the right edge in logical order.
    The naive version (shape the whole string in one direction) printed `% 000.05` — a real
    bug in the shipped sheets, fixed here and checked by `verify_kit.py`.
    """
    toks = []
    for ch in text:
        c = _bidi_class(ch)
        if toks and toks[-1][1] == c:
            toks[-1][0] += ch
        else:
            toks.append([ch, c])

    runs, i = [], 0
    while i < len(toks):
        chunk, c = toks[i]
        if c in ("D", "L"):
            ltr, j = chunk, i + 1
            while j < len(toks):
                nxt, ncls = toks[j]
                if ncls in ("D", "L"):
                    ltr += nxt
                    j += 1
                elif ncls == "N" and nxt.strip(" ") == "" and j + 1 < len(toks) \
                        and toks[j + 1][1] in ("D", "L"):
                    ltr += nxt                      # `12 500` is one number
                    j += 1
                elif ncls == "N" and set(nxt.strip()) <= set(".,%‰²³°·/+-:×"):
                    ltr += nxt                      # `50.000 %` keeps its percent
                    j += 1
                else:
                    break
            runs.append((ltr, True))
            i = j
        else:
            rtl, j = chunk, i + 1
            while j < len(toks) and toks[j][1] in ("A", "N"):
                # a neutral between two digits belongs to the number, not to the words
                if toks[j][1] == "N" and j + 1 < len(toks) and toks[j + 1][1] == "D" \
                        and rtl and rtl[-1].isdigit():
                    break
                rtl += toks[j][0]
                j += 1
            runs.append((rtl, False))
            i = j
    # trailing/leading neutrals: keep them with the neighbouring run
    return [(t, ltr) for t, ltr in runs if t]


def _run_paths(text, size, rtl, track, face="arabic"):
    tt, upem, gs, font = _face(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction = "rtl" if rtl else "ltr"
    buf.script = "Arab" if rtl else "Latn"
    buf.language = "ar"
    hb.shape(font, buf, FEATURES)
    s = size / upem
    parts, x = [], 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gname = tt.getGlyphName(info.codepoint)
        pen = SVGPathPen(gs)
        # SVG y grows downward, HarfBuzz y grows upward
        gs[gname].draw(TransformPen(pen, (s, 0, 0, -s,
                                         x + pos.x_offset * s,
                                         -pos.y_offset * s)))
        d = pen.getCommands()
        if d:
            parts.append(f'<path d="{d}"/>')
        x += pos.x_advance * s + track
    return parts, x


def arabic(text, size, tracking=0.0, anchor="start", x=0.0, y=0.0, face="arabic"):
    """Shaped Arabic, bidi-aware: runs are laid out right-to-left in logical order."""
    runs = _bidi_runs(text)
    placed, width = [], 0.0
    # measure first so the block can be anchored, then place from the right edge
    measured = []
    for sub, ltr in runs:
        parts, w = _run_paths(sub, size, rtl=not ltr, track=tracking, face=face)
        measured.append((parts, w))
        width += w
    cursor = 0.0                         # distance from the right edge
    for (parts, w), (sub, ltr) in zip(measured, runs):
        if ltr:                          # latin/figures are drawn left-to-right on the page
            dx = -(cursor + w)
        else:
            dx = -(cursor + w)
        placed.append(f'<g transform="translate({dx:.3f},0)">{"".join(parts)}</g>')
        cursor += w
    body = "".join(placed)
    # the runs above are laid against the right edge, i.e. the block spans [−width, 0]
    if anchor == "end":                     # x is the right edge → nothing to shift
        shift = 0.0
    elif anchor == "middle":
        shift = width / 2
    else:                                   # x is the left edge → the block starts at x
        shift = width
    return f'<g transform="translate({x + shift:.3f},{y:.3f})">{body}</g>', width


def measure(text, size, face="bold", tracking=0.0):
    _, adv, upem, _ = _shaped_runs(text, face)
    return adv * size / upem + tracking * max(len(text) - 1, 0)


def cap_height(size):
    """Inter cap height = 1490/2048 em."""
    return size * 1490 / 2048


def arabic_baseline_ratio():
    """Noto Kufi Arabic: baseline sits this far below the ascender box top (per em)."""
    tt, upem, _, _ = _face("arabic")
    os2 = tt["OS/2"]
    return (upem - os2.sTypoAscender) / upem


if __name__ == "__main__":                                    # tiny self-test
    for t, f in (("GTC", "bold"), ("GAMALTANKCALC", "medium"), ("حاسبة خزانات السوائل", "arabic")):
        d, w = outline(t, 100, f)
        print(f"{f:7s} {t:24s} advance={w:7.1f} paths={d.count('<path')}")
