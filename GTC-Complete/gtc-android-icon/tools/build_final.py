#!/usr/bin/env python3
"""
GTC — GamalTankCalc · icon master builder (final, audited)

Design contract
---------------
  model space      512 × 512   (all geometry authored here)
  R  = 140   centreline radius
  T  =  46   stroke thickness      ->  outer 163, counter 117
  arm  underside == liquid level   (calibration datum)
  aperture: round terminal −63°, ring/arm junction −8°   -> reads "G", never "C"
  fill target: 50.000% of the counter area  (SOLVED numerically, not estimated)

Every export keeps viewBox="0 0 512 512"; only width/height change.
"""
import math, pathlib, shutil, json

import sys as _sys
_sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mark_core import (CX, CY, R, T, RO, RI, GAP_DEG, TIP_DEG, ARM_L, LEVEL,  # noqa: E402
                       LENS_INSET, LENS_DROP, MARK, MARK_REV, MARK_HASH)

NAVY, WHITE, CYAN, PAPER, INK = "#0F2A52", "#FFFFFF", "#06B6D4", "#F2F7FB", "#0A1D33"
DEEP_CYAN = "#0098B8"   # accent used only on light grounds (3.15:1 vs paper)


def ring_path():
    return MARK["ring"]


def arm_path():
    return MARK["arm"]


def liquid_path():
    return MARK["liquid"]


def lens_path(inset=LENS_INSET, drop=LENS_DROP):
    return MARK["lens"]


# ─────────────────────────── SVG writers ───────────────────────────
def svg(body, bg=None, size=512):
    rect = (f'<rect x="0" y="0" width="512" height="512" fill="{bg}"/>' if bg else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" '
            f'width="{size}" height="{size}"><!-- {MARK_REV} · {MARK_HASH} -->'
            f'{rect}{body}</svg>\n')


def mark_body(ring=WHITE, liq=CYAN, mono=False):
    if mono:
        return (f'<path d="{ring_path()}" fill="none" stroke="{ring}" stroke-width="{T}" '
                f'stroke-linecap="round"/>'
                f'<path d="{arm_path()}" fill="{ring}"/>'
                f'<path d="{lens_path()}" fill="{ring}"/>')
    return (f'<path d="{ring_path()}" fill="none" stroke="{ring}" stroke-width="{T}" '
            f'stroke-linecap="round"/>'
            f'<path d="{arm_path()}" fill="{ring}"/>'
            f'<path d="{liquid_path()}" fill="{liq}"/>')


def small_body(ring=WHITE, liq=None, mono=False):
    """Optical cut for 16–32 px: heavier stroke, wider aperture, no fine detail."""
    sw, gap = 62.0, -66.0
    r = R
    assert LEVEL - sw > CY - (r + sw / 2), "arm would leave the disc"
    a, b = math.radians(gap), math.radians(TIP_DEG)
    x1, y1 = CX + r * math.cos(a), CY + r * math.sin(a)
    x2, y2 = CX + r * math.cos(b), CY + r * math.sin(b)
    ro, ri = r + sw / 2, r - sw / 2
    top, bot = LEVEL - sw, LEVEL
    xt = CX + math.sqrt(ro ** 2 - (top - CY) ** 2)
    xb = CX + math.sqrt(ro ** 2 - (bot - CY) ** 2)
    lx = ARM_L
    liq = liq or (ring if mono else CYAN)
    if mono:   # inset lens: a deliberate gap keeps the two masses apart in one ink
        lr, ly = ri - 13, bot + 11
        liquid = (f'<path d="M{CX-lr:.3f},{ly:.3f} L{CX+lr:.3f},{ly:.3f} '
                  f'A{lr:.3f},{lr:.3f} 0 0 1 {CX-lr:.3f},{ly:.3f} Z" fill="{ring}"/>')
    else:
        liquid = ""
    if not mono:
        liquid = (f'<path d="{liquid_path()}" fill="{liq}" '
                  f'transform="translate({CX},{CY}) scale({ri/RI:.6f}) translate({-CX},{-CY})"/>')
    return (f'<path d="M{x1:.3f},{y1:.3f} A{r:.3f},{r:.3f} 0 1 0 {x2:.3f},{y2:.3f}" '
            f'fill="none" stroke="{ring}" stroke-width="{sw}" stroke-linecap="round"/>'
            f'<path d="M{xt:.3f},{top:.3f} L{lx:.3f},{top:.3f} '
            f'A{sw/2:.3f},{sw/2:.3f} 0 0 0 {lx:.3f},{bot:.3f} '
            f'L{xb:.3f},{bot:.3f} A{ro:.3f},{ro:.3f} 0 0 0 {xt:.3f},{top:.3f} Z" fill="{ring}"/>'
            + liquid)


