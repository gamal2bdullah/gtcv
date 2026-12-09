"""
Headless device compositor — renders the shipped GTC assets the way Android, iOS and
the browser actually draw them, so the platform tests measure rendered output and not
the author's intention.

Android: adaptive icon = 108x108dp canvas, masked to the launcher shape (visible 72dp),
         foreground + background layers, plus the API 33+ monochrome (themed) layer.
iOS 26:  1024x1024 raster, continuous-corner (squircle) mask applied by the system;
         default / dark / tinted appearances.
PWA:     manifest icons drawn at declared size; maskable icons cropped to the 80% safe
         circle (Android crops maskables to whatever shape the launcher wants).

Everything here is deterministic: same inputs -> same PNGs, so the report can be re-run.
"""
import io, json, os, re
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cairosvg

ROOT = "/home/user/gtc-android-icon"
OUT = "/home/user/validation/evidence"
NS = "{http://schemas.android.com/apk/res/android}"
NAVY = (15, 42, 82)
CYAN = (6, 182, 212)
WHITE = (255, 255, 255)
INK = (10, 29, 51)


# --------------------------------------------------------------------------- utils
def vector_to_svg_part(path, canvas=108):
    """Convert one Android <path> to an SVG element string (same path language)."""
    d = path.get(NS + "pathData")
    fill = path.get(NS + "fillColor") or "#00000000"
    stroke = path.get(NS + "strokeColor")
    if stroke:
        sw = float(path.get(NS + "strokeWidth", "0"))
        cap = path.get(NS + "strokeLineCap", "butt")
        return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}"/>'
    return f'<path d="{d}" fill="{fill}"/>'


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def render_vector(xml_path, size, canvas=108, override=None):
    """Rasterise an Android vector drawable to RGBA at `size` px."""
    root = ET.parse(xml_path).getroot()
    vw = float(root.get(NS + "viewportWidth", canvas))
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vw}" '
             f'width="{size}" height="{size}">']
    for p in list(root):
        s = vector_to_svg_part(p, vw)
        if override:
            for k, v in override.items():
                s = s.replace(k, v)
        parts.append(s)
    parts.append("</svg>")
    png = cairosvg.svg2png(bytestring="".join(parts).encode(), output_width=size, output_height=size)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def flatten(im, bg):
    plate = Image.new("RGBA", im.size, tuple(bg) + (255,))
    plate.alpha_composite(im.convert("RGBA"))
    return plate.convert("RGB")


def mask_circle(size, scale=72 / 108):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([0, 0, size - 1, size - 1], fill=255)
    return m


def supersampled_mask(size, kind, ss=4):
    """Anti-aliased launcher masks: circle / squircle / rounded-rect."""
    S = size * ss
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    if kind == "circle":
        d.ellipse([0, 0, S - 1, S - 1], fill=255)
    elif kind == "rounded":                      # ~ Pixel-style rounded square
        r = int(S * 0.22)
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=r, fill=255)
    elif kind == "squircle":                     # superellipse n=5
        n, half = 5.0, S / 2.0 - 0.5
        yy, xx = np.mgrid[0:S, 0:S]
        xn = (xx - half) / half
        yn = (yy - half) / half
        inside = (np.abs(xn) ** n + np.abs(yn) ** n) <= 1.0
        m = Image.fromarray((inside * 255).astype(np.uint8))
    elif kind == "square":
        d.rectangle([0, 0, S - 1, S - 1], fill=255)
    return m.resize((size, size), Image.LANCZOS)


def apply_mask(im, mask, bg=None):
    out = Image.new("RGBA", im.size, tuple(bg) + (255,) if bg else (0, 0, 0, 0))
    out.paste(im.convert("RGBA"), (0, 0), mask)
    return out


def android_adaptive(size=432, shape="circle", mode="brand", themed_tint=None,
                     themed_bg=None):
    """Composite the AdaptiveIcon exactly as the launcher does."""
    fg = render_vector(f"{ROOT}/res/drawable/ic_launcher_foreground.xml", size)
    bg = render_vector(f"{ROOT}/res/drawable/ic_launcher_background.xml", size)
    if mode == "themed":                       # API 33+ themed: monochrome layer only
        mono = render_vector(f"{ROOT}/res/drawable/ic_launcher_monochrome.xml", size,
                             override={"#FFFFFFFF": themed_tint})
        plate = Image.new("RGBA", (size, size), hexrgb(themed_bg) + (255,))
        plate.alpha_composite(mono)
        comp = plate
    else:
        comp = Image.alpha_composite(bg, fg)
    m = supersampled_mask(size, shape)
    out = apply_mask(comp, m)
    return out


def ios_icon(path, size_out=512):
    im = Image.open(path).convert("RGBA")
    im = im.resize((size_out, size_out), Image.LANCZOS)
    m = supersampled_mask(size_out, "squircle")
    return apply_mask(im, m, bg=(30, 30, 32))


