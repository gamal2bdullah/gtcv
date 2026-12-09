#!/usr/bin/env python3
"""
GTC · one mark, four configurations, one geometry.

The lockup is *measured*, never nudged. Every relationship below is derived from the mark's
own numbers (R=140, T=46, ink box 93…419) and from the letterforms that are actually drawn
(cap height, x-height, shaping advance), so the drawing that ships is the drawing the rules
describe.

  u   = R / 2 = 70          mark unit
  y   = ink box height / 2  the mark's visual centre (exactly CY)
  arms are set by optical area, not by bounding boxes
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from mark_core import CY, R, T, LEVEL, RO, RI, MARK, MARK_REV, MARK_HASH  # noqa: E402
import kit_text as KT  # noqa: E402
import kit_word as KW  # noqa: E402

# ── palette (unchanged from v8 — the mark and its colour are frozen) ────────────
NAVY, WHITE, CYAN, PAPER, INK = "#0F2A52", "#FFFFFF", "#06B6D4", "#F2F7FB", "#0A1D33"
DEEP_CYAN, MID, LINE = "#0098B8", "#5A6B82", "#DCE5EF"

INK_BOX = (93.0, 93.0, 419.0, 419.0)      # measured: outer ring + arm tip
MARK_W = INK_BOX[2] - INK_BOX[0]          # 326
MARK_H = INK_BOX[3] - INK_BOX[1]          # 326
MARK_VIEWBOX = "93 93 326 326"            # crop the model down to its ink


def mark(body_ink, liquid_ink=None, single_ink=False):
    """The one mark renderer. single_ink swaps the liquid for the lens cut (real gap)."""
    ring = (f'<path d="{MARK["ring"]}" fill="none" stroke="{body_ink}" stroke-width="{T}" '
            f'stroke-linecap="round"/>')
    arm = f'<path d="{MARK["arm"]}" fill="{body_ink}"/>'
    if single_ink or liquid_ink is None:
        return ring + arm + f'<path d="{MARK["lens"]}" fill="{body_ink}"/>'
    return ring + arm + f'<path d="{MARK["liquid"]}" fill="{liquid_ink}"/>'


def svg_doc(w, h, content, bg=None, bleed=0):
    plate = (f'<rect x="{-bleed}" y="{-bleed}" width="{w + 2 * bleed}" height="{h + 2 * bleed}" '
             f'fill="{bg}"/>' if bg else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}"><!-- {MARK_REV} · {MARK_HASH} -->'
            f'<title>GTC · GamalTankCalc</title>{plate}{content}</svg>')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def raster(svg_text, path, w, h=None, bg=None, dpi=None):
    import cairosvg
    path.parent.mkdir(parents=True, exist_ok=True)
    kw = {}
    if dpi:
        kw["parent_width"] = None
    cairosvg.svg2png(bytestring=svg_text.encode(), write_to=str(path),
                     output_width=int(w), output_height=int(h or w), background_color=bg)
    return path


# ─────────────────────────────────────────────────────────── the four configurations
# English first (the mark's own language), Arabic as a second, equal configuration.
# Nothing here is a different logo: same mark, same wordmark, same rules.
CONFIGS = {
    "horizontal": "mark · GTC · GAMALTANKCALC  →  one line, descriptor set to the cap height",
    "stacked": "the same lockup squared for avatars, stationery and product tiles",
    "mark-only": "the mark alone — app icons, favicons, stamps, embroidery",
    "bilingual": "Arabic lines beneath the English — for the home market, never mixed inline",
}


def secondary_ink(ink, liquid, ground, single_ink):
    """The descriptor's colour: the liquid colour, unless that would be invisible."""
    if single_ink:
        return ink
    if liquid is None:
        return ink
    if ground and liquid == ground:
        return ink
    return liquid