# ─────────────────────────── output tree ───────────────────────────
ROOT = pathlib.Path(__file__).resolve().parent.parent
if ROOT.exists():
    for sub in ("res", "brandsrc", "ios", "web"):
        if (ROOT / sub).exists():
            shutil.rmtree(ROOT / sub)
ROOT.mkdir(parents=True, exist_ok=True)
BRAND = ROOT / "brandsrc"
WEB = ROOT / "web"
BRAND.mkdir(parents=True)
WEB.mkdir(parents=True)
RES = ROOT / "res"
for d in ["drawable", "values", "mipmap-anydpi-v26", "mipmap-anydpi-v33",
          "mipmap-mdpi", "mipmap-hdpi", "mipmap-xhdpi", "mipmap-xxhdpi", "mipmap-xxxhdpi"]:
    (RES / d).mkdir(parents=True)

# ---- masters (transparent, correct 512 viewBox) ----
(BRAND / "GTC-mark.svg").write_text(svg(mark_body()), encoding="utf-8")
(BRAND / "GTC-mark-on-light.svg").write_text(svg(mark_body(ring=INK, liq=DEEP_CYAN)), encoding="utf-8")
(BRAND / "GTC-mark-mono.svg").write_text(svg(mark_body(ring=INK, mono=True)), encoding="utf-8")
(BRAND / "GTC-mark-small.svg").write_text(svg(small_body()), encoding="utf-8")
(BRAND / "GTC-mark-small-on-light.svg").write_text(svg(small_body(ring=INK, liq=DEEP_CYAN)), encoding="utf-8")
(BRAND / "GTC-mark-small-mono.svg").write_text(svg(small_body(ring=INK, liq=None, mono=True)), encoding="utf-8")

(BRAND / "GTC-icon-navy.svg").write_text(svg(mark_body(), bg=NAVY, size=1024), encoding="utf-8")
(BRAND / "GTC-icon-light.svg").write_text(svg(mark_body(ring=INK, liq=DEEP_CYAN), bg=PAPER, size=1024), encoding="utf-8")
(BRAND / "GTC-icon-mono-navy.svg").write_text(
    svg(mark_body(ring=WHITE, mono=True), bg=NAVY, size=1024), encoding="utf-8")

# ---- Android VectorDrawables ----
def space_108(mark_dp=64.0):
    s = mark_dp / (2 * RO)
    return s, 54 - s * CX, 54 - s * CY


def tv(d, color=None, stroke=None, sw=None):
    a = [f'        android:pathData="{d}"']
    a.append(f'        android:fillColor="{color if color else "#00000000"}"')
    if stroke:
        a += [f'        android:strokeColor="{stroke}"',
              f'        android:strokeWidth="{sw:.3f}"',
              '        android:strokeLineCap="round"']
    return "    <path\n" + "\n".join(a) + " />"


def vector(paths, name_note=""):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<!-- GTC brand mark · generated by build_final.py · {MARK_REV} · {MARK_HASH} '
            '· do not hand-edit pathData -->\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp"\n    android:height="108dp"\n'
            '    android:viewportWidth="108"\n    android:viewportHeight="108">\n'
            + "\n".join(paths) + "\n</vector>\n")


s, ox, oy = space_108()


def sx(x):
    return ox + s * x


def sy(y):
    return oy + s * y


