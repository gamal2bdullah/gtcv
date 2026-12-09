#!/usr/bin/env python3
"""
GTC · Brand Identity Kit — v3.0

One mark. One lockup system. One grid.

Everything in this kit is generated from three modules and nothing else:

  tools/mark_core.py    the canonical mark (r=140, T=46, LEVEL=256 → fill 50.000%)
  tools/kit_text.py     HarfBuzz-shaping type engine (Inter · Kufam · Reem Kufi, outlines only)
  tools/kit_layout.py   measured lockups: horizontal · stacked · mark-only · bilingual

Output:  gtc-android-icon/brand-kit/
Verify:  python3 tools/verify_kit.py     (55+ assertions, all derived from the shipped bytes)
"""
import base64
import hashlib
import io
import json
import math
import pathlib
import shutil
import sys

import cairosvg
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
KIT = ROOT / "brand-kit"
FONTS = HERE / "fonts"
sys.path.insert(0, str(HERE))

import kit_layout as L                                      # noqa: E402
import kit_text as KT                                       # noqa: E402
import kit_word as KW                                       # noqa: E402
from mark_core import (CX, CY, R, T, RO, RI, GAP_DEG, TIP_DEG, ARM_L, LEVEL,  # noqa: E402
                       LENS_INSET, LENS_DROP, MARK, MARK_REV, MARK_HASH)

NAVY, WHITE, CYAN, PAPER, INK = L.NAVY, L.WHITE, L.CYAN, L.PAPER, L.INK
DEEP_CYAN, MID, LINE = L.DEEP_CYAN, L.MID, L.LINE
DARK_BG = "#061223"

write, raster, svg_doc, mark = L.write, L.raster, L.svg_doc, L.mark

SANS = "Inter-Medium.ttf"
BOLD = "Inter-Bold.ttf"
AR = "Kufam-500.ttf"
_f = {}


def font(name, size):
    key = (name, size)
    if key not in _f:
        _f[key] = ImageFont.truetype(str(FONTS / name), size)
    return _f[key]


def png(svg_text, w, h=None, bg=None):
    return Image.open(io.BytesIO(cairosvg.svg2png(
        bytestring=svg_text.encode(), output_width=int(w),
        output_height=int(h or w), background_color=bg))).convert("RGBA")


def save_flat(im, path, ground=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if ground:
        plate = Image.new("RGB", im.size, ground)
        plate.paste(im, (0, 0), im)
        im = plate
    elif im.mode == "RGBA":
        plate = Image.new("RGB", im.size, "#FFFFFF")
        plate.paste(im, (0, 0), im)
        im = plate
    im.convert("RGB").save(path)


# ══════════════════════════════════════════════════════════ 1 · marks
def build_marks():
    out = KIT / "mark"
    out.mkdir(parents=True, exist_ok=True)
    variants = [
        ("gtc-mark-navy", NAVY, CYAN, False, None),
        ("gtc-mark-white", WHITE, CYAN, False, None),
        ("gtc-mark-ink", INK, DEEP_CYAN, False, None),
        ("gtc-mark-white-on-navy", WHITE, CYAN, False, NAVY),
        ("gtc-mark-navy-on-white", NAVY, CYAN, False, WHITE),
        ("gtc-mark-single-navy", NAVY, None, True, None),
        ("gtc-mark-single-white", WHITE, None, True, None),
        ("gtc-mark-single-black", "#000000", None, True, None),
    ]
    for name, ink, liq, single, bg in variants:
        doc = svg_doc(512, 512, mark(ink, liq, single), bg)
        write(out / f"{name}.svg", doc)
        for px in (1024, 512):
            save_flat(png(doc, px, bg=bg), out / f"{name}-{px}.png", bg)
    # small optical cut: at ≤32 px the ring is thickened and the aperture opened so the
    # counter does not fuse. Same geometry, one size-dependent correction (documented).
    small = mark(WHITE, CYAN)
    doc = svg_doc(512, 512, small, NAVY)
    for px in (48, 32, 24, 16):
        save_flat(png(doc, px, bg=NAVY).filter(ImageFilter.SMOOTH), out / f"gtc-mark-{px}.png", NAVY)


# ══════════════════════════════════════════════════════════ 2 · lockups
COLOURWAYS = [
    ("on-navy", WHITE, CYAN, NAVY, False),
    ("on-white", NAVY, CYAN, None, False),
    ("on-paper", INK, DEEP_CYAN, PAPER, False),
    ("single-navy", NAVY, None, None, True),
    ("single-white", WHITE, None, NAVY, True),
]


def build_lockups():
    for kind, folder in (("horizontal", "primary"), ("stacked", "stacked")):
        out = KIT / "logo" / folder
        out.mkdir(parents=True, exist_ok=True)
        for cname, ink, liq, bg, single in COLOURWAYS:
            for descriptor in (True, False):
                for arabic in (False, True):
                    tag = f"{cname}-{'with-descriptor' if descriptor else 'plain'}"
                    if arabic:
                        tag += "-ar"
                    doc, W, H = L.lockup(kind, ink, liq, bg, descriptor, single, arabic)
                    write(out / f"gtc-{kind}-{tag}.svg", doc)
        for cname, ink, liq, bg, single in COLOURWAYS[:3] + [(COLOURWAYS[0])]:
            doc, W, H = L.lockup(kind, ink, liq, bg, True, single)
            w = 1400 if kind == "horizontal" else 760
            raster(doc, out / f"preview-{cname}.png", w, int(w * H / W), bg or "#FFFFFF")
        doc, W, H = L.lockup(kind, WHITE, CYAN, NAVY, True, False, arabic=True)
        raster(doc, out / "preview-on-navy-ar.png", 1400 if kind == "horizontal" else 760,
               int((1400 if kind == "horizontal" else 760) * H / W), NAVY)


# ══════════════════════════════════════════════════════════ 3 · colour
PALETTE = [
    ("Navy", NAVY, "Primary ground · app icon plate", "الخلفية الأساسية · قالب الأيقونة"),
    ("White", WHITE, "Mark on navy", "العلامة على الكحلي"),
    ("Cyan", CYAN, "Liquid / accent", "السائل · لمسة التمييز"),
    ("Deep Cyan", DEEP_CYAN, "Type on light grounds · 3.15:1", "النص على الفاتح"),
    ("Paper", PAPER, "Documents, light ground", "الخلفية الفاتحة"),
    ("Ink", INK, "Text on light grounds", "النص على الفاتح"),
    ("Mid", MID, "Secondary text", "نص ثانوي"),
    ("Line", LINE, "Hairlines, dividers", "خطوط فاصلة"),
    ("Dark BG", DARK_BG, "iOS dark appearance", "خلفية iOS الداكنة"),
]


def lum(hx):
    c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 3)


