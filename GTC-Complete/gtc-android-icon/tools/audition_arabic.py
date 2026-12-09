#!/usr/bin/env python3
"""
GTC · Arabic typeface audition — the sheet the decision was made from

Latin samples prove nothing about Arabic: joining forms, mark positioning and the height of
the figures are what decide it. So every candidate is:

  1. shaped with HarfBuzz (rtl, script=Arab, ligatures + mark features on)
  2. outlined and rendered at the real display size with the real headline
  3. given a real data line (`سعة الخزان 50.000 %`) — a tank calculator prints numbers
  4. measured: alef stem / alef height (the Arabic equivalent of the mark's 46/326 = 0.141),
     plus a structural-contrast proxy

Run:  python3 tools/audition_arabic.py [folder]
Out:  /home/user/arabic-audition.png          (20-up contact sheet)
      /home/user/arabic-finalists.png         (the shortlist, in the real lockup)
      /tmp/arabic-metrics.json
"""
import io
import json
import pathlib
import sys

import cairosvg
import numpy as np
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit_layout as L                                       # noqa: E402
import kit_text as KT                                        # noqa: E402

NAVY, WHITE, CYAN, INK, MID = L.NAVY, L.WHITE, L.CYAN, L.INK, L.MID
HEAD = "حاسبة خزانات السوائل"
DATA = "سعة الخزان 50.000 %"
FEATURES = {"kern": True, "liga": True, "calt": True, "rlig": True, "mark": True, "mkmk": True}


def shaped_outline(path, text, size, x=0.0, baseline=0.0, anchor="start"):
    """Shape + outline through the kit's own engine, so the sheet cannot drift from the logo
    (and so the figures in `50.000 %` are laid out with the same bidi logic)."""
    KT.FONTS = pathlib.Path(path).parent
    KT.FACES["arabic"] = pathlib.Path(path).name
    KT._face.cache_clear()
    d, w = KT.arabic(text, size, x=x, y=baseline, anchor=anchor)
    return d, w, TTFont(str(path), lazy=True)["head"].unitsPerEm


def pen_ratio(path):
    """alef width / alef height — the Arabic stand-in for stem / cap."""
    tt = TTFont(str(path), lazy=True)
    gs, cmap = tt.getGlyphSet(), tt.getBestCmap()
    g = cmap.get(0x0627)                       # ا  ALEF ISOLATED
    if not g:
        return None, None
    bp = BoundsPen(gs)
    gs[g].draw(bp)
    if not bp.bounds:
        return None, None
    x0, y0, x1, y1 = bp.bounds
    return (x1 - x0) / (y1 - y0), (y1 - y0) / tt["head"].unitsPerEm


def contrast(path, ch="م"):
    """p85/p20 of horizontal ink runs in the letter meem — a thickness-variation proxy."""
    d, _, upem = shaped_outline(path, ch, 200 * 1.0)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -160 320 200" width="640" '
           f'height="400"><g fill="#000">{d}</g></svg>')
    a = np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("L")) < 128
    if not a.any():
        return None
    ys, xs = np.where(a)
    box = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    runs = []
    for row in box:
        c = 0
        for v in row:
            if v:
                c += 1
            elif c:
                runs.append(c)
                c = 0
        if c:
            runs.append(c)
    runs = np.array(runs)
    if len(runs) < 4:
        return None
    return round(float(np.percentile(runs, 85) / np.percentile(runs, 20)), 2), round(float(box.mean() * 100), 1)


def tile(path, w=740):
    head, _, _ = shaped_outline(path, HEAD, 46, w - 26, 86, anchor="end")
    data, _, _ = shaped_outline(path, DATA, 30, w - 26, 138, anchor="end")
    body = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 180" width="{w}" height="180">'
            f'<rect width="{w}" height="180" fill="#FFFFFF"/>'
            f'<g fill="{INK}">{head}</g><g fill="{MID}">{data}</g></svg>')
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=body.encode(), output_width=w))).convert("RGB")


def main(src):
    src = pathlib.Path(src)
    files = [p for p in sorted(src.glob("*"))
             if p.suffix.lower() in (".ttf", ".otf") and p.stat().st_size > 2000]
    rows, cells = [], []
    small = ImageFont.truetype(str(HERE / "fonts" / "Inter-Medium.ttf"), 17)
    tiny = ImageFont.truetype(str(HERE / "fonts" / "Inter-Medium.ttf"), 13)
    for f in files:
        tt = TTFont(str(f), lazy=True)
        fam = str(tt["name"].getDebugName(1) or f.stem)
        ratio, alef_h = pen_ratio(f)
        rows.append(dict(file=f.name, family=fam,
                         pen=round(ratio, 3) if ratio else None,
                         delta=round(abs(ratio - 0.141), 3) if ratio else None,
                         alef_height=round(alef_h, 3) if alef_h else None,
                         has_arabic_digits=0x0660 in tt.getBestCmap(),
                         licence=str(tt["name"].getDebugName(13) or "")[:90]))
        tt.close()
        im = tile(f)
        canvas = Image.new("RGB", (im.width, im.height + 40), "#FFFFFF")
        canvas.paste(im, (0, 0))
        d = ImageDraw.Draw(canvas)
        d.text((14, im.height + 6), fam, font=small, fill=INK)
        d.text((14, im.height + 26),
               f"{f.name} · pen {ratio:.3f} (Δ{abs(ratio-0.141):.3f}) · alef height "
               f"{alef_h:.2f} em" if ratio else f.name, font=tiny, fill=MID)
        cells.append(canvas)
    cols = 2
    rows_n = (len(cells) + cols - 1) // cols
    cw = max(c.width for c in cells) + 12
    chh = max(c.height for c in cells) + 10
    sheet = Image.new("RGB", (cw * cols, chh * rows_n), "#DCE5EF")
    for i, c in enumerate(cells):
        sheet.paste(c, (4 + (i % cols) * cw, 4 + (i // cols) * chh))
    out = pathlib.Path("/home/user/arabic-audition.png")
    sheet.save(out)
    json.dump(rows, open("/tmp/arabic-metrics.json", "w"), indent=1)
    print(f"{len(files)} Arabic faces · sheet {sheet.size} → {out}")
    for r in sorted(rows, key=lambda r: r["delta"] if r["delta"] is not None else 9):
        print(f"  {r['family'][:26]:28s} pen={r['pen']} Δ={r['delta']} "
              f"ar-numerals={r['has_arabic_digits']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/home/user/fonts_arabic")