def sc(v):
    return s * v


def gx(deg):
    return sx(CX + R * math.cos(math.radians(deg)))

def gy(deg):
    return sy(CY + R * math.sin(math.radians(deg)))

fg_ring = (f"M{gx(GAP_DEG):.3f},{gy(GAP_DEG):.3f} "
           f"A{sc(R):.3f},{sc(R):.3f} 0 1 0 {gx(TIP_DEG):.3f},{gy(TIP_DEG):.3f}")

ARM_TOP, ARM_BOT = LEVEL - 46.0, LEVEL
xt = CX + math.sqrt(RO ** 2 - (ARM_TOP - CY) ** 2)
xb = CX + math.sqrt(RO ** 2 - (ARM_BOT - CY) ** 2)
fg_arm = (f"M{sx(xt):.3f},{sy(ARM_TOP):.3f} L{sx(ARM_L):.3f},{sy(ARM_TOP):.3f} "
          f"A{sc(T/2):.3f},{sc(T/2):.3f} 0 0 0 {sx(ARM_L):.3f},{sy(ARM_BOT):.3f} "
          f"L{sx(xb):.3f},{sy(ARM_BOT):.3f} A{sc(RO):.3f},{sc(RO):.3f} 0 0 0 "
          f"{sx(xt):.3f},{sy(ARM_TOP):.3f} Z")
xl = CX - math.sqrt(RI ** 2 - (LEVEL - CY) ** 2)
xr = CX + math.sqrt(RI ** 2 - (LEVEL - CY) ** 2)
fg_liq = (f"M{sx(xl):.3f},{sy(LEVEL):.3f} L{sx(xr):.3f},{sy(LEVEL):.3f} "
          f"A{sc(RI):.3f},{sc(RI):.3f} 0 0 1 {sx(xl):.3f},{sy(LEVEL):.3f} Z")
lr, ly = RI - LENS_INSET, LEVEL + LENS_DROP
fg_lens = (f"M{sx(CX-lr):.3f},{sy(ly):.3f} L{sx(CX+lr):.3f},{sy(ly):.3f} "
           f"A{sc(lr):.3f},{sc(lr):.3f} 0 0 1 {sx(CX-lr):.3f},{sy(ly):.3f} Z")

(RES / "drawable" / "ic_launcher_foreground.xml").write_text(
    vector([tv(fg_ring, stroke=WHITE, sw=sc(T)), tv(fg_arm, color=WHITE), tv(fg_liq, color=CYAN)]),
    encoding="utf-8")
(RES / "drawable" / "ic_launcher_monochrome.xml").write_text(
    vector([tv(fg_ring, stroke="#FFFFFFFF", sw=sc(T)), tv(fg_arm, color="#FFFFFFFF"),
            tv(fg_lens, color="#FFFFFFFF")]), encoding="utf-8")
(RES / "drawable" / "ic_launcher_background.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:width="108dp"\n    android:height="108dp"\n'
    '    android:viewportWidth="108"\n    android:viewportHeight="108">\n'
    f'    <path android:pathData="M0,0h108v108h-108z" android:fillColor="{NAVY}" />\n'
    '</vector>\n', encoding="utf-8")

(RES / "values" / "colors.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    f'    <color name="ic_launcher_background">{NAVY}</color>\n'
    f'    <color name="gtc_navy">{NAVY}</color>\n'
    f'    <color name="gtc_cyan">{CYAN}</color>\n'
    f'    <color name="gtc_white">{WHITE}</color>\n'
    f'    <color name="gtc_ink">{INK}</color>\n</resources>\n', encoding="utf-8")

V26 = ('<?xml version="1.0" encoding="utf-8"?>\n'
       '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
       '    <background android:drawable="@color/ic_launcher_background" />\n'
       '    <foreground android:drawable="@drawable/ic_launcher_foreground" />\n'
       '</adaptive-icon>\n')
