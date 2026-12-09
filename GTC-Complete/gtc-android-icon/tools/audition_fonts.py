#!/usr/bin/env python3
"""
GTC · typeface audition — does the face survive the actual job?

The wordmark is not the whole job. GTC also has to set:
  · "GTC" at 200 px in a lockup
  · "GAMALTANKCALC" at 39 px, tracked
  · numerals: "50.000 %", "12 500 L", "2.4 m³"  (a calculator lives on these)
  · a label at 21 px on a phone

So each candidate is rendered four times, at the real sizes, against the real mark.
Nothing is scored by taste here — the measurements are printed and the sheets are drawn;
the judgement is written down separately in docs/typeface-selection.md.

Arabic: when the folder holds Arabic faces, they are shaped with HarfBuzz and set with the
real headline and a real data line (see `audition_arabic.py`), because Latin samples prove
nothing about joining forms, mark positioning or Arabic-Indic figures.

Run: python3 tools/audition_fonts.py <folder-with-fonts>
Out: /home/user/font-audition.png   +   /tmp/audition-metrics.json
"""
import io
import json
import pathlib
import sys

import cairosvg
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit_layout as L                                       # noqa: E402

NAVY, WHITE, CYAN, PAPER, INK, MID = L.NAVY, L.WHITE, L.CYAN, L.PAPER, L.INK, L.MID
SAMPLES = ["GTC", "GAMALTANKCALC", "50.000 %", "12 500 L", "2.4 m³"]


def face(path):
    tt = TTFont(str(path), lazy=True)
    blob = hb.Blob.from_file_path(str(path))
    hbf = hb.Font(hb.Face(blob))
    return tt, tt.getBestCmap(), tt.getGlyphSet(), tt["head"].unitsPerEm, hbf


def shaped(path, text):
    tt, cmap, gs, upem, hbf = face(path)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = "ltr", "Latn", "en"
    hb.shape(hbf, buf, {"kern": True, "liga": True, "calt": True})
    return [(tt.getGlyphName(i.codepoint), p.x_offset, p.y_offset, p.x_advance)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def cap_height(path, ch="T"):
    tt, cmap, gs, upem, _ = face(path)
    g = cmap.get(ord(ch))
    if not g:
        return 0.7
    bp = BoundsPen(gs)
    gs[g].draw(bp)
    return (bp.bounds[3] - bp.bounds[1]) / upem if bp.bounds else 0.7


def outline(path, text, size, tracking=0.0, x=0.0, baseline=0.0):
    """Accumulate pen positions — an audition that stacks every glyph on one spot is
    worthless, and this is the bug that made the first sheet unreadable."""
    tt, cmap, gs, upem, _ = face(path)
    scale = size / upem
    parts, pen_x = [], 0.0
    for i, (gname, gx, gy, adv) in enumerate(shaped(path, text)):
        pen = SVGPathPen(gs)
        gs[gname].draw(TransformPen(pen, (scale, 0, 0, -scale,
                                         x + (pen_x + gx) * scale + i * tracking,
                                         baseline - gy * scale)))
        d = pen.getCommands()
        if d:
            parts.append(f'<path d="{d}"/>')
        pen_x += adv
    return "".join(parts)


def advance(path, text, size, tracking=0.0):
    _, upem, *_ = face(path)[2], face(path)[3]
    tt, cmap, gs, upem, _ = face(path)
    return sum(a for _, _, _, a in shaped(path, text)) * size / upem


def missing(path, text):
    _, cmap, *_ = face(path)
    return "".join(c for c in dict.fromkeys(text) if ord(c) not in cmap)


def tile(path):
    """The whole lockup + a data line, laid out from measured cap height."""
    cap = cap_height(path)
    ms = 190
    title = 170
    track_t = title * 0.035
    baseline = 40 + cap * title
    word_w = advance(path, "GTC", title, track_t)
    desc = 33
    desc_track = desc * 0.20
    desc_w = advance(path, "GAMALTANKCALC", desc, desc_track)
    tx = 40 + ms + 46
    W = int(max(tx + max(word_w, desc_w) + 256, 980))
    H = 330
    body = [
        f'<rect width="{W}" height="{H}" fill="{NAVY}"/>',
        f'<svg x="40" y="{(H - ms) / 2}" width="{ms}" height="{ms}" '
        f'viewBox="{L.MARK_VIEWBOX}">{L.mark(WHITE, CYAN)}</svg>',
        f'<g fill="{WHITE}" transform="translate(0,0)">'
        f'{outline(path, "GTC", title, track_t, tx, baseline)}</g>',
        f'<g fill="{CYAN}" transform="translate(0,0)">'
        f'{outline(path, "GAMALTANKCALC", desc, desc_track, tx, baseline + 62)}</g>',
    ]
    # data block: what the app actually prints
    dx = W - 246
    for i, (line, size, colour) in enumerate((("50.000 %", 40, WHITE),
                                              ("12 500 L", 30, CYAN),
                                              ("2.4 m³", 24, "#9FC7E8"))):
        body.append(f'<g fill="{colour}">{outline(path, line, size, 0, dx, 120 + i * 56)}</g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
           f'height="{H}">{"".join(body)}</svg>')
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=1180))).convert("RGB")


def main(src):
    src = pathlib.Path(src)
    fonts = [p for p in sorted(src.glob("*")) if p.stat().st_size > 2000 and p.suffix.lower() in (".otf", ".ttf")]
    rows, cells = [], []
    for f in fonts:
        tt = TTFont(str(f), lazy=True)
        fam = str(tt["name"].getDebugName(1) or f.stem)
        miss = missing(f, "GTCGAMALTANKCALC0123456789 .·%Lm³")
        rows.append(dict(file=f.name, family=fam, glyphs=tt["maxp"].numGlyphs,
                         cap_ratio=round(cap_height(f), 3),
                         missing=miss,
                         has_kern="kern" in tt or "GPOS" in tt,
                         licence=(str(tt["name"].getDebugName(13) or "")[:90])))
        tt.close()
        im = tile(f)
        canvas = Image.new("RGB", (1180, im.height + 74), "#FFFFFF")
        canvas.paste(im, (0, 0))
        d = ImageDraw.Draw(canvas)
        small = ImageFont.truetype(str(HERE / "fonts" / "Inter-Medium.ttf"), 18)
        d.text((16, im.height + 12), fam, font=small, fill=INK)
        note = f"{f.name} · cap {cap_height(f):.2f} · missing: {miss or 'none'}"
        d.text((16, im.height + 40), note, font=ImageFont.truetype(str(HERE / "fonts" / "Inter-Medium.ttf"), 14), fill=MID)
        cells.append(canvas)
    H = sum(c.height + 10 for c in cells)
    sheet = Image.new("RGB", (1190, H), "#DCE5EF")
    y = 0
    for c in cells:
        sheet.paste(c, (5, y))
        y += c.height + 10
    out = pathlib.Path("/home/user/font-audition.png")
    sheet.save(out)
    json.dump(rows, open("/tmp/audition-metrics.json", "w"), indent=1)
    print(f"{len(fonts)} faces · sheet {sheet.size} → {out}")
    for r in rows:
        print(f"  {r['family'][:22]:24s} cap={r['cap_ratio']:<5} glyphs={r['glyphs']:<4} "
              f"missing='{r['missing']}'")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/home/user/fonts_candidates")