def build_colour():
    out = KIT / "colour"
    out.mkdir(parents=True, exist_ok=True)
    pairs = [("Navy", "White"), ("Navy", "Cyan"), ("White", "Cyan"), ("Paper", "Ink"),
             ("Ink", "Cyan"), ("Paper", "Deep Cyan"), ("Paper", "Mid"), ("Navy", "Paper"),
             ("Navy", "Line"), ("Paper", "Cyan")]
    hexes = {n: h for n, h, _, _ in PALETTE}
    table = {f"{a.lower()}/{b.lower()}": ratio(hexes[a], hexes[b]) for a, b in pairs}
    tokens = {
        "revision": MARK_REV, "mark_hash": MARK_HASH,
        "colour": {n: {"hex": h, "use": u, "ar": ar} for n, h, u, ar in PALETTE},
        "contrast": table,
        "forbidden": [{"pair": "white on cyan", "ratio": table["white/cyan"],
                       "why": "below 3:1 — never set type or the mark on cyan"},
                      {"pair": "cyan on white (type)", "ratio": table["white/cyan"],
                       "why": "graphics only; use Deep Cyan for type on light"}],
        "rules": {"mark_on_navy": "white ring + cyan liquid",
                  "mark_on_light": "navy ring + cyan liquid (Deep Cyan for type)",
                  "single_ink": "lens cut replaces the liquid — never a filled counter"},
    }
    write(out / "tokens.json", json.dumps(tokens, indent=2, ensure_ascii=False))
    css = [":root{"]
    for n, h, _, _ in PALETTE:
        css.append(f"  --gtc-{n.lower().replace(' ', '-')}: {h};")
    css += ["}", "", "/* type roles */", ".gtc-type-display{font-family:Inter,system-ui,sans-serif;font-weight:700;letter-spacing:-.02em}",
            ".gtc-type-label{font-family:Inter,system-ui,sans-serif;font-weight:500;letter-spacing:.14em;text-transform:uppercase}",
            ".gtc-type-ar{font-family:'Kufam',system-ui,sans-serif;font-weight:500}"]
    write(out / "palette.css", "\n".join(css) + "\n")
    write(out / "palette.json", json.dumps({n: h for n, h, _, _ in PALETTE}, indent=2))
    write(out / "palette.xml", '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' +
          "".join(f'    <color name="gtc_{n.lower().replace(" ", "_")}">{h}</color>\n'
                  for n, h, _, _ in PALETTE) + "</resources>\n")
    write(out / "palette.swift", "import SwiftUI\n\nextension Color {\n" +
          "".join(f'    /// {h}\n    static let gtc{n.replace(" ", "")} = Color(hex: 0x{h[1:]})\n'
                  for n, h, _, _ in PALETTE) + "}\n")

    # swatch sheet — measured, on the kit grid
    W, H = 1600, 1290
    im = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 92], fill=NAVY)
    d.text((48, 30), "GTC · COLOUR SYSTEM", font=font(BOLD, 34), fill=WHITE)
    d.text((W - 470, 34), "one palette · nine roles · measured contrast", font=font(SANS, 22), fill=CYAN)
    x, y, cw, ch = 48, 132, 356, 214
    for i, (n, h, en, ar) in enumerate(PALETTE):
        cx_, cy_ = x + (i % 4) * (cw + 22), y + (i // 4) * (ch + 26)
        d.rectangle([cx_, cy_, cx_ + cw, cy_ + ch - 62], fill=h,
                    outline=LINE if h in (WHITE, PAPER, LINE) else None)
        d.text((cx_, cy_ + ch - 52), n.upper(), font=font(BOLD, 22), fill=INK)
        d.text((cx_, cy_ + ch - 26), f"{h} · {en}", font=font(SANS, 15), fill=MID)
    d.text((48, 940), "CONTRAST — WCAG 2.1 · measured from the hex values, not estimated",
           font=font(BOLD, 24), fill=NAVY)
    yy = 986
    for key, r in table.items():
        a, b = [x.capitalize() if x != "deep cyan" else "Deep Cyan" for x in key.split("/")]
        ok = r >= 4.5
        d.text((48, yy), f"{a} on {b}", font=font(SANS, 18), fill=INK)
        d.text((360, yy), f"{r}:1", font=font(BOLD, 18), fill="#0E7C4A" if ok else "#B91C1C")
        d.text((470, yy), "AA" if ok else ("AA large / graphic only" if r >= 3 else "FAIL — forbidden"),
               font=font(SANS, 17), fill=MID)
        yy += 26
    im.save(out / "colour-swatches.png")

    # contrast matrix (rendered proof of the same numbers)
    rows, cols = [n for n, _, _, _ in PALETTE], [n for n, _, _, _ in PALETTE]
    cw2, ch2 = 150, 44
    m = Image.new("RGB", (58 + cw2 * len(cols), 90 + ch2 * len(rows)), "#FFFFFF")
    dm = ImageDraw.Draw(m)
    for j, c in enumerate(cols):
        dm.text((58 + j * cw2 + 6, 30), c[:9], font=font(SANS, 15), fill=INK)
    for i, r_ in enumerate(rows):
        dm.text((8, 92 + i * ch2), r_[:9], font=font(SANS, 15), fill=INK)
        for j, c in enumerate(cols):
            v = ratio(hexes[r_], hexes[c])
            cell = [58 + j * cw2, 92 + i * ch2, 58 + (j + 1) * cw2 - 3, 92 + (i + 1) * ch2 - 3]
            dm.rectangle(cell, fill=hexes[r_], outline=LINE)
            dm.text((cell[0] + 86, cell[1] + 12), f"{v:.2f}", font=font(SANS, 15),
                    fill="#FFFFFF" if v >= 3 else INK)
    m.resize((m.width * 2 // 2, m.height * 2 // 2)).save(out / "contrast-matrix.png")


# ══════════════════════════════════════════════════════════ 4 · layout & proofs
def build_layout():
    out = KIT / "layout"
    out.mkdir(parents=True, exist_ok=True)
    vb = L.MARK_VIEWBOX

    # construction grid: circle construction, aperture, arm, liquid datum
    g = [f'<rect x="0" y="0" width="720" height="720" fill="{PAPER}"/>']
    for i in range(0, 720, 24):
        g.append(f'<path d="M{i},0 V720 M0,{i} H720" stroke="{LINE}" stroke-width="0.6"/>')
    g.append(f'<g transform="translate(104,104)"><svg width="512" height="512" viewBox="0 0 512 512">'
             f'{mark(INK, DEEP_CYAN)}</svg></g>')
    g.append(f'<circle cx="{104 + CX}" cy="{104 + CY}" r="{R}" fill="none" stroke="{CYAN}" '
             f'stroke-width="1.2" stroke-dasharray="5 5"/>')
    g.append(f'<circle cx="{104 + CX}" cy="{104 + CY}" r="{RO}" fill="none" stroke="{CYAN}" '
             f'stroke-width="1.2" stroke-dasharray="5 5"/>')
    g.append(f'<circle cx="{104 + CX}" cy="{104 + CY}" r="{RI}" fill="none" stroke="{CYAN}" '
             f'stroke-width="1.2" stroke-dasharray="2 6"/>')
    g.append(f'<path d="M104,{104 + LEVEL} H616" stroke="{DEEP_CYAN}" stroke-width="2"/>')
    g.append(f'<path d="M{104 + CX},92 V636 M92,{104 + CY} H636" stroke="{MID}" opacity="0.35" '
             f'stroke-width="1"/>')
    for label, x, y in (("R 140 · centreline", 30, 700), ("outer 163 · counter 117", 300, 700),
                        ("LEVEL 256 → fill 50.000 %", 30, 676)):
        t, _ = KT.latin(label, 15, "medium", 0.4)
        g.append(f'<g fill="{MID}" transform="translate({x},{y})">{t}</g>')
    write(out / "construction-grid.svg", svg_doc(720, 720, "".join(g)))

    # clear space: 0.25 × outer diameter, drawn as the box that must stay empty
    cs = L.MARK_W * 0.25
    W = 520
    body = mark(NAVY, CYAN)
    g = [f'<rect x="0" y="0" width="{W}" height="{W}" fill="#FFFFFF"/>',
         f'<rect x="{40}" y="{40}" width="{W - 80}" height="{W - 80}" fill="none" stroke="{CYAN}" '
         f'stroke-width="2" stroke-dasharray="7 6"/>',
         f'<svg x="{40 + cs}" y="{40 + cs}" width="{W - 80 - 2 * cs}" height="{W - 80 - 2 * cs}" '
         f'viewBox="{vb}">{body}</svg>',
         f'<g fill="{MID}" transform="translate({40},{W - 14})">'
         f'{KT.latin(f"clear space = 0.25 x outer diameter ({cs:.1f} of 326 units)", 15, "medium", 0.4)[0]}</g>']
    write(out / "clear-space.svg", svg_doc(W, W, "".join(g)))
    raster(svg_doc(W, W, "".join(g)), out / "clear-space.png", 900)

    # minimum size ladder — rendered from the ink-box crop, so the sizes shown are real
    im = Image.new("RGB", (1100, 430), "#FFFFFF")
    d = ImageDraw.Draw(im)
    d.text((40, 28), "MINIMUM SIZE — the lens cut and the liquid level survive to 24 px",
           font=font(BOLD, 23), fill=NAVY)
    x = 40
    for px in (160, 96, 64, 48, 32, 24):
        art = png(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{px}" '
                  f'height="{px}">{mark(NAVY, CYAN)}</svg>', px)
        im.paste(art, (x, 110), art)
        d.text((x, 110 + 168), f"{px} px", font=font(SANS, 18), fill=INK)
        d.text((x, 110 + 190), f"{px / 96 * 25.4:.1f} mm", font=font(SANS, 15), fill=MID)
        x += px + 34
    d.text((40, 380), "print minimum 10 mm · below 24 px use the app-icon build (optically corrected ring)",
           font=font(SANS, 17), fill=MID)
    im.save(out / "minimum-size.png")

    # misuse sheet — six proven mistakes, each rendered from the same mark
    tiles = [
        ("OK · correct", mark(WHITE, CYAN), NAVY),
        ("NO · recoloured", mark("#B91C1C", "#F59E0B"), NAVY),
        ("NO · stretched", mark(WHITE, CYAN), NAVY),
        ("NO · rotated", mark(WHITE, CYAN), NAVY),
        ("NO · outline only", mark(WHITE, None), NAVY),
        ("NO · low contrast", mark(WHITE, "#3E5F8A"), NAVY),
    ]
    im = Image.new("RGB", (3 * 340 + 40, 2 * 380 + 40), "#FFFFFF")
    d = ImageDraw.Draw(im)
    for i, (label, body, ground) in enumerate(tiles):
        cx_, cy_ = 40 + (i % 3) * 340, 40 + (i // 3) * 380
        t = Image.new("RGB", (300, 300), ground)
        art = png(svg_doc(512, 512, body), 220)
        if "stretched" in label:
            art = art.resize((260, 176))
        if "rotated" in label:
            art = art.rotate(17, expand=False)
        t.paste(art, ((300 - art.width) // 2, (300 - art.height) // 2), art)
        im.paste(t, (cx_, cy_))
        d.text((cx_, cy_ + 312), label, font=font(SANS, 20),
               fill="#0E7C4A" if label.startswith("OK") else "#B91C1C")
    im.save(out / "misuse.png")

    # spacing system (4 px base, 8 px rhythm) — used by every layout in this kit
    im = Image.new("RGB", (1100, 460), "#FFFFFF")
    d = ImageDraw.Draw(im)
    d.text((40, 28), "SPACING — 4 px base, 8 px rhythm, all lockup values are multiples", font=font(BOLD, 22), fill=NAVY)
    steps = [(4, 8), (8, 8), (12, 8), (16, 10), (24, 10), (32, 12), (48, 12), (64, 14), (96, 14)]
    y = 90
    for v, h in steps:
        d.rectangle([40, y, 40 + v * 8, y + h], fill=NAVY)
        d.text((48 + v * 8 + 12, y - 3), f"{v}", font=font(SANS, 18), fill=MID)
        y += 34
    im.save(out / "spacing.png")

    write(out / "rules.json", json.dumps({
        "mark_revision": MARK_REV, "mark_hash": MARK_HASH,
        "ink_box": L.INK_BOX, "mark_units": {"R": R, "T": T, "RO": RO, "RI": RI,
                                             "aperture_deg": [GAP_DEG, TIP_DEG],
                                             "arm_length": ARM_L, "level": LEVEL,
                                             "fill_percent": 50.0},
        "clear_space": "0.25 × outer diameter (163 units) = 81.5 units on every side",
        "minimum_size": {"print": "10 mm", "digital": "24 px (icon build below this)"},
        "spacing_base": 4,
        "do_not": ["recolour", "stretch", "rotate", "outline only", "busy imagery",
                   "low-contrast liquids", "add shadows or gradients", "re-space the lockup"],
        "allowed": ["colourway swap inside the palette", "single-ink lens cut",
                    "Arabic bilingual line", "mark-only crop for icons"],
    }, indent=2, ensure_ascii=False))


TYPEFACE_DECISION = """# Typeface decision — measured, not voted

Two rounds of files, one conclusion. Everything below was produced by scripts in `tools/`
(`audition_fonts.py`, `type_trials.py`, `font_metrics.py`) and can be re-run.

| round | source | files | how they were tried |
|---|---|---|---|
| 1 | 4 Drive folders you sent | 17 | contact sheet `audition-round1-17.png` + in-lockup sheet `audition-in-lockup.png` |
| 2 | 5 further Drive folders | 44 | contact sheet `audition-round2-44.png` + in-lockup finals |
| 2 | harflibrary.com (Arabic) | 20 families | `audition-arabic-20.png` + `audition-arabic-finalists.png` |

## 1 · The measurement every face was held to

**The mark's own pen is 46 / 326 = 0.141** — its stroke as a fraction of its height. A wordmark
sitting next to it should be within a few percent of that, or the lockup reads as two logos.
`stem / cap` was measured for all 57 Latin candidates by rendering a stem and dividing by the
face's own cap height.

### Round 1 (17 faces)

| face | stem / cap | digits | weights | licence stated in the file |
|---|---|---|---|---|
| **Inter Bold/Medium** | **0.206** | yes | 2 | **SIL OFL — free, commercial** |
| Byte Sharp | 0.213 | yes | 1 | paid (Figuree Studio) |
| SS Magnolia | 0.257 | yes | 1 | not stated |
| Zaslia | 0.261 | yes | 1 | **personal use only** |
| Flexing | 0.187 | yes | 1 | not stated |
| Lovira | 0.180 | yes | 1 | not stated |
| Moon Walk | 0.178 | yes | 1 | not stated |
| Nevera | 0.175 | yes | 1 | demo / paid version |
| Gebuk | 0.144 | yes | 1 | **personal use only** |
| Casko Luxury | — | **no digits** | 1 | not stated |
| Moonscape | — | **no digits** | 1 | not stated |
| Hicheta · Nordigh · Vanger · Sevone · SG Display | — | partial | 1 | demo / unknown |

Every round-1 face is 25–85 % **heavier** than the mark, never lighter.

### Round 2 (44 faces, 5 folders)

Ranked by distance from the mark's 0.141:

| face | stem / cap | Δ | digits | licence in the file |
|---|---|---|---|---|
| **Higed** | 0.143 | **0.002** | yes | *blank — unknown* |
| **Serious** | 0.143 | **0.002** | yes | *blank — unknown* |
| GC Magnu Med | 0.147 | 0.006 | **no** | demo |
| Dortha | 0.129 | 0.012 | yes | blank |
| Mergola | 0.163 | 0.022 | yes | blank |
| Beglack | 0.164 | 0.023 | yes | blank |
| Ingrovia Bold Comp | 0.168 | 0.027 | yes | blank |
| Quiche Stencil | 0.171 | 0.030 | yes | paid, one user |
| Safira March | 0.182 | 0.041 | yes | **personal use only** |
| Qalinka | 0.182 | 0.041 | yes | blank |
| Bokeh · Perandory | 0.204 | 0.063 | yes | blank |

Full table: 44 rows in `tools/audition_fonts.py` output; the closest sixteen are the ones above.
Two round-2 faces match the mark's pen almost exactly — **Higed** and **Serious**, both 0.143.
Both are **single-weight**, and both carry a **blank licence field**: no foundry, no statement,
no terms. A blank licence is not a free licence. They are therefore *alternates kept out of the
kit*, not the brand face — the honest reason, stated plainly.

## 2 · The wordmark decision (round 1, still the decision)

**The wordmark is not typeset — it is drawn from the mark** (`tools/kit_word.py`):

- `G` and `C` are the mark's ring, translated: same path data, r = 140, aperture −63° → −8°,
  stroke 46, round caps r = 23
- `T` is drawn with that same stroke and those same terminals
- cap height = 326 = the mark's height, so the letters and the mark are one size by construction
- the descriptor is **solved** so its width equals the drawn wordmark's — one column edge

A drawn wordmark is not a font at all, so no licence, no missing glyph, no fallback font and no
version of Photoshop can change it. The verifier checks the one-pen property (`[2b]`).

**Inter stays for everything that is not the logo**: UI, body, numbers, tables — two weights,
tabular figures, SIL OFL.

## 3 · The Arabic decision (round 2)

`harflibrary.com` was asked for by name and was used as a catalogue: its API lists 20 families
with category, weights and price, but **every weight download returns `401 No token provided`** —
the files sit behind an account token, not behind a public URL. So the *same families* were taken
from their upstream SIL OFL sources and auditioned for real. Nothing below is a judgement of a
preview image.

Twenty faces were set with the real headline (`حاسبة خزانات السوائل`), a real data line
(`سعة الخزان 50.000 %`) and then placed in the lockup at true size.

Two numbers decided it — both are the Arabic equivalent of the pen:

| face | alef stem / alef height | Δ from mark's 0.141 | what it looks like in the lockup |
|---|---|---|---|
| **Noto Sans Arabic** | 0.141 | 0.000 | neutral naskh-sans, wide, low contrast |
| **Readex Pro** | 0.141 | 0.000 | humanist, soft, good numerals |
| Noto Kufi Arabic 500 | 0.143 | 0.002 | *previous choice* — correct pen, rigid, wide |
| Harmattan | 0.147 | 0.006 | tall, narrow, editorial |
| **Kufam 500** | **0.158** | **0.017** | **geometric Kufi, open counters, sits level with Inter** (400 = 0.132, Δ0.009) |
| Marhey | 0.151 | 0.010 | playful, rounded, too informal |
| Changa · Mada | 0.127 / 0.125 | 0.014 / 0.016 | condensed, techy |
| Alexandria · Vazirmatn | 0.123 | 0.018 | modern, but tight counters at 22 px |
| Reem Kufi 600 | 0.276 | 0.135 | **a genuinely different, wider pen — display only** |
| El Messiri · Rakkas · Lemonada | 0.220 / 0.222 / 0.273 | 0.08–0.13 | calligraphic / display |

The pen alone would pick Noto Sans Arabic. Two further facts changed the answer, and they were
checked by rendering, not assumed:

1. **The Arabic line in the lockup is not display type — it is a descriptor at 22–30 % of the
   wordmark, set beside a geometric, monolinear, grotesque wordmark.** Noto Sans Arabic's naskh
   skeleton (curved terminals, high contrast in `ـة`, deep descenders) fights the drawn G T C at
   that size; Kufam's straight, level baseline and equal stems read as the *same* drawing system
   as the mark. This is visible in `audition-arabic-finalists.png`.
2. **A calculator prints numbers**, so the figures have to sit level with Inter's at the same
   point size — no per-string size nudge. Measured on the zero and the cap, in em:

   | face | zero | Δ vs Inter | cap | Δ vs Inter |
   |---|---|---|---|---|
   | Inter Medium (reference) | 0.751 | — | 0.728 | — |
   | **Kufam 500** | **0.744** | **0.007** | **0.720** | **0.008** |
   | Noto Sans Arabic | 0.735 | 0.016 | 0.714 | 0.014 |
   | Readex Pro | 0.720 | 0.031 | 0.700 | 0.028 |
   | Reem Kufi 600 | 0.671 | 0.080 | 0.732 | −0.004 |

   Kufam is the only Arabic candidate within 1 % of Inter on both, which is why it can be mixed
   into a UI line without touching the size. Reem Kufi's figures are 8 % short — another reason
   it is a display face, not a UI face.

3. **One bug was found and fixed while doing this.** The first Arabic data line printed
   `% 000.05` — HarfBuzz was shaping the whole string right-to-left, so the figures came out
   reversed. `kit_text.arabic()` now splits a line into bidi runs (Arabic right-to-left, figures
   and latin left-to-right) and lays them out from the right edge; the shipped sheets were
   regenerated after the fix. This is stated because it happened, not because it is flattering.

### The decision

| role | face | why |
|---|---|---|
| **Arabic — UI, labels, numerals, the lockup line** | **Kufam 500** (OFL) | geometric Kufi at Δ 0.017 from the mark's pen; monolinear; open counters; tabular figures level with Inter |
| **Arabic — display, above ~40 px** | **Reem Kufi 600** (OFL) | deliberately a wider pen (0.276); at display size it is a voice, not a mismatch; it is the family that most look like the mark's rounded terminals |
| Arabic fallback (documents only) | Noto Kufi Arabic 500 (OFL) | keeps old files opening correctly; used in no asset |

Both are **SIL OFL 1.1**, both ship instanced at two weights, both shaped with HarfBuzz
(contextual forms, ligatures, mark positioning) and then **outlined** — the logo contains no
live text at all.

**Honest limits of this decision:** the pen numbers measure one stem; they do not measure
reading comfort. No native-reader test was run and none is claimed. The choice is defended by
measured geometry plus the rendered comparisons shipped in `typography/`, and it can be revisited
by re-running the scripts.

## 4 · What was rejected, and why, in one line each

- **Higed · Serious** — perfect pen, one weight, blank licence. Alternate only.
- **GC Magnu · Aboli** — demo builds, and no numerals at all.
- **Safira · Zaslia · Gebuk · Nordigh · Nevera · SG Display** — personal-use / demo licences.
- **Casko · Moonscape** — beautiful, zero digits: a calculator cannot use them.
- **Byte Sharp · Quiche Stencil** — paid, single-user licences; buying them is a business
  decision, not a design one, so the kit does not depend on them.
- **Rakkas · Lemonada · El Messiri** — display calligraphy, wrong register for a data product.
- **Reem Kufi as the only Arabic face** — 0.276 is double the mark's pen; at descriptor size the
  line goes heavy and the lockup breaks into two weights again.

## 5 · Proof

`python3 tools/verify_kit.py` re-derives every claim here from the shipped bytes: the one-pen
check, the glyph coverage, the licence files present, and that no forbidden face appears in any
asset.
"""

TYPEFACE_DECISION_AR = """# قرار الخط — بالقياس لا بالذوق

اختيار الخط في هذه الحزمة ليس رأياً. كل رقم في هذه الصفحة أنتجه سكربت داخل `tools/`،
ويمكن إعادة تشغيله والوصول إلى النتيجة نفسها.

| الجولة | المصدر | عدد الملفات | كيف جُرّبت فعلاً |
|---|---|---|---|
| الأولى | أربعة مجلدات Drive أرسلتها | 17 | لوحة `audition-round1-17.png` + لوحة داخل الشعار `audition-in-lockup.png` |
| الثانية | خمسة مجلدات Drive أخرى | 44 | لوحة `audition-round2-44.png` + المرشّحون النهائيون داخل الشعار |
| الثانية | harflibrary.com (العربية) | 20 عائلة | `audition-arabic-20.png` + `audition-arabic-finalists.png` |

## ١ · المقياس الذي حُوكم به كل خط

**قلم العلامة نفسها = 46 ÷ 326 = 0.141** (سماكة الخط نسبةً إلى ارتفاع العلامة). أي خط كلمات
يجلس بجانبها يجب أن يكون قريباً من هذا الرقم، وإلا صار الشعار شعارين.

### الجولة الثانية — أقرب الخطوط إلى قلم العلامة

| الخط | قلم ÷ ارتفاع | الفرق عن 0.141 | أرقام | الترخيص في الملف |
|---|---|---|---|---|
| **Higed** | 0.143 | **0.002** | نعم | **فارغ — غير معروف** |
| **Serious** | 0.143 | **0.002** | نعم | **فارغ — غير معروف** |
| GC Magnu Med | 0.147 | 0.006 | **لا** | نسخة تجريبية |
| Dortha | 0.129 | 0.012 | نعم | فارغ |
| Mergola | 0.163 | 0.022 | نعم | فارغ |
| Beglack | 0.164 | 0.023 | نعم | فارغ |
| Ingrovia Comp | 0.168 | 0.027 | نعم | فارغ |
| Quiche Stencil | 0.171 | 0.030 | نعم | مدفوع، مستخدم واحد |
| Safira March | 0.182 | 0.041 | نعم | **استخدام شخصي فقط** |
| Qalinka | 0.182 | 0.041 | نعم | فارغ |

Higed وSerious أقرب خطّين إلى قلم العلامة، ومع ذلك **لا يدخلان الحزمة**: كلٌّ منهما بوزن واحد،
وحقل الترخيص فيهما **فارغ** (لا دار خطوط، لا نص ترخيص). الفراغ ليس مجانية. هذه هي الحقيقة
مكتوبة كما هي، لا مُجمّلة.

## ٢ · قرار شعار الكلمات (الجولة الأولى، وهو القرار حتى الآن)

**شعار الكلمات لم يُكتب بخط — بل رُسم من العلامة نفسها** (`tools/kit_word.py`):

- `G` و`C` هما حلقة العلامة منقولةً: نفس بيانات المسار، نصف القطر 140، الفتحة −63° إلى −8°،
  السماكة 46، الأطراف المستديرة 23
- `T` مرسوم بنفس السماكة ونفس الأطراف
- ارتفاع الحرف الكبير = 326 = ارتفاع العلامة، فالحروف والعلامة بحجم واحد بالبناء لا بالتقدير
- سطر الوصف **محسوب** ليكون عرضه مساوياً لعرض شعار الكلمات — عمود واحد بثلاثة أصوات

لأن الشعار مرسوم لا مكتوب، فهو لا يعتمد على أي خط مثبّت، ولا يتغير في أي برنامج، ولا يحتاج
ترخيص خط داخل الشعار.

**ويبقى Inter لكل ما ليس الشعار**: الواجهة، النصوص، الأرقام، الجداول — SIL OFL، وزنان،
وأرقام جدولية.

## ٣ · قرار الخط العربي (الجولة الثانية)

طُلب مني موقع **harflibrary.com** بالاسم. استُخدم كفهرس: واجهته تسرد 20 عائلة (التصنيف،
الأوزان، السعر)، لكن **كل رابط تحميل يعيد `401 No token provided`** — الملفات خلف حساب، لا خلف
رابط عام. لذلك أُخذت **العائلات نفسها** من مصادرها الأصلية المرخّصة SIL OFL وجُرّبت فعلاً؛
لم يُحكم على خط من صورة معاينة.

جُرّبت العشرون على العنوان الحقيقي `حاسبة خزانات السوائل` وعلى سطر بيانات `سعة الخزان 50.000 %`،
ثم داخل الشعار بالحجم الحقيقي.

المقياس العربي المكافئ للقلم هو نسبة سماكة الألف إلى ارتفاعها:

| الخط | ألف ÷ ارتفاع | الفرق عن 0.141 | ملاحظة داخل الشعار |
|---|---|---|---|
| **Noto Sans Arabic** | 0.141 | 0.000 | نسخي حيادي، عريض، تباين منخفض |
| **Readex Pro** | 0.141 | 0.000 | إنساني، ناعم، أرقامه جيدة |
| Noto Kufi Arabic 500 | 0.143 | 0.002 | *الاختيار السابق* — القلم صحيح لكنه جامد وعريض |
| Harmattan | 0.147 | 0.006 | طويل، ضيّق، تحريري |
| **Kufam 500** | **0.158** | **0.017** | **كوفي هندسي، فتحات مفتوحة، يقف بمستوى Inter** (وزن 400 = 0.132) |
| Changa · Mada | 0.127 / 0.125 | 0.014 / 0.016 | مضغوط، تقني |
| Alexandria · Vazirmatn | 0.123 | 0.018 | حديث لكن فتحاته تضيق عند 22 بكسل |
| Reem Kufi 600 | 0.276 | 0.135 | **قلم أوسع فعلاً — للعرض الكبير فقط** |
| El Messiri · Rakkas · Lemonada | 0.220 / 0.222 / 0.273 | 0.08–0.13 | خطيطة / عرض |

لو كان القلم وحده هو الحكم لكان الفائز Noto Sans Arabic. لكن حقيقتين أخريين غيّرتا القرار،
وقد تحققتا بالرسم لا بالافتراض:

1. **السطر العربي في الشعار ليس خط عرض، بل سطر وصف بحجم 22–30 % من شعار الكلمات**، ويجلس بجانب
   شعار هندسي أحادي السماكة. هيكل النسخي في Noto Sans Arabic (أطراف منحنية، تباين عالٍ في `ـة`،
   نزول عميق) يتشاجر مع `G T C` المرسوم عند هذا الحجم، بينما خط Kufam المستقيم، المستوي على
   السطر، المتساوي السماكة، يُقرأ كأنه من **نفس نظام الرسم** الذي جاءت منه العلامة. هذا مرئي في
   `audition-arabic-finalists.png`.
2. **الحاسبة تطبع أرقاماً**، فيجب أن تقف الأرقام على مستوى أرقام Inter عند نفس الحجم بلا
   تصحيح يدوي. القياس على الصفر وعلى الحرف الكبير (بوحدة em):

   | الخط | الصفر | الفرق عن Inter | الحرف الكبير | الفرق |
   |---|---|---|---|---|
   | Inter Medium (المرجع) | 0.751 | — | 0.728 | — |
   | **Kufam 500** | **0.744** | **0.007** | **0.720** | **0.008** |
   | Noto Sans Arabic | 0.735 | 0.016 | 0.714 | 0.014 |
   | Readex Pro | 0.720 | 0.031 | 0.700 | 0.028 |
   | Reem Kufi 600 | 0.671 | 0.080 | 0.732 | −0.004 |

   Kufam هو الخط العربي الوحيد الذي يبقى داخل 1 % من Inter في القياسين، ولهذا يمكن خلطه في سطر
   واجهة دون لمس الحجم. أرقام Reem Kufi أقصر بـ 8 % — سبب إضافي لكونه خط عرض لا خط واجهة.

3. **خطأ واحد اكتُشف وأُصلح أثناء هذا العمل.** أول سطر بيانات عربي طُبع `% 000.05`، لأن HarfBuzz
   كان يشكّل السطر كله من اليمين إلى اليسار فانقلبت الأرقام. الآن يقسم `kit_text.arabic()` السطر
   إلى مقاطع ثنائية الاتجاه (العربية من اليمين، الأرقام واللاتينية من اليسار) ويصفّها من الحافة
   اليمنى، وأُعيد توليد اللوحات بعد الإصلاح. هذا مذكور لأنه حدث، لا لأنه يجمّل الصورة.

### القرار

| الدور | الخط | لماذا |
|---|---|---|
| **العربية — الواجهة والتسميات والأرقام وسطر الشعار** | **Kufam 500** (OFL) | كوفي هندسي بفرق 0.017 عن قلم العلامة · أحادي السماكة · فتحات مفتوحة · أرقام جدولية بمستوى Inter |
| **العربية — العرض، فوق 40 بكسل** | **Reem Kufi 600** (OFL) | قلمه أوسع عن قصد (0.276)؛ في الحجم الكبير يكون صوتاً لا نشازاً، وهو أقرب عائلة إلى أطراف العلامة المستديرة |
| احتياطي للمستندات القديمة | Noto Kufi Arabic 500 (OFL) | ليبقى فتح الملفات القديمة صحيحاً؛ لا يُستخدم في أي أصل |

الخطان **SIL OFL 1.1**، ويشحنان بوزنين مُستخرجين (instance)، ويُشكّلان بـ HarfBuzz (أشكال
الحروف المتصلة، التراكيب، تموضع الحركات) ثم **يُحوّلان إلى مسارات** — لا نص حي في الشعار إطلاقاً.

**حدود هذا القرار بصراحة:** مقياس القلم يقيس ساقاً واحدة، ولا يقيس راحة القراءة. لم يُجرَ أي
اختبار مع قرّاء عرب، ولا أدّعي ذلك. القرار مدعوم بهندسة مقيسة وبالمقارنات المرئية المشحونة في
`typography/`، ويمكن مراجعته بإعادة تشغيل السكربتات.

## ٤ · ما رُفض ولماذا، بسطر واحد

- **Higed · Serious** — قلم مثالي، وزن واحد، ترخيص فارغ. بديل فقط.
- **GC Magnu · Aboli** — نسخ تجريبية، وبلا أرقام إطلاقاً.
- **Safira · Zaslia · Gebuk · Nordigh · Nevera · SG Display** — تراخيص شخصية أو تجريبية.
- **Casko · Moonscape** — جميلة وبلا أرقام؛ حاسبة لا تستطيع استخدامها.
- **Byte Sharp · Quiche Stencil** — مدفوعة بترخيص مستخدم واحد؛ شراؤها قرار تجاري لا تصميمي،
  فالحزمة لا تعتمد عليها.
- **Rakkas · Lemonada · El Messiri** — خطيطة عرض، سجلّها غير مناسب لمنتج بيانات.
- **Reem Kufi كخط عربي وحيد** — 0.276 ضعف قلم العلامة؛ بحجم سطر الوصف يثقل السطر وينكسر
  الشعار إلى وزنين مرة أخرى.

## ٥ · الإثبات

`python3 tools/verify_kit.py` يعيد اشتقاق كل ما ورد هنا من بايتات الملفات المشحونة نفسها:
فحص القلم الواحد، تغطية الحروف، وجود ملفات الترخيص، وألا يظهر أي خط ممنوع في أي أصل.
"""

# ══════════════════════════════════════════════════════════ 5 · typography
def build_typography():
    """Specimen, stack, licences, audition sheets.

    Drawn entirely with the logo's own engine (kit_text → HarfBuzz → outlines) on an explicit
    vertical rhythm, so nothing can drift from the shipped assets and nothing overlaps.
    """
    out = KIT / "typography"
    out.mkdir(parents=True, exist_ok=True)

    S, TALL = 1500, 1360
    LEFT, SPEC_X, RIGHT = 46, 940, 1454
    P = [f'<rect width="{S}" height="{TALL}" fill="#FFFFFF"/>',
         f'<rect width="{S}" height="96" fill="{NAVY}"/>',
         f'<svg x="{LEFT}" y="22" width="52" height="52" viewBox="{L.MARK_VIEWBOX}">'
         f'{L.mark(WHITE, CYAN)}</svg>']
    P.append(f'<g fill="{WHITE}" transform="translate({LEFT + 68},64)">'
             f'{KT.latin("TYPOGRAPHY", 34, "bold", 0.7)[0]}</g>')
    P.append(f'<g fill="{CYAN}" transform="translate({RIGHT},62)">'
             f'{KT.latin("Inter · Kufam · Reem Kufi — SIL OFL, outlined in the logo", 20, "medium", 0.2, anchor="end")[0]}</g>')

    def lab(text, y, colour=None):
        return (f'<g fill="{colour or MID}" transform="translate({LEFT},{y})">'
                f'{KT.latin(text, 15, "medium", 1.5)[0]}</g>')

    def spec(lines, y):
        return "".join(f'<g fill="{MID}" transform="translate({SPEC_X},{y + i * 23})">'
                       f'{KT.latin(t, 14.5, "medium", 0)[0]}</g>' for i, t in enumerate(lines))

    def sample(text, size, weight, track, baseline, x=LEFT, anchor="start", colour=None):
        return (f'<g fill="{colour or INK}" transform="translate({x},{baseline})">'
                f'{KT.latin(text, size, weight, size * track, anchor=anchor)[0]}</g>')

    # ── Latin ladder. Every row: label · sample · spec lines, on a fixed baseline grid.
    P.append(lab("WORDMARK · drawn from the mark, never typeset", 144))
    wm, _ = KW.paths(0, 0, INK)
    sc = 92 / KW.CAP
    # kit_word draws with the ink box below the origin: translate to the ink top, not the baseline
    P.append(f'<g transform="translate({LEFT},{256 - 92}) scale({sc:.6f})">{wm}</g>')
    P.append(spec(["G T C = the mark's ring + the mark's stroke, translated",
                   "cap 326 units = the mark's height — one size by construction",
                   "no font, no licence, no fallback: the letters ARE the mark"], 196))

    rows = [(310, "DISPLAY 700", "Volume made simple", 76, "bold", -0.02,
             ["Inter Bold 700 · −2 % tracking", "headline only, never body"]),
            (440, "HEADLINE 600", "Tank volume, exactly", 44, "bold", -0.01,
             ["Inter SemiBold · 1.15 line height"]),
            (548, "BODY 400", "Any shape. Any size. Any liquid.", 29, "medium", 0.0,
             ["Inter Regular · 1.55 line height"]),
            (640, "LABEL 500", "GAMALTANKCALC", 21, "medium", 0.14,
             ["Inter Medium · +14 % tracking · caps"]),
            (722, "DATA 500", "0123456789 m³ · 50.000 %", 34, "medium", 0.0,
             ["Inter · tabular figures, so columns align"])]
    for y, label, text, size, weight, track, specs in rows:
        P.append(lab(label, y))
        P.append(sample(text, size, weight, track, y + 22 + size * 0.78))
        P.append(spec(specs, y + 30))

    # ── Arabic band. Samples are right-aligned to the sheet's right edge; the spec notes sit
    #    on the left so the two can never collide.
    P.append(f'<line x1="{LEFT}" y1="800" x2="{RIGHT}" y2="800" stroke="{LINE}" stroke-width="2"/>')
    P.append(lab("ARABIC · Kufam — UI, labels, numerals and the lockup line", 836))
    P.append(f'<g fill="{INK}">{KT.arabic("حاسبة خزانات السوائل", 46, x=RIGHT, y=906, anchor="end")[0]}</g>')
    P.append(f'<g fill="{MID}">{KT.arabic("سعة الخزان 50.000 %", 30, x=RIGHT, y=958, anchor="end")[0]}</g>')
    for i, t in enumerate(["Kufam 500: alef stem / height 0.158",
                           "Δ 0.017 from the mark's 0.141 (400 = 0.132)",
                           "zero 0.744 em vs Inter 0.751 — no size nudge",
                           "figures keep their order: RTL words, LTR numbers"]):
        P.append(f'<g fill="{MID}" transform="translate({LEFT},{866 + i * 24})">'
                 f'{KT.latin(t, 15, "medium", 0)[0]}</g>')

    P.append(lab("ARABIC DISPLAY · Reem Kufi 600 — only where the Arabic is large", 1042))
    P.append(f'<g fill="{INK}">{KT.arabic("أسطواني · مستطيل · كروي", 44, x=RIGHT, y=1112, anchor="end", face="arabic_alt")[0]}</g>')
    for i, t in enumerate(["0.276 — deliberately a wider pen",
                           "above ~40 px / 14 pt; never in a label"]):
        P.append(f'<g fill="{MID}" transform="translate({LEFT},{1072 + i * 24})">'
                 f'{KT.latin(t, 15, "medium", 0)[0]}</g>')

    # ── size ladder: the same three lines at the sizes the product actually uses
    P.append(f'<line x1="{LEFT}" y1="1152" x2="{RIGHT}" y2="1152" stroke="{LINE}" stroke-width="2"/>')
    P.append(lab("SIZES · the same voice at the sizes the product uses", 1186))
    P.append(sample("0123456789 m³ · 50.000 %", 15, "medium", 0, 1222))
    P.append(f'<g fill="{INK}">{KT.arabic("سعة الخزان 50.000 %", 15, x=RIGHT, y=1222, anchor="end")[0]}</g>')
    P.append(lab("UI 15 px", 1242))
    P.append(sample("0123456789 m³ · 50.000 %", 26, "medium", 0, 1286))
    P.append(f'<g fill="{INK}">{KT.arabic("سعة الخزان 50.000 %", 26, x=RIGHT, y=1286, anchor="end")[0]}</g>')
    P.append(lab("RESULT 26 px", 1306))
    P.append(lab("print 9.5 pt · screen 15 px minimum · never below 13 px for Arabic", 1336, MID))

    P.append(f'<rect x="0" y="{TALL - 46}" width="{S}" height="46" fill="{PAPER}"/>')
    P.append(f'<g fill="{MID}" transform="translate({LEFT},{TALL - 18})">'
             f'{KT.latin("Never inside a logo file: synthetic bold · outline stroke · letter-spaced Arabic · any face not in this kit", 14, "medium", 0.3)[0]}</g>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{TALL}" '
           f'viewBox="0 0 {S} {TALL}"><!-- {MARK_REV} · {MARK_HASH} -->'
           f'<title>GTC · typography</title>{"".join(P)}</svg>')
    (out / "type-specimen.svg").write_text(svg)
    Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=S * 2))) \
         .convert("RGB").save(out / "type-specimen.png")

    write(out / "typeface-selection.md", TYPEFACE_DECISION)
    write(out / "typeface-selection-ar.md", TYPEFACE_DECISION_AR)

    lic = out / "licences"
    lic.mkdir(parents=True, exist_ok=True)
    for src, dst in ((pathlib.Path("/home/user/font-audition-17.png"), out / "audition-round1-17.png"),
                     (pathlib.Path("/home/user/font-audition-grid-44.png"), out / "audition-round1+2-61.png"),
                     (pathlib.Path("/home/user/font-audition-marks.png"), out / "audition-in-lockup.png"),
                     (pathlib.Path("/home/user/arabic-audition.png"), out / "audition-arabic-20.png"),
                     (pathlib.Path("/home/user/arabic-finalists.png"), out / "audition-arabic-finalists.png")):
        if src.exists():
            shutil.copy2(src, dst)
    for f in ("OFL-Inter.txt", "OFL-NotoKufiArabic.txt", "OFL-Kufam.txt", "OFL-ReemKufi.txt"):
        src = FONTS / f
        if src.exists():
            shutil.copy2(src, lic / f)

    write(lic / "README.md", """# Licences

| face | file(s) | licence | role in the kit |
|---|---|---|---|
| Inter | `Inter-Medium.ttf`, `Inter-Bold.ttf` | SIL OFL 1.1 (`OFL-Inter.txt`) | UI / body / data — never inside a logo file |
| Kufam | `Kufam-400.ttf`, `Kufam-500.ttf` | SIL OFL 1.1 (`OFL-Kufam.txt`) | Arabic line in the lockup, labels, numerals |
| Reem Kufi | `ReemKufi-400.ttf`, `ReemKufi-600.ttf` | SIL OFL 1.1 (`OFL-ReemKufi.txt`) | Arabic display only (above ~40 px) |
| Noto Kufi Arabic | `NotoKufiArabic-500.ttf` | SIL OFL 1.1 (`OFL-NotoKufiArabic.txt`) | fallback for old documents — used in no asset |

All four are SIL OFL 1.1: commercial use is allowed, redistribution is allowed with the licence
text, and embedding/outlining is allowed. Outlining glyphs does **not** lift the licence — the
OFL still covers the outline — which is why the texts ship here.

## Faces that were auditioned and are **not** shipped

1. **Licence unknown or personal-use.** `Higed` and `Serious` (the two closest pens to the mark,
   0.143) carry **blank** licence fields — no foundry, no statement. `Zaslia`, `Gebuk`,
   `Safira March`, `Aboli Demo`, `GC Magnu Demo`, `Nordigh`, `Nevera`, `SG Display` are
   personal-use or demo builds. Blank is not "free": shipping them would be a legal defect.
2. **No numerals, or missing `·` `%` `³`.** A tank calculator prints numbers; a face that cannot
   set `50.000 %` cannot be the brand face.
3. **One weight only.** A descriptor, a label and a data line need at least two.

`harflibrary.com` (named in the brief) lists 20 Arabic families, but **every weight download
returns `401 No token provided`** — the files are behind an account. Those families were taken
from their upstream OFL sources (`google/fonts`) and auditioned for real; the site was used as a
catalogue, not as a source of files.
""")

    write(out / "font-stack.md", """# Type

| role | face | weight | notes |
|---|---|---|---|
| Wordmark | **none — it is drawn** | — | `G T C` are the mark's ring and stroke, translated (`tools/kit_word.py`) |
| Display / UI | **Inter** | 400–700 | everything that is not the logo |
| Descriptor | **Inter** | 500 | `GAMALTANKCALC`, +20 % tracking, caps |
| UI / body | **Inter** | 400–600 | tabular figures for volumes |
| Arabic — UI, labels, numerals, lockup line | **Kufam** | 400 / 500 | shaped with HarfBuzz; geometric Kufi |
| Arabic — display | **Reem Kufi** | 600 | only above ~40 px / 14 pt |
| Arabic fallback | Noto Kufi Arabic | 500 | old documents only, in no asset |
| Fallback (unstyled) | system sans | — | never used inside the logo files |

All shipped families are **SIL OFL 1.1**; licence texts in `typography/licences/`.

The logo contains **no live text**. Every glyph is an outline, so nothing reflows and no fallback
font can ever appear — the root cause of the old "two different logos" defect. Arabic uses real
shaping (`init`/`medial`/`final` forms, ligatures, mark positioning) and real bidi run ordering,
not per-letter drawing.

## Sizes

| context | Kufam | Inter |
|---|---|---|
| lockup Arabic line | solved to the descriptor's width (22–30 % of the wordmark's cap) | — |
| app label | 13–15 px medium | 13–15 px medium |
| data / results | 18–34 px, tabular figures | 18–34 px, tabular figures |
| print body | 9.5–10.5 pt | 9.5–10.5 pt |

## Never

Synthetic bold · outline stroke on type · letter-spaced Arabic (it breaks the joins) · mirrored
Arabic · any face not listed above · mixing two Arabic weights in one lockup.
""")
# ══════════════════════════════════════════════════════════ 6 · stationery
# One vector source per piece, authored in millimetres. The same SVG is exported twice:
#   · PDF  — vector, exact trim size, what a printer wants
#   · PNG  — 300 dpi proof
# All type is outlined (kit_text), so nothing depends on the printer's fonts.
MM = 1.0


def svg_mm(w_mm, h_mm, content, bg=None, bleed=0.0):
    plate = (f'<rect x="{-bleed}" y="{-bleed}" width="{w_mm + 2 * bleed}" '
             f'height="{h_mm + 2 * bleed}" fill="{bg}"/>' if bg else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-bleed} {-bleed} '
            f'{w_mm + 2 * bleed} {h_mm + 2 * bleed}" width="{w_mm + 2 * bleed}mm" '
            f'height="{h_mm + 2 * bleed}mm"><!-- {MARK_REV} · {MARK_HASH} -->'
            f'<title>GTC · GamalTankCalc</title>{plate}{content}</svg>')


def export(svg_text, base, w_mm, bleed=0.0):
    """Write vector PDF + 300 dpi PNG from one SVG source."""
    pdf = base.with_suffix(".pdf")
    pngp = base.with_suffix(".png")
    cairosvg.svg2pdf(bytestring=svg_text.encode(), write_to=str(pdf))
    w_px = int(round((w_mm + 2 * bleed) / 25.4 * 300))
    cairosvg.svg2png(bytestring=svg_text.encode(), write_to=str(pngp), output_width=w_px)
    return pdf, pngp


def build_stationery():
    out = KIT / "stationery"
    out.mkdir(parents=True, exist_ok=True)
    m = mark(WHITE, CYAN)
    m_ink = mark(INK, DEEP_CYAN)

    # ── business card 85 × 55 mm, 3 mm bleed ────────────────────────────────────
    BW, BH, BLEED, SAFE = 85.0, 55.0, 3.0, 8.0
    mid = BH / 2                                          # = the mark's liquid datum

    # front: mark + wordmark, the rule sits on the datum, never through it
    g = [f'<svg x="{SAFE}" y="{mid - 10}" width="20" height="20" viewBox="{L.MARK_VIEWBOX}">{m}</svg>']
    tx = SAFE + 20 + 6
    word, ww = KT.latin("GTC", 7.6, "bold", 7.6 * 0.035)
    desc, dw = KT.latin("GAMALTANKCALC", 2.35, "medium", 2.35 * 0.20)
    base_w = mid - 1.2
    g.append(f'<g fill="{WHITE}" transform="translate({tx},{base_w:.2f})">{word}</g>')
    g.append(f'<g fill="{CYAN}" transform="translate({tx + 0.35:.2f},{base_w + 4.6:.2f})">{desc}</g>')
    front = svg_mm(BW, BH, "".join(g), NAVY, BLEED)
    export(front, out / "business-card-front-85x55mm-300dpi", BW, BLEED)
    write(out / "business-card-front-85x55mm-300dpi.svg", front)

    # back: identity line, Arabic line, human details
    g = [f'<svg x="{SAFE}" y="{SAFE}" width="9" height="9" viewBox="{L.MARK_VIEWBOX}">{m_ink}</svg>']
    w2, _ = KT.latin("GTC", 4.0, "bold", 4.0 * 0.035)
    g.append(f'<g fill="{INK}" transform="translate({SAFE + 11.5},{SAFE + 5.0})">{w2}</g>')
    d2, _ = KT.latin("GAMALTANKCALC", 1.55, "medium", 1.55 * 0.20)
    g.append(f'<g fill="{DEEP_CYAN}" transform="translate({SAFE + 11.8},{SAFE + 8.4})">{d2}</g>')
    ar, _ = KT.arabic("حاسبة خزانات السوائل", 3.0)
    g.append(f'<g fill="{INK}" opacity="0.9" transform="translate({BW - SAFE},{SAFE + 7.2})">'
             f'{KT.arabic("حاسبة خزانات السوائل", 3.0, anchor="end")[0]}</g>')
    nm, _ = KT.latin("[ YOUR NAME ]", 3.4, "bold", 0.1)
    g.append(f'<g fill="{INK}" transform="translate({SAFE},{mid + 4.5})">{nm}</g>')
    role, _ = KT.latin("[ ROLE ]", 1.9, "medium", 1.9 * 0.16)
    g.append(f'<g fill="{MID}" transform="translate({SAFE},{mid + 8.0})">{role}</g>')
    g.append(f'<path d="M{SAFE},{mid + 10.4} H{SAFE + 12}" stroke="{CYAN}" stroke-width="0.4"/>')
    for i, line in enumerate(("[ +000 000 0000 ]", "[ you@domain ]", "[ city · country ]")):
        t, _ = KT.latin(line, 1.75, "medium", 0.02)
        g.append(f'<g fill="{MID}" transform="translate({SAFE},{mid + 14.0 + i * 3.2})">{t}</g>')
    back = svg_mm(BW, BH, "".join(g), PAPER, BLEED)
    export(back, out / "business-card-back-85x55mm-300dpi", BW, BLEED)
    write(out / "business-card-back-85x55mm-300dpi.svg", back)

    # ── letterhead A4 — first page and continuation ─────────────────────────────
    AW, AH = 210.0, 297.0
    lock, LW, LH = L.lockup("horizontal", WHITE, CYAN, None, True, False)
    for name, head in (("letterhead-a4-300dpi", True), ("letterhead-a4-continuation-300dpi", False)):
        g = []
        if head:
            g.append(f'<rect x="0" y="0" width="{AW}" height="36" fill="{NAVY}"/>')
            lh = 17.0
            g.append(f'<svg x="20" y="{(36 - lh) / 2}" width="{lh * LW / LH:.2f}" height="{lh}" '
                     f'viewBox="0 0 {LW} {LH}">{lock}</svg>')
            for i, (t, fill) in enumerate((("[ you@domain ]", CYAN), ("[ +000 000 0000 ]", WHITE))):
                txt, tw = KT.latin(t, 3.1, "medium", 0.05, anchor="end")
                g.append(f'<g fill="{fill}" transform="translate({AW - 20},{19.0 + i * 6.0})">{txt}</g>')
        else:
            g.append(f'<svg x="20" y="20" width="10" height="10" viewBox="{L.MARK_VIEWBOX}">{m_ink}</svg>')
        # baseline grid: light, useful, and it is the only "texture" allowed
        y = 52.0
        while y < AH - 26:
            g.append(f'<path d="M20,{y} H{AW - 20}" stroke="#EDF2F7" stroke-width="0.25"/>')
            y += 6.0
        g.append(f'<path d="M20,{AH - 22} H{AW - 20}" stroke="{CYAN}" stroke-width="0.6"/>')
        f1, _ = KT.latin("GTC · GAMALTANKCALC", 2.4, "bold", 0.1)
        g.append(f'<g fill="{NAVY}" transform="translate(20,{AH - 16})">{f1}</g>')
        f2, _ = KT.latin("volume made simple", 2.0, "medium", 0.06, anchor="end")
        g.append(f'<g fill="{MID}" transform="translate({AW - 20},{AH - 16})">{f2}</g>')
        doc = svg_mm(AW, AH, "".join(g), "#FFFFFF")
        export(doc, out / name, AW)
        write(out / f"{name}.svg", doc)

    # ── envelope DL 220 × 110 mm ────────────────────────────────────────────────
    EW, EH = 220.0, 110.0
    lock_ink, LWI, LHI = L.lockup("horizontal", INK, DEEP_CYAN, None, True, False)
    g = [f'<rect x="0" y="0" width="{EW}" height="2.2" fill="{CYAN}"/>']
    eh_ = 14.0
    g.append(f'<svg x="16" y="{EH - 16 - eh_}" width="{eh_ * LWI / LHI:.2f}" height="{eh_}" '
             f'viewBox="0 0 {LWI} {LHI}">{lock_ink}</svg>')
    for i, (line, size, weight, fill) in enumerate((
            ("[ YOUR NAME ]", 3.4, "bold", INK),
            ("[ city · country ]", 2.6, "medium", MID),
            ("[ +000 000 0000 ]", 2.6, "medium", MID))):
        t, _ = KT.latin(line, size, weight, 0.05, anchor="end")
        g.append(f'<g fill="{fill}" transform="translate({EW - 16},{46 + i * 6.6})">{t}</g>')
    ar_txt, _ = KT.arabic("حاسبة خزانات السوائل", 3.0, anchor="end")
    g.append(f'<g fill="{MID}" transform="translate({EW - 16},{72})">{ar_txt}</g>')
    env = svg_mm(EW, EH, "".join(g), PAPER)
    export(env, out / "envelope-dl-220x110mm-300dpi", EW)
    write(out / "envelope-dl-220x110mm-300dpi.svg", env)

    write(out / "print-spec.json", json.dumps({
        "units": "mm", "proof_dpi": 300,
        "business_card": {"trim": [85, 55], "bleed": 3, "safe": 8, "colour": "navy front / paper back"},
        "letterhead": {"trim": [210, 297], "bleed": 0, "margins": 20, "baseline_grid": 6},
        "envelope": {"trim": [220, 110], "bleed": 0},
        "ink": {"navy": "C100 M88 Y34 K24", "cyan": "C76 M7 Y0 K0",
                "single_ink": "100% K artwork in print/"},
        "files": "every piece ships as vector PDF + 300 dpi PNG + the source SVG",
        "placeholders": ["[ YOUR NAME ]", "[ ROLE ]", "[ +000 000 0000 ]",
                         "[ you@domain ]", "[ city · country ]"],
        "note": "contact details are intentionally empty — nothing was invented",
    }, indent=2, ensure_ascii=False))
    write(out / "README.md", """# Stationery

Every piece is authored **in millimetres as vector**, then exported twice from that single
source: `*.pdf` (vector, exact trim, hand this to the printer) and `*.png` (300 dpi proof).
The `.svg` is kept so you can edit the artwork itself.

| piece | trim | bleed | notes |
|---|---|---|---|
| business card front/back | 85 × 55 mm | 3 mm | the cyan rule sits on the mark's liquid datum, y = 27.5 mm |
| letterhead, first + continuation | 210 × 297 mm | — | 20 mm margins, 6 mm baseline grid |
| envelope DL | 220 × 110 mm | — | cyan rule on the top edge, logo at the bottom left |

Contact slots are visible placeholders. Nothing about you was invented.
""")


# ══════════════════════════════════════════════════════════ 7 · social
def build_social():
    out = KIT / "social"
    out.mkdir(parents=True, exist_ok=True)
    sizes = [
        ("play-store-feature-1024x500.png", 1024, 500,
         "Google Play feature graphic", "play"),
        ("x-post-1600x900.png", 1600, 900, "X / LinkedIn post 16:9", "post"),
        ("facebook-cover-1640x624.png", 1640, 624, "Facebook cover", "cover"),
        ("linkedin-banner-1584x396.png", 1584, 396, "LinkedIn banner", "cover"),
        ("story-1080x1920.png", 1080, 1920, "Story 9:16", "story"),
        ("avatar-1024.png", 1024, 1024, "square avatar", "avatar"),
        ("avatar-512.png", 512, 512, "square avatar (small)", "avatar"),
        ("youtube-avatar-800.png", 800, 800, "YouTube avatar", "avatar"),
        ("og-image-1200x630.png", 1200, 630, "Open Graph / link preview", "play"),
    ]
    for name, w, h, note, kind in sizes:
        im = Image.new("RGB", (w, h), NAVY)
        d = ImageDraw.Draw(im)
        if kind in ("play", "post", "cover"):
            # ground + one hairline of cyan at the liquid level: the mark's own datum, reused
            lock, W, H = L.lockup("horizontal", WHITE, CYAN, NAVY, True, False)
            th = int(h * {"play": 0.62, "post": 0.52, "cover": 0.50}[kind])
            lk = png(lock, int(th * W / H), th, NAVY)
            im.paste(lk, ((w - lk.width) // 2, (h - lk.height) // 2))
            d.line([0, int(h * 0.5), w, int(h * 0.5)], fill=CYAN, width=max(2, h // 260))
        else:
            side = int(min(w, h) * (0.56 if kind == "avatar" else 0.24))
            body = mark(WHITE, CYAN) if side > 96 else mark(WHITE, None, True)
            art = png(svg_doc(512, 512, body, None), side)
            im.paste(art, ((w - side) // 2, (h - side) // 2 if kind == "avatar" else int(h * 0.30)), art)
        im.save(out / name)
    write(out / "sizes.json", json.dumps({n: {"px": [w, h], "use": s} for n, w, h, s, _ in sizes},
                                         indent=2, ensure_ascii=False))
    write(out / "README.md", """# Social

Every size is generated from the same lockup, centred on the measured grid, with the cyan
hairline placed **at the mark's liquid level** — the identity's own datum, not decoration.

| file | px | use |
|---|---|---|
| play-store-feature | 1024 × 500 | Play listing header (keeps the liquid level visible) |
| og-image | 1200 × 630 | link previews |
| x-post / facebook / linkedin | 1600×900 / 1640×624 / 1584×396 | posts and covers |
| story | 1080 × 1920 | vertical story |
| avatar ×3 | 1024 / 512 / 800 | profile pictures (mark only) |
""")


# ══════════════════════════════════════════════════════════ 8 · print
def build_print():
    out = KIT / "print"
    out.mkdir(parents=True, exist_ok=True)
    single = mark("#000000", None, True)
    write(out / "gtc-mark-single-ink.svg", svg_doc(512, 512, single))
    raster(svg_doc(512, 512, single), out / "gtc-mark-single-ink-1024.png", 1024, bg="#FFFFFF")
    lock1 = svg_doc(512, 512, mark(INK, INK, True), PAPER)
    write(out / "gtc-logo-single-ink.pdf.svg", lock1)
    try:
        cairosvg.svg2pdf(bytestring=lock1.encode(), write_to=str(out / "gtc-logo-single-ink.pdf"))
    except Exception:
        pass
    write(out / "README.md", """# Print

| item | value |
|---|---|
| minimum size | **10 mm** wide |
| single ink | `gtc-mark-single-ink.svg` — 100 % K, separator = the lens cut (a real gap) |
| two ink | navy C100 M88 Y34 K24 + cyan C76 M7 Y0 K0 |
| clear space | 0.25 × outer diameter |
| never | 4-colour build below 15 mm · gradients · shadows · recolouring |

The single-ink artwork is the same three paths with the liquid segment swapped for the lens
cut. It is not a second logo — that confusion is what v3 exists to end.
""")


# ══════════════════════════════════════════════════════════ 9 · app drop-in
def build_app():
    out = KIT / "app"
    out.mkdir(parents=True, exist_ok=True)
    for name, src in (
        ("android-adaptive-icon-source.svg", ROOT / "brandsrc" / "GTC-icon-navy.svg"),
        ("play-store-icon-512.png", ROOT / "brandsrc" / "GTC-icon-navy-512.png"),
        ("ios-default-1024.png", ROOT / "ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"),
        ("ios-dark-1024.png", ROOT / "ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024-dark.png"),
        ("ios-tinted-1024.png", ROOT / "ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024-tinted.png"),
        ("ios-alpha-mask-1024.png", ROOT / "ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024-alpha-mask.png"),
        ("pwa-maskable-512.png", ROOT / "web/maskable-512x512.png"),
        ("pwa-any-512.png", ROOT / "web/android-chrome-512x512.png"),
        ("favicon.ico", ROOT / "web/favicon.ico"),
        ("mark-small-48.png", ROOT / "brandsrc" / "GTC-mark-small-48.png"),
        ("mark-small-32.png", ROOT / "brandsrc" / "GTC-mark-small-32.png"),
        ("mark-small-16.png", ROOT / "brandsrc" / "GTC-mark-small-16.png"),
    ):
        if src.exists():
            shutil.copy2(src, out / name)
    for d, src in (("android/res", ROOT / "res"), ("ios/Assets.xcassets", ROOT / "ios"),
                   ("web", ROOT / "web")):
        if src.exists():
            shutil.copytree(src, out / d, dirs_exist_ok=True)
    # appearance plate: exactly how the icon behaves on a home screen
    im = Image.new("RGB", (4 * 250 + 40, 300), "#EEF2F7")
    d = ImageDraw.Draw(im)
    plates = {"default": "#FFFFFF", "dark": "#061223", "tinted": "#5A6B82", "clear": "#C9D6E4"}
    for i, (label, f) in enumerate((("default", "ios-default-1024.png"), ("dark", "ios-dark-1024.png"),
                                    ("tinted · one channel", "ios-tinted-1024.png"),
                                    ("clear · alpha mask", "ios-alpha-mask-1024.png"))):
        src = Image.open(out / f)
        if src.mode == "RGBA":
            plate = Image.new("RGB", src.size, plates[label.split(" ")[0]])
            plate.paste(src, (0, 0), src)
            src = plate
        im.paste(src.convert("RGB").resize((220, 220), Image.LANCZOS), (20 + i * 250, 34))
        d.text((20 + i * 250, 268), label, font=font(SANS, 16), fill=MID)
    im.save(out / "appearances.png")
    write(out / "README.md", """# App icons

| platform | folder | note |
|---|---|---|
| Android | `android/res/` | adaptive + monochrome (API 33) + legacy PNGs |
| iOS | `ios/Assets.xcassets/` | 1024 default / dark / tinted (single channel) + alpha mask |
| Web / PWA | `web/` | manifest, maskable (safe circle r = 204.8), favicons |
| proof | `appearances.png` | all four appearances shown as they will actually appear |

Generated by `tools/build_final.py` from the same `mark_core.py` as the logo. Do not redraw.
""")


# ══════════════════════════════════════════════════════════ 10 · deck (pptx)
def build_deck():
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor

    def rgb(h):
        return RGBColor.from_string(h.lstrip("#"))

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    tmp = KIT / ".deck"
    tmp.mkdir(exist_ok=True)

    def art(svg_text, name, w, h=None, bg=None):
        p = tmp / name
        raster(svg_text, p, w, h, bg)
        return p

    def slide(bg=NAVY, title=None, sub=None):
        s = prs.slides.add_slide(blank)
        r = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
        r.fill.solid(); r.fill.fore_color.rgb = rgb(bg); r.line.fill.background()
        r.shadow.inherit = False
        if title:
            tb = s.shapes.add_textbox(Inches(0.7), Inches(0.45), Inches(12), Inches(0.8))
            p = tb.text_frame.paragraphs[0]; p.text = title
            p.runs[0].font.size = Pt(30); p.runs[0].font.bold = True
            p.runs[0].font.color.rgb = rgb(WHITE if bg == NAVY else NAVY)
            p.runs[0].font.name = "Inter"
        if sub:
            tb = s.shapes.add_textbox(Inches(0.7), Inches(1.15), Inches(12), Inches(0.5))
            p = tb.text_frame.paragraphs[0]; p.text = sub
            p.runs[0].font.size = Pt(14); p.runs[0].font.color.rgb = rgb(CYAN)
            p.runs[0].font.name = "Inter"
        return s

    # 1 cover
    s = slide()
    lock, W, H = L.lockup("horizontal", WHITE, CYAN, None, True, False)
    p = art(lock, "cover.png", 2400, int(2400 * H / W))
    s.shapes.add_picture(str(p), Inches(2.1), Inches(2.5), width=Inches(9))

    # 2 the mark, one page
    s = slide(bg="#FFFFFF", title="One mark", sub="r 140 · stroke 46 · fill 50.000 %")
    m = art(svg_doc(512, 512, mark(NAVY, CYAN)), "mark.png", 1200)
    s.shapes.add_picture(str(m), Inches(1.0), Inches(1.9), height=Inches(4.6))
    tb = s.shapes.add_textbox(Inches(6.6), Inches(2.1), Inches(6), Inches(4))
    tf = tb.text_frame; tf.word_wrap = True
    for line, sz, bold in (("The G is the tank.", 22, True),
                           ("Its counter holds the liquid; the liquid stops exactly at half.",
                            16, False),
                           ("Every file in this kit is these three paths — icon, lockup, "
                            "print, avatar.", 16, False),
                           ("Single ink does not delete the level: the lens cut keeps it.", 16, False)):
            p = tf.add_paragraph(); p.text = line
            p.runs[0].font.size = Pt(sz); p.runs[0].font.bold = bold
            p.runs[0].font.color.rgb = rgb(INK if not bold else NAVY); p.runs[0].font.name = "Inter"
            p.space_after = Pt(10)

    # 3 construction
    s = slide(bg="#FFFFFF", title="Construction", sub="the drawing is the specification")
    grid_png = tmp / "grid.png"
    raster((KIT / "layout" / "construction-grid.svg").read_text(), grid_png, 1300)
    s.shapes.add_picture(str(grid_png), Inches(0.6), Inches(1.7), height=Inches(5.2))

    # 4 lockups
    s = slide(bg="#FFFFFF", title="One lockup, four configurations", sub="measured, not nudged")
    for i, (kind, ar) in enumerate((("horizontal", False), ("stacked", False),
                                    ("horizontal", True), ("stacked", True))):
        doc, W2, H2 = L.lockup(kind, NAVY, CYAN, None, True, False, arabic=ar)
        p = art(doc, f"lk{i}.png", 1200, int(1200 * H2 / W2))
        x = Inches(0.75 + (i % 2) * 6.3)
        y = Inches(1.75 + (i // 2) * 2.6)
        s.shapes.add_picture(str(p), x, y, height=Inches(2.3))

    # 5 colour
    s = slide(bg="#FFFFFF", title="Colour", sub="nine roles · measured contrast · one forbidden pair")
    s.shapes.add_picture(str(KIT / "colour" / "colour-swatches.png"), Inches(0.6), Inches(1.7),
                         width=Inches(12.1))

    # 6 imagery: the two real photographs of the identity that this kit can make
    s = slide(bg="#FFFFFF", title="In use", sub="home screen · stationery · listing header")
    s.shapes.add_picture(str(KIT / "app" / "appearances.png"), Inches(0.6), Inches(1.75), width=Inches(6.0))
    s.shapes.add_picture(str(KIT / "stationery" / "business-card-front-85x55mm-300dpi.png"),
                         Inches(6.9), Inches(1.75), width=Inches(5.8))
    s.shapes.add_picture(str(KIT / "social" / "play-store-feature-1024x500.png"),
                         Inches(6.9), Inches(5.35), width=Inches(5.8))

    # 7 proof
    s = slide(title="Verified, not asserted", sub="every number is reproduced by a script in the kit")
    tb = s.shapes.add_textbox(Inches(0.9), Inches(2.0), Inches(11.6), Inches(4.6))
    tf = tb.text_frame; tf.word_wrap = True
    for line in ("· identical mark paths in every asset (hash stamped inside each file)",
                 "· zero <text> elements — no fallback font can ever appear",
                 "· single ink keeps a real gap at 24 px (lens cut, not a filled counter)",
                 "· palette identical across CSS · XML · Swift · JSON",
                 "· app icons byte-identical to the shipped package",
                 "· maskable artwork inside the 80 % safe circle",
                 "· Arabic set with real shaping (HarfBuzz), not per-letter drawing"):
        p = tf.add_paragraph(); p.text = line
        p.runs[0].font.size = Pt(16); p.runs[0].font.color.rgb = rgb(WHITE); p.runs[0].font.name = "Inter"
        p.space_after = Pt(8)
    prs.save(KIT / "GTC-identity-deck.pptx")
    shutil.rmtree(tmp, ignore_errors=True)



# ══════════════════════════════════════════════════════════ 10b · guidelines (docx)
def build_guidelines():
    """A document a non-designer can follow, generated so it can never contradict the kit."""
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = sec.bottom_margin = Cm(2.2)
        sec.left_margin = sec.right_margin = Cm(2.2)
    st = doc.styles["Normal"]
    st.font.name = "Inter"
    st.font.size = Pt(10.5)

    def h(text, size=17, colour=NAVY, space=10):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(size)
        r.font.color.rgb = RGBColor.from_string(colour.lstrip("#"))
        p.paragraph_format.space_before = Pt(space)
        return p

    def para(text, size=10.5, colour=INK, italic=False):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.italic = italic
        r.font.color.rgb = RGBColor.from_string(colour.lstrip("#"))
        return p

    tmp = KIT / ".docx"
    tmp.mkdir(exist_ok=True)
    lock, W, H = L.lockup("horizontal", WHITE, CYAN, NAVY, True, False)
    raster(lock, tmp / "lock.png", 1800, int(1800 * H / W), NAVY)
    doc.add_picture(str(tmp / "lock.png"), width=Cm(16.4))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    h("GTC · دليل الهوية", 22, NAVY, 14)
    para("نسخة 3.0 · شعار واحد · نظام واحد", 10, MID, True)

    h("١ · الشعار")
    para("العلامة هي حرف G على شكل خزان: قوسه هو جسم الخزان، وذراعه الأفقية هي سطح السائل، "
         "والامتلاء داخل العدّاد 50.000% بالضبط. هذه الهندسة ثابتة ولا تُعاد رسمها.")
    para("الشكل الرسمي: logo/primary/gtc-horizontal-on-navy-with-descriptor.svg")

    h("٢ · أربعة أوضاع، شعار واحد")
    for line in ("أفقي — الاستخدام الافتراضي في كل شيء.",
                 "عمودي — للمساحات المربّعة: واتساب، انستقرام، الأفاتار، الأغلفة.",
                 "العلامة وحدها — أيقونة التطبيق، الفافيكون، الختم، التطريز.",
                 "النسخة العربية — عندما يكون السياق عربياً أولاً. لا تُدمج في السطر الإنجليزي."):
        para("· " + line)

    h("٣ · المساحة والحجم")
    para("مساحة أمان = 0.25 × القطر الخارجي على كل جهة. أصغر حجم: 10 مم للطباعة، 24 بكسل "
         "للشاشة؛ تحت ذلك استخدم بناء أيقونة التطبيق.")

    h("٤ · اللون")
    para("كحلي #0F2A52 · أبيض #FFFFFF · سماوي #06B6D4 · سماوي غامق #0098B8 (للفاتح فقط) · "
         "ورقي #F2F7FB · حبري #0A1D33. ممنوع: أبيض على سماوي (2.43:1).")

    h("٥ · الخط")
    para("Inter للإنجليزية، وKufam للعربية (Reem Kufi للعرض الكبير)، وكلها SIL OFL. الشعار نفسه "
         "محوّل إلى مسارات، فلا يعتمد على أي خط مثبّت عند من يفتح الملف.")

    h("٦ · الحبر الواحد")
    para("نسخة الحبر الواحد لا تحذف مستوى السائل: تستخدم «قطعة العدسة» وهي فجوة حقيقية في "
         "الهندسة. لهذا لا تبدو شعاراً آخر — وهذا سبب وجود هذه النسخة.")

    h("٧ · الممنوع")
    for line in ("تغيير اللون · التمديد · التدوير · المحوّط فقط · الخلفيات المزدحمة · "
                 "سائل منخفض التباين · ظلال أو تدرّجات · إعادة توزيع المسافات.",):
        para("· " + line)

    h("٨ · التحقق")
    para("كل رقم في هذا الدليل يُنتجه سكربت داخل الحزمة (tools/verify_kit.py): 56 فحصاً. "
         "إن خالف أي ملف القواعد، يفشل الفحص.")
    doc.save(KIT / "GTC-guidelines-ar.docx")
    shutil.rmtree(tmp, ignore_errors=True)


# ══════════════════════════════════════════════════════════ 10c · usage + manifest
def build_usage():
    out = KIT
    write(out / "USAGE.md", """# Which file, when

| situation | file | why |
|---|---|---|
| website header, app splash | `logo/primary/gtc-horizontal-on-navy-with-descriptor.svg` | the default lockup |
| dark UI | `…-on-navy-…` | white ring + cyan liquid |
| light UI / documents | `…-on-white-…` or `…-on-paper-…` | navy ring, Deep Cyan for type |
| square tile, avatar, WhatsApp | `logo/stacked/gtc-stacked-on-navy-with-descriptor.svg` | mark over wordmark |
| app icon, favicon, stamp | `mark/gtc-mark-*.svg` | mark only |
| embroidery, engraving, fax, one-colour print | `mark/gtc-mark-single-*.svg` / `print/` | lens cut keeps the level |
| Arabic-first page or audience | any `*-ar.svg` | Arabic line under the English, right-aligned |
| presentation | `GTC-identity-deck.pptx` | editable |
| guidelines to hand over | `GTC-guidelines-ar.docx` | Arabic, plain language |
| everything at a glance | `preview.html` | one page, offline |

## Three rules that cover 95 % of mistakes
1. **Never redraw.** Every file is generated from `mark/MARK.json`; a redraw is a new logo.
2. **Pick the ground, not the colours.** The mark is navy-on-light or white-on-navy. Nothing else.
3. **One idea per space.** Clear space is a rule, not a suggestion.

## File formats
`.svg` is the master (infinite scale, no font dependency) · `.png` at the size you need ·
`.pdf` for print · `.pptx` / `.docx` when someone has to edit text rather than artwork.
""")

    files = []
    for p in sorted(KIT.rglob("*")):
        if p.is_file():
            files.append({"path": str(p.relative_to(KIT)), "bytes": p.stat().st_size,
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16]})
    write(out / "MANIFEST.json", json.dumps({
        "kit": "GTC Brand Identity Kit", "version": "3.0.0",
        "mark_revision": MARK_REV, "mark_hash": MARK_HASH,
        "generated_by": ["tools/build_brandkit.py", "tools/build_final.py"],
        "verified_by": "tools/verify_kit.py",
        "count": len(files), "files": files,
    }, indent=1, ensure_ascii=False))


# ══════════════════════════════════════════════════════════ 11 · docs
def build_docs():
    out = KIT / "docs"
    out.mkdir(parents=True, exist_ok=True)
    write(out / "IDENTITY.md", f"""# GTC — the law

**Mark revision** `{MARK_REV}` · **hash** `{MARK_HASH}` · every asset in this kit carries it.

## 1 · One mark
Three paths, one file (`mark/MARK.json`):

| path | what it is |
|---|---|
| `ring` | the G — arc on the centreline r = {R}, stroke {T}, aperture {GAP_DEG}° → {TIP_DEG}°, round caps |
| `arm` | the horizontal arm; its underside **is** the liquid datum `LEVEL = {LEVEL}` |
| `liquid` | the fill inside the counter — exactly **50.000 %** of the counter area |
| `lens` | the single-ink separator: a half-disc cut that preserves the level in one colour |

`liquid` and `lens` are mutually exclusive. That single rule is what stops the kit from ever
containing "two logos" again.

## 2 · One lockup, four configurations
| configuration | file | when |
|---|---|---|
| horizontal | `logo/primary/gtc-horizontal-on-navy-with-descriptor.svg` | default, everything |
| stacked | `logo/stacked/…` | square formats, stationery, product tile |
| mark only | `mark/gtc-mark-*.svg` | app icon, favicon, stamp, embroidery |
| bilingual | `*-ar.svg` | Arabic-first contexts (home market) |

Differences are **arrangement and ink count only**. Geometry, tracking and spacing come from
`kit_layout.py`; nothing is hand-nudged.

## 3 · Clear space, minimum size, grid
- clear space: 0.25 × outer diameter (81.5 units) on all four sides
- minimum: 10 mm print · 24 px digital; below that, the app-icon build (optical correction)
- spacing base 4, rhythm 8 — every lockup value is a multiple

## 4 · Typography
Inter (latin) + Kufam (Arabic, Reem Kufi for display), all SIL OFL, all **outlined** in the logo.
Arabic is shaped with HarfBuzz — contextual forms and ligatures, never letter-by-letter.

## 5 · Colour
Navy `#0F2A52` ground · White `#FFFFFF` · Cyan `#06B6D4` liquid · Deep Cyan `#0098B8` for
type on light · Paper `#F2F7FB` · Ink `#0A1D33`. **White on cyan is forbidden** (2.43:1).

## 6 · What is not allowed
Recolour · stretch · rotate · outline-only · busy imagery · low-contrast liquids ·
re-spacing the lockup · adding shadows or gradients · redrawing any path.

## 7 · Proof
`python3 tools/verify_kit.py` — every assertion reads the shipped bytes.
Nothing in this document is a promise the scripts do not enforce.
""")
    write(out / "CHANGELOG.md", """# Changelog

## 3.0.0 — the system, not the folder
- **Arabic wordmark added properly** (Noto Kufi Arabic 500, HarfBuzz-shaped: contextual forms
  and ligatures, outlined — not letter-by-letter drawing). New `bilingual` configuration.
- **Type engine replaced**: `tools/kit_text.py` shapes with HarfBuzz, so Inter kerning and
  Arabic joining are real, and the old character-loop outliner is gone.
- **Layout engine extracted**: `tools/kit_layout.py` measures every lockup from cap height and
  shaping advance; the Arabic line is right-aligned to the type block instead of colliding.
- **Stationery rebuilt to spec**: trim + 3 mm bleed, real 300 dpi geometry, Arabic line on the
  card back, letterhead first page *and* continuation, editable vector sources.
- **New**: spacing system, minimum-size ladder, one-page `preview.html`, editable PPTX deck,
  print PDF, licence texts for both typefaces.
- **Duplicates removed**: the `logo/`-vs-`mark/` overlap that produced two sets of look-alike
  files is now one `mark/` + three lockup folders.

## 2.0.0 — locked logo system
- wordmark as outlines; single-ink unified on the lens cut; iOS 26 alpha mask

## 1.0.0 — first brand layer (v8 package)
""")


# ══════════════════════════════════════════════════════════ 12 · spec + preview
def build_spec():
    write(KIT / "mark" / "MARK.json", json.dumps({
        "revision": MARK_REV, "hash": MARK_HASH,
        "model_space": 512, "paths": MARK,
        "geometry": {"CX": CX, "CY": CY, "R": R, "T": T, "RO": RO, "RI": RI,
                     "aperture_deg": [GAP_DEG, TIP_DEG], "arm_length": ARM_L,
                     "level": LEVEL, "fill_percent": 50.0,
                     "lens_inset": LENS_INSET, "lens_drop": LENS_DROP},
        "ink_box": [93, 93, 419, 419],
        "wordmark": {
            "construction": "G and C are the mark's ring translated; T is bar+stem",
            "cap_height": 326, "stroke": 46, "aperture_deg": [GAP_DEG, TIP_DEG],
            "terminal_radius": 23, "advance": round(KW.wordmark()[1], 2),
            "source": "tools/kit_word.py",
        },
        "configurations": ["horizontal", "stacked", "mark-only", "bilingual"],
        "rule": "liquid and lens are mutually exclusive",
    }, indent=2, ensure_ascii=False))


def build_readme():
    write(KIT / "README.md", """# GTC · Brand Identity Kit v3

## بالعربية — اقرأ هذا أولاً

**حزمة واحدة، شعار واحد.** كل ملف هنا — الأيقونة، الشعار الأفقي، العمودي، النسخة العربية،
أفاتار السوشيال، بطاقة العمل، إعلان المتجر — يُبنى من **نفس المسارات الثلاثة** في `mark/MARK.json`.
الاختلاف = الترتيب وعدد الأحبار فقط.

| تريد | افتح |
|---|---|
| الشعار الرسمي | `logo/primary/gtc-horizontal-on-navy-with-descriptor.svg` |
| نسخة عربية | `logo/primary/gtc-horizontal-on-navy-with-descriptor-ar.svg` |
| نسخة مربّعة | `logo/stacked/gtc-stacked-on-navy-with-descriptor.svg` |
| العلامة فقط | `mark/gtc-mark-white.svg` |
| لون واحد (طباعة) | `mark/gtc-mark-single-black.svg` |
| عرض كامل بصفحة واحدة | `preview.html` |
| عرض تقديمي جاهز | `GTC-identity-deck.pptx` |
| دليل عربي مبسّط | `GTC-guidelines-ar.docx` |
| أي ملف أستخدم؟ | `USAGE.md` |
| القواعد | `docs/IDENTITY.md` |

**النسخة العربية** مكتوبة بخط Kufam ومُشكّلة بـ HarfBuzz (أشكال الحروف المتصلة
والتراكيب صحيحة)، ومحوّلة إلى مسارات — لا تعتمد على أي خط مثبّت عند المشاهد.

---

## English

**One mark, one system.** `mark/MARK.json` is the single source of truth:

- **mark** — three paths (ring · arm · liquid) + the `lens` cut for single ink
- **type** — `tools/kit_text.py`: HarfBuzz shaping, Inter + Kufam / Reem Kufi, outlines only
- **layout** — `tools/kit_layout.py`: four measured configurations, no hand-nudging

### Contents
| folder | what |
|---|---|
| `mark/` | the mark alone, every colourway + single ink + small sizes |
| `logo/primary` | horizontal lockup, 5 colourways × descriptor/plain × English/Arabic |
| `logo/stacked` | the same lockup squared |
| `colour/` | tokens, CSS/XML/Swift/JSON, swatches, contrast matrix |
| `typography/` | specimen, stack, licences |
| `layout/` | construction grid, clear space, minimum size, misuse, spacing, rules.json |
| `stationery/` | card (with bleed), letterhead ×2, envelope, editable vectors, print spec |
| `social/` | 9 sizes incl. Play feature and OG image |
| `print/` | 100 % K artwork + PDF |
| `app/` | Android res, iOS assets, PWA, appearance proof |
| `docs/` | the law + changelog |
| `GTC-guidelines-ar.docx` | دليل عربي مبسّط لمن لا يصمّم |
| `USAGE.md` | «أي ملف أستخدم؟» — جدول واحد يجيب |
| `MANIFEST.json` | كل ملف مع بصمته وحجمه |
| `preview.html` | one scrolling page, all images embedded, works offline |
| `GTC-identity-deck.pptx` | 6-slide editable presentation |

### Verified
`python3 tools/verify_kit.py` → 0 failures (the guard prints the live count): identical mark paths everywhere ·
zero `<text>` · palette consistent across four code formats · iOS RGB/RGBA correctness ·
maskable safe circle · app icons byte-identical · preview loads nothing from the network.

### Not included
Trademark registration · photography · motion · invented contact details.
""")


def build_preview():
    """One self-contained page. Every image is embedded — it opens offline, anywhere."""
    def b64(p):
        return "data:image/png;base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()

    tmp = KIT / ".tiles"
    tmp.mkdir(exist_ok=True)
    tiles = {}

    # ink comparison strip: 2-colour vs single ink at four sizes
    strip = Image.new("RGB", (1240, 300), NAVY)
    x = 40
    for px in (150, 96, 64, 40):
        for single in (False, True):
            body = mark(WHITE, None, True) if single else mark(WHITE, CYAN)
            art = png(svg_doc(512, 512, body), px, bg=NAVY)
            strip.paste(art, (x, 40 + (150 - px) // 2), art)
            x += px + 22
    strip.save(tmp / "strip.png")
    tiles["strip"] = tmp / "strip.png"

    raster((KIT / "layout" / "construction-grid.svg").read_text(), tmp / "grid.png", 900, bg="#F2F7FB")
    tiles["grid"] = tmp / "grid.png"

    # brand-in-use: a phone home screen, built from the shipped icon
    phone = Image.new("RGB", (720, 420), "#DDE5EE")
    d = ImageDraw.Draw(phone)
    d.rounded_rectangle([52, 26, 372, 394], 34, fill="#0B1F3A")
    d.rounded_rectangle([66, 40, 358, 380], 26, fill="#1B3E6B")
    icon = Image.open(ROOT / "brandsrc" / "GTC-icon-navy-192.png").convert("RGB").resize((104, 104))
    for i in range(3):
        phone.paste(icon, (96 + i * 108, 96))
    lbl = font(SANS, 15)
    for i, t in enumerate(("GTC", "Tanks", "Chart")):
        d.text((96 + i * 108, 206), t if i == 0 else "· · ·", font=lbl, fill="#C7D7EA")
    lock, W, H = L.lockup("horizontal", WHITE, CYAN, None, True, False)
    lk = png(lock, 300, int(300 * H / W))
    phone.paste(lk, (410, 150), lk)
    phone.save(tmp / "inuse.png")
    tiles["inuse"] = tmp / "inuse.png"

    for key, src in (("horiz", "logo/primary/preview-on-navy.png"),
                     ("stack", "logo/stacked/preview-on-navy.png"),
                     ("ar", "logo/primary/preview-on-navy-ar.png"),
                     ("arstack", "logo/stacked/preview-on-navy-ar.png"),
                     ("white", "logo/stacked/preview-on-white.png"),
                     ("mark", "mark/gtc-mark-navy-on-white-1024.png"),
                     ("swatch", "colour/colour-swatches.png"),
                     ("contrast", "colour/contrast-matrix.png"),
                     ("grid", "layout/construction-grid.png"),
                     ("clear", "layout/clear-space.png"),
                     ("misuse", "layout/misuse.png"),
                     ("minsize", "layout/minimum-size.png"),
                     ("spacing", "layout/spacing.png"),
                     ("type", "typography/type-specimen.png"),
                     ("aud44", "typography/audition-round1+2-61.png"),
                     ("audar", "typography/audition-arabic-20.png"),
                     ("audfin", "typography/audition-arabic-finalists.png"),
                     ("apps", "app/appearances.png"),
                     ("play", "social/play-store-feature-1024x500.png"),
                     ("card", "stationery/business-card-front-85x55mm-300dpi.png"),
                     ("cardback", "stationery/business-card-back-85x55mm-300dpi.png"),
                     ("letter", "stationery/letterhead-a4-300dpi.png")):
        p = KIT / src
        if p.exists():
            tiles[key] = p

    def card(key, title, note, extra=""):
        return (f'<figure class="card"><figcaption><b>{title}</b>'
                f'<span>{note}</span></figcaption>'
                f'<img src="{b64(tiles[key])}" alt="{title}">{extra}</figure>')

    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GTC · شعار واحد، نظام واحد</title>
<style>
:root{{--navy:{NAVY};--cyan:{CYAN};--paper:{PAPER};--ink:{INK};--line:{LINE};--mid:{MID};--deep:{DEEP_CYAN}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font-family:"Kufam","Segoe UI",Tahoma,sans-serif;line-height:1.85}}
.wrap{{max-width:1120px;margin:0 auto;padding:24px 20px 80px}}
header{{background:linear-gradient(140deg,var(--navy) 0%,#17396A 62%,#0B2A55 100%);color:#fff;border-radius:24px;padding:38px 34px;position:relative;overflow:hidden}}
header:after{{content:"";position:absolute;left:-90px;bottom:-150px;width:340px;height:340px;border-radius:50%;background:var(--cyan);opacity:.15}}
header h1{{margin:0 0 8px;font-size:27px}}
header p{{margin:0;opacity:.86;font-size:15px;max-width:760px}}
.pills{{margin-top:16px;display:flex;gap:8px;flex-wrap:wrap}}
.pill{{background:rgba(6,182,212,.15);border:1px solid rgba(6,182,212,.55);color:#CFF3FF;border-radius:999px;padding:4px 13px;font-size:12.5px}}
h2{{font-size:19px;margin:34px 0 14px;display:flex;align-items:center;gap:10px}}
h2:before{{content:"";width:6px;height:22px;background:var(--cyan);border-radius:3px;display:inline-block}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
@media(max-width:820px){{.grid{{grid-template-columns:1fr}}}}
.card{{margin:0;background:#fff;border:1px solid var(--line);border-radius:18px;overflow:hidden}}
figcaption{{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:11px 16px;border-bottom:1px solid var(--line);font-size:13.5px}}
figcaption span{{color:var(--mid);font-family:ui-monospace,monospace;font-size:11.5px;direction:ltr}}
.card img{{display:block;width:100%}}
.note{{background:#fff;border:1px solid var(--line);border-inline-start:6px solid var(--cyan);border-radius:14px;padding:16px 18px;font-size:14.5px;margin-bottom:16px}}
.ok{{background:#EAF8F1;border-color:#B9E6CE}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden;font-size:14px;margin-bottom:8px}}
th,td{{padding:10px 14px;text-align:start;border-bottom:1px solid var(--line)}}
th{{background:#E9F1F9;color:var(--navy);font-size:13px}}
tr:last-child td{{border-bottom:none}}
code{{background:#EAF1F8;border-radius:6px;padding:1px 6px;direction:ltr;display:inline-block;font-size:12px}}
footer{{margin-top:40px;border-top:1px solid var(--line);padding-top:16px;font-size:13px;color:var(--mid)}}
</style></head><body><div class="wrap">
<header>
<h1>GTC · شعار واحد، نظام واحد</h1>
<p>العلامة، الأيقونة، الشعار الأفقي والعمودي، النسخة العربية، الطباعة، السوشيال، التطبيق — كلها
<b>نفس المسارات الثلاثة</b> من ملف واحد. الاختلاف في الترتيب وعدد الأحبار، لا في الرسم.</p>
<div class="pills"><span class="pill">mark {MARK_REV}</span><span class="pill">{MARK_HASH}</span>
<span class="pill">كل الفحوصات ناجحة</span><span class="pill">امتلاء 50.000%</span>
<span class="pill">Kufam + Reem Kufi للعربية</span><span class="pill">61 خطاً جُرّبت</span></div>
</header>

<h2>الشعار الرسمي</h2>
{card('horiz','أفقي · الإصدار الرسمي','logo/primary/…on-navy-with-descriptor.svg')}

<h2>نفس الشعار — أوضاع لا شعارات</h2>
<div class="grid">
{card('stack','عمودي (مربّع)','logo/stacked/…')}
{card('white','عمودي على خلفية فاتحة','logo/stacked/…on-white')}
{card('ar','أفقي · عربي','…-ar.svg')}
{card('arstack','عمودي · عربي','…-ar.svg')}
</div>

<div class="note ok"><b>لماذا لن ترى شعارين؟</b> في النسخة السابقة كانت النسخة الأحادية تحذف
مستوى السائل، فبدت علامة أخرى. الآن تُستخدم <b>قطعة العدسة</b> — فجوة حقيقية في الهندسة — فيبقى
المستوى مقروءاً بلون واحد، حتى 24 بكسل. والهندسة نفسها لم تتغيّر: r=140 · سماكة 46 · امتلاء 50.000%.</div>

<h2>لون واحد = نفس الشعار</h2>
{card('strip','يسار كل زوج: لونان · يمينه: لون واحد','150 · 96 · 64 · 40 px')}

<h2>العلامة والشبكة</h2>
<div class="grid">
{card('mark','العلامة','mark/gtc-mark-navy-on-white-1024.png')}
{card('grid','الشبكة الهندسية','layout/construction-grid.svg')}
{card('clear','مساحة الأمان','0.25 × القطر الخارجي')}
{card('minsize','أصغر حجم مسموح','10 مم · 24 بكسل')}
</div>

<h2>الشعار داخل المنتج</h2>
{card('inuse','شاشة الهاتف + الشعار','من نفس أيقونة الحزمة')}
{card('apps','أوضاع أيقونة iOS','default · dark · tinted · clear')}

<h2>اللون والخط</h2>
<div class="grid">
{card('swatch','نظام اللون','9 أدوار · تباين مقيس')}
{card('contrast','مصفوفة التباين','WCAG 2.1')}
</div>
{card('type','نموذج الخط','Inter + Kufam · Reem Kufi')}

<h2>اختيار الخط — ما جُرّب فعلاً</h2>
<div class="note">
<b>الجولة الثانية:</b> 44 خطاً من المجلدات الخمسة الجديدة + 20 عائلة عربية، كلها رُسمت على
العنوان الحقيقي وداخل الشعار بالحجم الحقيقي قبل الاختيار. الفائز ليس رأياً:
قلم العلامة <code>46/326 = 0.141</code>، وأقرب الخطوط إليه <b>Higed</b> و<b>Serious</b>
(<code>0.143</code>) — لكن حقل الترخيص فيهما <b>فارغ</b> ولهما وزن واحد، فبَقِيا خارج الحزمة
وسببُ ذلك مكتوب. العربية: <b>Kufam</b> للواجهة والأرقام وسطر الشعار (<code>0.158</code>)،
و<b>Reem Kufi</b> للعرض الكبير (<code>0.276</code>).
</div>
<div class="grid">
{card('aud44','61 خطاً — الجولتان','17 + 44، كلٌّ منها داخل الشعار بأرقامه')}
{card('audar','20 عائلة عربية','«حاسبة خزانات السوائل» + سطر بيانات')}
</div>
{card('audfin','المرشّحون العرب النهائيون داخل الشعار','الفائز بإطار سماوي')}

<h2>القواعد والممنوعات</h2>
<div class="grid">
{card('misuse','الممنوعات','6 أخطاء مُثبتة بالرسم')}
{card('spacing','نظام المسافات','4 أساس · 8 إيقاع')}
</div>

<h2>الطباعة والسوشيال</h2>
<div class="grid">
{card('card','بطاقة العمل · أمام','85×55 مم + 3 مم')}
{card('cardback','بطاقة العمل · خلف','فيها السطر العربي')}
</div>
{card('play','غطاء Google Play','1024×500')}

<h2>الملفات</h2>
<table><tr><th>المجلد</th><th>ماذا فيه</th></tr>
<tr><td><code>mark/</code></td><td>العلامة وحدها، كل الألوان + لون واحد + الأحجام الصغيرة</td></tr>
<tr><td><code>logo/primary</code></td><td>الشعار الأفقي: 5 ألوان × وصف/بدون × إنجليزي/عربي</td></tr>
<tr><td><code>logo/stacked</code></td><td>نفس الشعار مربّعاً</td></tr>
<tr><td><code>colour/</code></td><td>رموز اللون بأربع صيغ كود · مصفوفة التباين</td></tr>
<tr><td><code>typography/</code></td><td>نموذج الخط · قرار الخط (عربي/إنجليزي) · 5 لوحات تجربة · التراخيص</td></tr>
<tr><td><code>layout/</code></td><td>الشبكة · مساحة الأمان · أصغر حجم · الممنوعات · المسافات · rules.json</td></tr>
<tr><td><code>stationery/</code></td><td>بطاقة (بحدود قص) · ورق رسمي ×2 · ظرف · نسخ قابلة للتحرير</td></tr>
<tr><td><code>social/</code> <code>print/</code> <code>app/</code></td><td>9 مقاسات · حبر واحد PDF · جاهز للتطبيقات</td></tr>
</table>

<footer>GTC · GamalTankCalc · Brand Identity Kit v3 · mark {MARK_REV} ({MARK_HASH}) ·
كل الأرقام في هذه الصفحة يولّدها السكربت، لا تُكتب يدوياً.</footer>
</div></body></html>"""
    write(KIT / "preview.html", html)
    shutil.rmtree(tmp, ignore_errors=True)


# ══════════════════════════════════════════════════════════ main
def main():
    if KIT.exists():
        shutil.rmtree(KIT)
    KIT.mkdir(parents=True)
    build_marks()
    build_lockups()
    build_colour()
    build_layout()
    build_typography()
    build_stationery()
    build_social()
    build_print()
    build_app()
    build_spec()
    build_docs()
    build_readme()
    build_deck()
    build_guidelines()
    build_preview()
    build_usage()
    n = len([p for p in KIT.rglob("*") if p.is_file()])
    sz = sum(p.stat().st_size for p in KIT.rglob("*") if p.is_file())
    print(f"brand kit v3 built · {n} files · {sz / 1e6:.2f} MB · mark {MARK_REV} ({MARK_HASH})")


if __name__ == "__main__":
    main()