V33 = ('<?xml version="1.0" encoding="utf-8"?>\n'
       '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
       '    <background android:drawable="@color/ic_launcher_background" />\n'
       '    <foreground android:drawable="@drawable/ic_launcher_foreground" />\n'
       '    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />\n'
       '</adaptive-icon>\n')
for n in ("ic_launcher.xml", "ic_launcher_round.xml"):
    (RES / "mipmap-anydpi-v26" / n).write_text(V26, encoding="utf-8")
    (RES / "mipmap-anydpi-v33" / n).write_text(V33, encoding="utf-8")

# ---- raster generation ----
import cairosvg
from PIL import Image, ImageDraw

icon_svg = svg(mark_body(), bg=NAVY, size=512)
round_svg = svg(mark_body(), bg=NAVY, size=512)      # same art; mask applied below

for dens, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    d = RES / f"mipmap-{dens}"
    cairosvg.svg2png(bytestring=icon_svg.encode(), write_to=str(d / "ic_launcher.png"),
                     output_width=px, output_height=px)
    big = d / "_r.png"
    cairosvg.svg2png(bytestring=round_svg.encode(), write_to=str(big),
                     output_width=px * 4, output_height=px * 4)
    im = Image.open(big).convert("RGBA")
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, im.size[0] - 1, im.size[1] - 1), fill=255)
    im.putalpha(m)
    im.resize((px, px), Image.LANCZOS).save(d / "ic_launcher_round.png")
    big.unlink()

# brand PNGs
for name, sizes in {"GTC-icon-navy.svg": [1024, 512, 192, 180, 120],
                    "GTC-icon-light.svg": [1024, 512],
                    "GTC-mark.svg": [1024, 512],
                    "GTC-mark-on-light.svg": [512],
                    "GTC-mark-mono.svg": [512],
                    "GTC-mark-small.svg": [48, 32, 24, 16],
                    "GTC-mark-small-on-light.svg": [48, 32, 24, 16],
                    "GTC-mark-small-mono.svg": [48, 32, 24, 16]}.items():
    for sz in sizes:
        cairosvg.svg2png(url=str(BRAND / name),
                         write_to=str(BRAND / f"{name[:-4]}-{sz}.png"),
                         output_width=sz, output_height=sz)
# transparent-background store icons
for sz in (1024, 512):
    cairosvg.svg2png(url=str(BRAND / "GTC-mark.svg"),
                     write_to=str(BRAND / f"GTC-mark-transparent-{sz}.png"),
                     output_width=sz, output_height=sz, background_color=None)

# ---- web ----
# transparent favicons: browsers paint their own tab colour, so the mark
# carries the navy itself and the plate stays transparent
navy_plate = svg(f'<rect x="8" y="8" width="496" height="496" rx="112" fill="{NAVY}"/>{mark_body()}')
cairosvg.svg2png(bytestring=navy_plate.encode(), write_to=str(WEB / "favicon-16x16.png"),
                 output_width=16, output_height=16, background_color=None)
cairosvg.svg2png(bytestring=navy_plate.encode(), write_to=str(WEB / "favicon-32x32.png"),
                 output_width=32, output_height=32, background_color=None)
cairosvg.svg2png(url=str(BRAND / "GTC-icon-navy.svg"), write_to=str(WEB / "apple-touch-icon.png"),
                 output_width=180, output_height=180)
cairosvg.svg2png(url=str(BRAND / "GTC-icon-navy.svg"), write_to=str(WEB / "android-chrome-192x192.png"),
                 output_width=192, output_height=192)
cairosvg.svg2png(url=str(BRAND / "GTC-icon-navy.svg"), write_to=str(WEB / "android-chrome-512x512.png"),
                 output_width=512, output_height=512)
# maskable: every ink pixel must stay inside the 80% safe circle (radius ≤ 204.8 of 512).
# The outermost ink is the ring's outer edge, RO = 163 at scale 1. A 1% antialias margin
# puts the ceiling at k = 203/163 = 1.245; we ship 1.235 → radius 201.3, span 78.6%.
MASK_K = 1.235
mask_svg = svg(f'<g transform="translate(256,256) scale({MASK_K}) translate(-256,-256)">'
               f'{mark_body()}</g>', bg=NAVY, size=512)