def lockup(kind, ink=WHITE, liquid=CYAN, ground=None, descriptor=True, single_ink=False,
           arabic=False, arabic_line="حاسبة خزانات السوائل"):
    """
    Measured lockups. All spacing comes from:
      ms   mark size          cap   Inter cap height at title size
      gap  mark→type gap      desc  descriptor size (cap-relative, 0.478 × title)
    """
    body = mark(ink, liquid, single_ink=single_ink)
    sec_ink = secondary_ink(ink, liquid, ground, single_ink)
    title_px = 200
    cap = title_px                                       # the wordmark IS the mark, so cap = size
    word, ww0 = KW.paths(0, 0, ink)                      # G T C, drawn from the mark
    title_scale = title_px / KW.CAP
    ww = ww0 * title_scale
    # descriptor solved to the wordmark's width — one column edge, measured not guessed
    _probe_px = 100
    _probe_w = KT.measure("GAMALTANKCALC", _probe_px, "medium", _probe_px * 0.20)
    desc_px = max(15, int(round(_probe_px * ww / _probe_w))) if descriptor else 0
    desc_drop = title_px * 0.46               # baseline-to-baseline, optically checked
    desc, dw = ((KT.latin("GAMALTANKCALC", desc_px, "medium", desc_px * 0.20)
                 if descriptor else ("", 0.0)))
    ar_px = round(title_px * 0.30)
    ar, aw = (KT.arabic(arabic_line, ar_px) if arabic else ("", 0.0))
    # Arabic is a second voice, not a shouting one: solve its size so the two secondary
    # lines share the same optical width (measured, not eyeballed)
    if arabic and descriptor and aw > 0 and dw > 0:
        ar_px = round(ar_px * dw / aw)
        ar, aw = KT.arabic(arabic_line, ar_px)

    if kind == "horizontal":
        ms = 300
        margin = 44                     # the block is taller than the mark with Arabic
        gap = 54
        # the type column is ruled by the drawn wordmark (3 caps wide), and the descriptor /
        # Arabic lines right-align to that same edge — one column, three voices
        type_w = max(ww, dw)
        # type block height, measured from the real baselines:
        #   cap top → GTC baseline → descriptor baseline → Arabic baseline → its descender
        last_base = desc_drop if descriptor else 0.0
        if arabic:
            last_base += ar_px * 1.55
            type_h = cap + last_base + ar_px * 0.34
        elif descriptor:
            type_h = cap + last_base + desc_px * 0.10   # GAMALTANKCALC has no descenders
        else:
            type_h = cap
        ink_h = max(ms, type_h)
        W = int(round(margin + ms + gap + type_w + margin))
        H = int(round(ink_h + 2 * margin))
        base = (H - type_h) / 2 + cap               # baseline of G T C
        mark_y = (H - ms) / 2
        g = [f'<svg x="{margin}" y="{mark_y:.1f}" width="{ms}" height="{ms}" '
             f'viewBox="{MARK_VIEWBOX}">{body}</svg>']
        tx = margin + ms + gap
        # kit_word draws with the baseline at y = 0 and the caps above it (ink ∈ [−CAP, 0]),
        # so scaling and translating to the baseline needs no extra offset.
        g.append(f'<g transform="translate({tx:.2f},{base - cap:.3f}) scale({title_scale:.6f})">'
                 f'{word}</g>')
        y_line = base
        if descriptor:
            y_line = base + desc_drop
            g.append(f'<g fill="{sec_ink}" transform="translate({tx + desc_px * 0.05:.2f},'
                     f'{y_line:.2f})">{desc}</g>')
        if arabic:
            g.append(f'<g fill="{ink}" opacity="0.92" transform="translate({tx + type_w},'
                     f'{y_line + ar_px * 1.55:.2f})">'
                     f'{KT.arabic(arabic_line, ar_px, anchor="end")[0]}</g>')
        return svg_doc(W, H, "".join(g), ground), W, H

    if kind == "stacked":
        ms, top, gap = 340, 66, 54
        base = top + ms + gap + cap
        y_line = base
        last = base
        if descriptor:
            y_line = base + desc_drop
            last = y_line + desc_px * 0.10        # no descenders in GAMALTANKCALC
        if arabic:
            y_ar = (y_line if descriptor else base) + ar_px * 1.55
            last = y_ar + ar_px * 0.34
        W = int(round(max(ms, ww, dw) + 2 * 60))
        H = int(round(last + top))
        g = [f'<svg x="{(W - ms) / 2}" y="{top}" width="{ms}" height="{ms}" '
             f'viewBox="{MARK_VIEWBOX}">{body}</svg>']
        word_c, ww_c = KW.paths(0, 0, ink)
        g.append(f'<g transform="translate({W / 2:.2f},{base - cap:.2f}) scale({title_scale:.6f}) '
                 f'translate({-ww_c / 2:.2f},0)">{word_c}</g>')
        if descriptor:
            g.append(f'<g fill="{sec_ink}" transform="translate({W / 2},{y_line:.2f})">'
                     f'{KT.latin("GAMALTANKCALC", desc_px, "medium", desc_px * 0.20, anchor="middle")[0]}</g>')
        if arabic:
            g.append(f'<g fill="{ink}" opacity="0.92" transform="translate({W / 2},'
                     f'{(y_line if descriptor else base) + ar_px * 1.55:.2f})">'
                     f'{KT.arabic(arabic_line, ar_px, anchor="middle")[0]}</g>')
        return svg_doc(W, H, "".join(g), ground), W, H

    raise ValueError(kind)
