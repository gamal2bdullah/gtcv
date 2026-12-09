#!/usr/bin/env python3
"""
GTC · the wordmark is the mark, repeated.

Seventeen market fonts were auditioned (sheets: /home/user/font-audition.png). Every one fails
the same measurable test: the mark's stroke is 46 against a 326 body (0.141), while a display
face's stem runs 0.175–0.261 of the cap height. Side by side the wordmark is 25–85 % heavier
than the mark — two pens, two logos.

So G and C *are* the mark's ring, translated. Not redrawn, not approximated: the same path
data, moved. T is drawn from the same stroke, the same round terminal and the same cap height.

  cap height   326        = the mark's own height (ink box 93…419)
  stroke        46        = the ring's stroke, unchanged
  aperture  −63° → −8°    = the mark's aperture, unchanged
  terminals  r = 23       = the ring's round caps, unchanged
"""
import re

from mark_core import T, RO, MARK, LEVEL, GAP_DEG, TIP_DEG

CAP = 2 * RO                      # 326  (the mark's full height, stroke included)
S = T                             # 46
INK_TOP = S / 2                   # the ring's stroke means ink starts at S/2, not at 0
INK_BOTTOM = CAP - S / 2
INK_ORIGIN = 93.0                 # the mark's ink box starts here in model space


def _translate(path_d, dx, dy):
    """Move canonical path data. Handles M/L/H/V/A/Z (what mark_core emits)."""
    def num(v):
        return f"{float(v) + 0:.2f}"
    out = []
    for cmd, args in re.findall(r"([MLHAVZ])\s*([^MLHAVZ]*)", path_d):
        a = [t for t in re.split(r"[\s,]+", args.strip()) if t]
        if cmd in "ML":
            pts = [f"{float(a[i]) + dx:.2f},{float(a[i + 1]) + dy:.2f}" for i in range(0, len(a), 2)]
            out.append(cmd + " ".join(pts))
        elif cmd == "H":
            out.append("H" + " ".join(f"{float(v) + dx:.2f}" for v in a))
        elif cmd == "V":
            out.append("V" + " ".join(f"{float(v) + dy:.2f}" for v in a))
        elif cmd == "A":
            vals = [float(v) for v in a]
            out.append(f"A{vals[0]:.2f},{vals[1]:.2f} {vals[2]:.0f} {vals[3]:.0f} {vals[4]:.0f} "
                       f"{vals[5] + dx:.2f},{vals[6] + dy:.2f}")
        else:
            out.append(cmd)
    return "".join(out)


def g_letter(x=0.0, y=0.0):
    """G = the mark's ring + the mark's arm, translated. Literally.
    y is the TOP of the ink box (not a font baseline)."""
    dx, dy = x - INK_ORIGIN, y - INK_ORIGIN
    return [(_translate(MARK["ring"], dx, dy), "stroke"),
            (_translate(MARK["arm"], dx, dy), "fill")]


def c_letter(x=0.0, y=0.0):
    """C = the mark's ring alone, translated."""
    dx, dy = x - INK_ORIGIN, y - INK_ORIGIN
    return [(_translate(MARK["ring"], dx, dy), "stroke")]


def t_letter(x=0.0, y=0.0):
    """T = bar + stem, same stroke, same round terminals, ink box 326 tall."""
    half = CAP * 0.335
    bar = y + S / 2
    return [(f"M{x - half:.2f},{bar:.2f} H{x + half:.2f}", "stroke"),
            (f"M{x:.2f},{bar:.2f} V{y + CAP - S / 2:.2f}", "stroke")]


def wordmark(x=0.0, y=0.0, tracking=None):
    """
    G T C on one baseline. Returns ([(d, kind)], advance).
    Sidebearings are S/2 (half the stroke) — the same optical margin the ring's round cap
    already implies, so the wordmark has no visible padding problem at any size.
    """
    gap = CAP * 0.09 if tracking is None else tracking
    sb = S / 2
    x0 = x + sb
    out = g_letter(x0, y)
    t_x = x0 + CAP + gap + CAP * 0.335          # T centred over its own bar width
    out += t_letter(t_x, y)
    c_x = t_x + CAP * 0.335 + gap              # C's ink-box left edge
    out += c_letter(c_x, y)
    advance = (c_x + CAP + sb) - x
    return out, advance


def paths(x=0.0, y=0.0, ink="#FFFFFF", tracking=None):
    shapes, adv = wordmark(x, y, tracking)
    body = []
    for d, kind in shapes:
        if kind == "stroke":
            body.append(f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="{S}" '
                        f'stroke-linecap="round"/>')
        else:
            body.append(f'<path d="{d}" fill="{ink}"/>')
    return "".join(body), adv


if __name__ == "__main__":
    s, a = wordmark()
    print(f"paths={len(s)} advance={a:.1f} cap={CAP} stroke={S}")