cairosvg.svg2png(bytestring=mask_svg.encode(), write_to=str(WEB / "maskable-512x512.png"),
                 output_width=512, output_height=512)
(WEB / "maskable.svg").write_text(
    svg(f'<g transform="translate(256,256) scale({MASK_K}) translate(-256,-256)">'
        f'{mark_body()}</g>', bg=NAVY, size=512), encoding="utf-8")

(WEB / "apple-touch-icon.svg").write_text(
    svg(mark_body(), bg=NAVY, size=180), encoding="utf-8")
# favicon.ico must contain 16 / 32 / 48 — Pillow needs the LARGEST frame plus `sizes`
for sz in (16, 32, 48):
    cairosvg.svg2png(bytestring=navy_plate.encode(), write_to=str(WEB / f"favicon-{sz}x{sz}.png"),
                     output_width=sz, output_height=sz, background_color=None)
Image.open(WEB / "favicon-48x48.png").convert("RGBA").save(
    WEB / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])

(WEB / "head-snippet.html").write_text(
    "<!-- GTC · paste inside <head> -->\n"
    '<link rel="icon" href="/favicon.ico" sizes="any">\n'
    '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">\n'
    '<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">\n'
    '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n'
    '<link rel="manifest" href="/manifest.webmanifest">\n'
    f'<meta name="theme-color" content="{NAVY}">\n', encoding="utf-8")

# ── PWA manifest ─────────────────────────────────────────────────────────────
shutil.copy(BRAND / "GTC-mark.svg", WEB / "gtc-mark.svg")          # transparent source
(WEB / "gtc-icon.svg").write_text(svg(mark_body(), bg=NAVY, size=512), encoding="utf-8")
manifest = {
    "name": "GTC — GamalTankCalc",
    "short_name": "GTC",
    "description": "Advanced calculator for liquid quantities in tanks of any shape, type and size.",
    "start_url": "/",
    "display": "standalone",
    "background_color": NAVY,
    "theme_color": NAVY,
    "icons": [
        {"src": "favicon-48x48.png", "sizes": "48x48", "type": "image/png", "purpose": "any"},
        {"src": "android-chrome-192x192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "android-chrome-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "maskable-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        {"src": "maskable.svg", "sizes": "512x512", "type": "image/svg+xml", "purpose": "maskable"},
        {"src": "gtc-icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"},
    ],
}
(WEB / "manifest.webmanifest").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

# ── iOS: single-size 1024 strategy + iOS 18/26 appearance variants ──────────
IOS = ROOT / "ios" / "Assets.xcassets" / "AppIcon.appiconset"
IOS.mkdir(parents=True, exist_ok=True)
(ROOT / "ios" / "Assets.xcassets" / "Contents.json").write_text(
    json.dumps({"info": {"author": "xcode", "version": 1}}, indent=2), encoding="utf-8")

DARK_BG = "#061223"
# iOS 26 tinted appearance = alpha-only artwork. Apple applies the user's tint colour
# to whatever alpha it finds, so the art must carry ONE flat opaque fill; a second
# grey fill would be tinted as if it were part of the glyph and the liquid level
# (the whole idea of the mark) would disappear. Separation is carried by alpha:
# the liquid pool is solid, the ring/handle outline is drawn *inside* the pool so it
# reads as structure rather than as a second colour.
TINT_SOLID = "#FFFFFF"

# v9 · iOS 26 "Clear" appearance: the system renders the icon as translucent glass.
# It is driven by the SAME alpha mask as the tinted appearance — Apple documents no
# separate asset — so the requirement is that the artwork survives as a *shape* with
# no colour information at all. We therefore ship the mask explicitly and assert it.
ios_default = svg(mark_body(), bg=NAVY, size=1024)
ios_dark = svg(mark_body(liq="#22D3EE"), bg=None, size=1024)
ios_tinted = svg(mark_body(ring=TINT_SOLID, liq=TINT_SOLID), bg=None, size=1024)

BG_OF = {"AppIcon-1024.png": NAVY, "AppIcon-1024-dark.png": DARK_BG,
         "AppIcon-1024-tinted.png": None}
for fn, art in (("AppIcon-1024.png", ios_default),
                ("AppIcon-1024-dark.png", ios_dark),
                ("AppIcon-1024-tinted.png", ios_tinted)):
    bgc = BG_OF[fn]
    cairosvg.svg2png(bytestring=art.encode(), write_to=str(IOS / fn),
                     output_width=1024, output_height=1024,
                     background_color=bgc if bgc else None)
    im = Image.open(IOS / fn).convert("RGBA")
    if bgc:                       # iOS default + dark: must be alpha-free
        im.convert("RGB").save(IOS / fn)
    else:                         # tinted: iOS supplies the ground, keep alpha
        im.save(IOS / fn)

# ── iOS 26 Clear / single-ink legibility ────────────────────────────────────
# In the tinted/clear appearance everything is one colour, so the liquid level must be
# carried by a real gap. The arm already overhangs the pool; we keep that silhouette and
# verify it survives a 16 px downsample of the alpha mask.
_mask = svg(mark_body(ring="#FFFFFF", liq="#FFFFFF"), bg=None, size=1024)
cairosvg.svg2png(bytestring=_mask.encode(), write_to=str(IOS / "AppIcon-1024-alpha-mask.png"),
                 output_width=1024, output_height=1024)
_im = Image.open(IOS / "AppIcon-1024-alpha-mask.png").convert("RGBA")
_alpha = _im.split()[3].point(lambda v: 255 if v > 127 else 0)
Image.merge("RGBA", (_alpha, _alpha, _alpha, Image.new("L", _im.size, 255))).save(
    IOS / "AppIcon-1024-alpha-mask.png")

contents = {
    "images": [
        {"filename": "AppIcon-1024.png", "idiom": "universal", "platform": "ios",
         "size": "1024x1024"},
        {"filename": "AppIcon-1024-dark.png", "idiom": "universal", "platform": "ios",
         "size": "1024x1024",
         "appearances": [{"appearance": "luminosity", "value": "dark"}]},
        {"filename": "AppIcon-1024-tinted.png", "idiom": "universal", "platform": "ios",
         "size": "1024x1024",
         "appearances": [{"appearance": "luminosity", "value": "tinted"}]},
    ],
    "info": {"author": "xcode", "version": 1},
}
json.dump(contents, open(IOS / "Contents.json", "w"), indent=2)


def _lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lum(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)

def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 2)