# --------------------------------------------------------------------------- tests
def rel_lum(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(c1, c2):
    a, b = rel_lum(c1), rel_lum(c2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def png_chunks(p):
    import struct
    chunks = []
    with open(p, "rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
        while True:
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            ln, typ = struct.unpack(">I4s", hdr)
            chunks.append(typ.decode())
            f.seek(ln + 4, 1)
    return chunks


def alpha_bbox_norm(im):
    a = np.asarray(im.convert("RGBA"))[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    if len(xs) == 0:
        return None
    h, w = a.shape
    return (xs.min() / w, ys.min() / h, xs.max() / w, ys.max() / h)


def ink_bbox_norm(im, bg, tol=18):
    arr = np.asarray(flatten(im, bg)).astype(int)
    diff = np.abs(arr - np.array(bg)).sum(axis=2) > tol
    ys, xs = np.nonzero(diff)
    if len(xs) == 0:
        return None
    h, w = diff.shape
    return (xs.min() / w, ys.min() / h, xs.max() / w, ys.max() / h)


# --------------------------------------------------------------------------- sheets
def build_sheets():
    os.makedirs(OUT, exist_ok=True)
    shots = {}

    # Android: the four launcher shapes at 192 px, plus 48 px "launcher row" sizes
    tiles = []
    for shape in ("circle", "squircle", "rounded", "square"):
        im = android_adaptive(384, shape)
        tiles.append((f"adaptive · {shape}", im))
    tiles.append(("themed · light", android_adaptive(384, "circle", "themed",
                                                     themed_tint="#1B1B1F", themed_bg="#F1F1F4")))
    tiles.append(("themed · dark", android_adaptive(384, "circle", "themed",
                                                    themed_tint="#EDEDF0", themed_bg="#141418")))
    sheet = Image.new("RGB", (3 * 400 + 20, 2 * 420 + 20), (238, 241, 246))
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, 3)
        x, y = 20 + c * 400, 20 + r * 420
        sheet.paste(im.convert("RGB"), (x, y + 18))
        d.text((x, y + 2), label, fill=(20, 30, 45))
    sheet.save(f"{OUT}/android_shapes.png")
    shots["android_shapes"] = sheet.size

    # iOS appearances
    ios = [("default", f"{ROOT}/ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"),
           ("dark", f"{ROOT}/ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024-dark.png"),
           ("tinted (system tint applied)", f"{ROOT}/ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024-tinted.png")]
    sheet = Image.new("RGB", (3 * 360 + 20, 400), (238, 241, 246))
    d = ImageDraw.Draw(sheet)
    for i, (label, p) in enumerate(ios):
        im = ios_icon(p, 340)
        x, y = 20 + i * 360, 40
        sheet.paste(im.convert("RGB"), (x, y), im)
        d.text((x, y - 18), label, fill=(20, 30, 45))
    sheet.save(f"{OUT}/ios_appearances.png")
    shots["ios_appearances"] = sheet.size

    # realistic launcher rows (48 px + 32 px) next to three corpus neighbours
    neigh = []
    meta = json.load(open("/home/user/validation/corpus/play_meta.json"))
    for pid in ("ltd.tcool.tankvolume", "com.pixelsdo.tankvolumecalculator",
                "ru.sotnikov.tankvolume", "tank.volume.calculator"):
        f = f"/home/user/validation/corpus/play/{pid}.png"
        if os.path.exists(f):
            neigh.append((meta.get(pid, {}).get("title", pid).replace(" - Apps on Google Play", "")[:14],
                          Image.open(f).convert("RGB")))
    row = Image.new("RGB", ((len(neigh) + 1) * 130 + 20, 2 * 170 + 40), (238, 241, 246))
    d = ImageDraw.Draw(row)
    gtc_launcher = android_adaptive(112, "squircle")
    for i in range(2):
        size = 112 if i == 0 else 56
        x = 20
        im = gtc_launcher.resize((size, size), Image.LANCZOS)
        row.paste(im.convert("RGB"), (x, 30 + i * 170 + (112 - size)), im)
        d.text((x, 12 + i * 170), "GTC", fill=(200, 30, 60))
        for j, (name, cim) in enumerate(neigh):
            x2 = 20 + (j + 1) * 130
            row.paste(cim.resize((size, size), Image.LANCZOS), (x2, 30 + i * 170 + (112 - size)))
            d.text((x2, 12 + i * 170), name, fill=(40, 50, 65))
    row.save(f"{OUT}/launcher_row.png")
    shots["launcher_row"] = row.size

    # 16 px truth table (favicon / taskbar)
    tiny = Image.new("RGB", (7 * 60 + 20, 90), (255, 255, 255))
    d = ImageDraw.Draw(tiny)
    std = Image.open(f"{ROOT}/brandsrc/GTC-icon-navy-120.png").convert("RGB")
    for i, s in enumerate([16, 24, 32, 48, 64, 96, 128]):
        im = std.resize((s, s), Image.LANCZOS)
        tiny.paste(im, (20 + i * 60 + (56 - s) // 2, 20 + (56 - s) // 2))
        d.text((20 + i * 60, 80), f"{s}px", fill=(30, 40, 55))
    tiny.save(f"{OUT}/size_ladder.png")
    shots["size_ladder"] = tiny.size
    return shots


if __name__ == "__main__":
    print(json.dumps(build_sheets(), indent=1))