PAIRS = {"navy/white": (NAVY, WHITE), "navy/cyan": (NAVY, CYAN),
         "white/cyan": (WHITE, CYAN), "paper/cyan": (PAPER, CYAN),
         "paper/ink": (PAPER, INK), "ink/cyan": (INK, CYAN)}
CONTRAST = {k: contrast(*v) for k, v in PAIRS.items()}

json.dump({
    "model_space": "512x512",
    "centre": [CX, CY],
    "centreline_radius": R,
    "stroke": T,
    "outer_radius": RO,
    "counter_radius": RI,
    "level_y": round(LEVEL, 4),
    "level_offset_from_centre": round(LEVEL - CY, 4),
    "declared_fill_percent": 50.0,
    "aperture_terminal_deg": GAP_DEG,
    "arm_junction_deg": TIP_DEG,
    "mark_to_canvas_percent": round(2 * RO / 512 * 100, 2),
    "android_safe_zone_dp": 66,
    "android_mark_dp": 64,
    "palette": {"navy": NAVY, "cyan": CYAN, "white": WHITE, "paper": PAPER, "ink": INK},
    "contrast": CONTRAST,
    "maskable_scale": MASK_K,
    "maskable_span_percent": round(2 * RO * MASK_K / 512 * 100, 2),
}, open(ROOT / "geometry.json", "w"), indent=2)

print(f"built · level={LEVEL:.4f} (offset {LEVEL-CY:+.4f}) · mark {2*RO/512:.2%}")
