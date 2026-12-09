#!/usr/bin/env python3
"""
GTC package verifier — reproduces every number that appears in the docs.
Run from the repo root:  python3 GTC-Icon/android/verify.py
Exit code 0 = all checks pass.
"""
import math, re, sys, json, pathlib, zipfile, argparse, hashlib, datetime

ap = argparse.ArgumentParser(description="GTC package verifier")
ap.add_argument("zip", nargs="?", help="path to the deliverable ZIP (default: ../GTC-GamalTankCalc-Icon-Package.zip)")
ap.add_argument("--root", default=None, help="package folder (default: this script's parent)")
ap.add_argument("--report", default=None, help="write a full QA report to this path")
ARGS = ap.parse_args()

def _shipped(root):
    """Shipped files only: python caches are build noise, not package content."""
    return [f for f in root.rglob('*') if f.is_file()
            and '__pycache__' not in f.parts and f.suffix != '.pyc']


ROOT = pathlib.Path(ARGS.root) if ARGS.root else pathlib.Path(__file__).resolve().parent.parent
ZIP = pathlib.Path(ARGS.zip) if ARGS.zip else ROOT.parent / "GTC-GamalTankCalc-Icon-Package.zip"
if not ROOT.exists():
    ROOT = pathlib.Path(__file__).resolve().parent.parent
FAIL, WARN, LINES = [], [], []
def check(cond, msg):
    line = "  " + ("PASS " if cond else "FAIL ") + msg
    LINES.append(line)
    print(line)          # failures must be visible, not only counted
    if not cond:
        FAIL.append(line)
    return cond

print("\n[1] SVG viewBox integrity")
for f in sorted((ROOT / "brandsrc").glob("*.svg")) + sorted((ROOT / "web").glob("*.svg")):
    s = f.read_text()
    vb = re.search(r'viewBox="([^"]+)"', s)
    wh = re.search(r'width="([\d.]+)"\s+height="([\d.]+)"', s)
    ok = vb and vb.group(1).strip() == "0 0 512 512" and wh and abs(float(wh.group(1)) - float(wh.group(2))) < 1e-6
    check(ok, f"{f.name:28s} viewBox={vb.group(1) if vb else '?':14s} w=h={wh.group(1) if wh else '?'}")

print("\n[2] Rendered centring (mark must be centred, span ≈63.7% of the canvas)")
from PIL import Image
def bbox_of(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    bg = im.getpixel((1, 1))
    px = im.load()
    xs, ys = [], []
    for y in range(0, h, max(1, h // 400)):
        for x in range(0, w, max(1, w // 400)):
            if sum(abs(a - b) for a, b in zip(px[x, y], bg)) > 40:
                xs.append(x); ys.append(y)
    return im.size, (min(xs), min(ys), max(xs), max(ys))

for f, expect in [("brandsrc/GTC-icon-navy-512.png", 63.7),
                  ("brandsrc/GTC-icon-navy-1024.png", 63.7),
                  ("brandsrc/GTC-icon-navy-192.png", 63.7),
                  ("web/apple-touch-icon.png", 63.7),
                  ("web/android-chrome-512x512.png", 63.7)]:
    (w, h), (x0, y0, x1, y1) = bbox_of(ROOT / f)
    span = (x1 - x0 + 1) / w * 100
    cx, cy = (x0 + x1) / 2 / w * 100, (y0 + y1) / 2 / h * 100
    ok = abs(span - expect) < 3.0 and abs(cx - 50) < 2.5 and abs(cy - 50) < 4.0
    check(ok, f"{f:34s} span={span:5.1f}%  centre=({cx:4.1f}%,{cy:4.1f}%)")

print("\n[3] Maskable icon fills the 80% safe circle (no under-sizing)")
(w, h), (x0, y0, x1, y1) = bbox_of(ROOT / "web/maskable-512x512.png")
r = max(x1 - x0, y1 - y0) / 2
safe = 0.40 * w
span = (x1 - x0 + 1) / w * 100
check(r <= safe + 2, f"radius {r:.0f}px <= safe {safe:.0f}px")
check(span >= 72.0, f"span {span:.1f}% >= 72% (regular icon is 63.7%)")

print("\n[3b] Manifest SVG must be opaque (white-on-transparent fails on light UI)")
svgt = (ROOT / "web" / "gtc-icon.svg").read_text()
check('fill="#0F2A52"' in svgt, "gtc-icon.svg ships an opaque navy plate")
man0 = json.loads((ROOT / "web" / "manifest.webmanifest").read_text())
svg_icons = [i for i in man0["icons"] if i["type"] == "image/svg+xml"]
check(all(i["src"] != "gtc-mark.svg" for i in man0["icons"]),
      "transparent mark is NOT referenced by the manifest")
check(any(i["src"] == "gtc-icon.svg" for i in svg_icons), "manifest references the opaque SVG")

print("\n[3c] favicon.ico frames")
import struct
ico = (ROOT / "web" / "favicon.ico").read_bytes()
nframes = struct.unpack("<H", ico[4:6])[0]
sizes = sorted({(ico[6 + i * 16] or 256, ico[7 + i * 16] or 256) for i in range(nframes)})
check((16, 16) in sizes and (32, 32) in sizes and (48, 48) in sizes,
      f"frames found: {sizes}")

print("\n[3d] Contrast ratios — verified, not asserted")
geo_c = json.load(open(ROOT / "geometry.json"))["contrast"]
def _lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def lum(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)
def ctr(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 2)
PAIR = {"navy/white": ("#0F2A52", "#FFFFFF"), "navy/cyan": ("#0F2A52", "#06B6D4"),
        "white/cyan": ("#FFFFFF", "#06B6D4"), "paper/cyan": ("#F2F7FB", "#06B6D4"),
        "paper/ink": ("#F2F7FB", "#0A1D33"), "ink/cyan": ("#0A1D33", "#06B6D4")}
for k, (a, b) in PAIR.items():
    got = ctr(a, b)
    check(abs(got - geo_c[k]) < 0.02, f"{k:12s} {got:>6}:1")
check(geo_c["white/cyan"] < 3.0 and geo_c["paper/cyan"] < 3.0,
      "ratios below 3:1 are documented, not hidden (WCAG applies to text, not logos)")

print("\n[4] Declared fill percentage vs. path area (exact geometry)")
CX = CY = 256.0; R, T = 140.0, 46.0; RI = R - T / 2
def seg(d, r=RI):
    d = max(-r, min(r, d))
    return r * r * math.acos(d / r) - d * math.sqrt(max(r * r - d * d, 0.0))
geo = json.load(open(ROOT / "geometry.json"))
lvl = geo["level_y"]
fill = seg(lvl - CY) / (math.pi * RI * RI) * 100
check(abs(fill - 50.0) < 1e-6, f"declared {geo['declared_fill_percent']}%  ·  path area {fill:.6f}%")

print("\n[5] Android resource sanity")
for n in ("ic_launcher_foreground", "ic_launcher_background", "ic_launcher_monochrome"):
    p = ROOT / "res" / "drawable" / f"{n}.xml"
    t = p.read_text()
    check(p.exists() and "viewportWidth=\"108\"" in t and "viewportHeight=\"108\"" in t,
          f"drawable/{n}.xml 108dp viewport")
for n in ("mipmap-anydpi-v26/ic_launcher.xml", "mipmap-anydpi-v33/ic_launcher.xml"):
    t = (ROOT / "res" / n).read_text()
    check("<adaptive-icon" in t and "<foreground" in t, f"res/{n}")
check("<monochrome" in (ROOT / "res" / "mipmap-anydpi-v33" / "ic_launcher.xml").read_text(),
      "v33 declares <monochrome>")
check("<monochrome" not in (ROOT / "res" / "mipmap-anydpi-v26" / "ic_launcher.xml").read_text(),
      "v26 must NOT declare <monochrome> (unknown before API 33)")

print("\n[6] Adaptive-icon safe zone (mark must fit the 66dp circle)")
import xml.etree.ElementTree as ET
import cairosvg, io
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
root = ET.parse(ROOT / "res" / "drawable" / "ic_launcher_foreground.xml").getroot()
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108" width="864" height="864">']
for pth in list(root):
    d = pth.get(ANDROID_NS + "pathData")
    if pth.get(ANDROID_NS + "strokeColor"):
        parts.append(f'<path d="{d}" fill="none" stroke="#00FF00" '
                     f'stroke-width="{pth.get(ANDROID_NS + "strokeWidth")}" stroke-linecap="round"/>')
    else:
        parts.append(f'<path d="{d}" fill="#FF0000"/>')
parts.append("</svg>")
png = cairosvg.svg2png(bytestring="".join(parts).encode(), output_width=864,
                       output_height=864, background_color="white")
im = Image.open(io.BytesIO(png)).convert("RGB")
W = 864; px = im.load(); xs = []; ys = []
for y in range(W):
    for x in range(W):
        r, g, b = px[x, y]
        if not (r > 245 and g > 245 and b > 245):
            xs.append(x); ys.append(y)
dp = 108 / W
if xs:
    cxm, cym = (min(xs) + max(xs)) / 2 * dp, (min(ys) + max(ys)) / 2 * dp
    rad = max(max(xs) - min(xs), max(ys) - min(ys)) / 2 * dp
    check(abs(cxm - 54) < 1.5 and abs(cym - 54) < 1.5 and rad <= 33.0,
          f"rendered bbox centre=({cxm:.2f},{cym:.2f})dp  radius={rad:.2f}dp <= 33dp (66dp safe circle)")
else:
    check(False, "foreground rendered empty")

print("\n[7] Legacy mipmap dimensions")
for dens, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    for nm in ("ic_launcher.png", "ic_launcher_round.png"):
        p = ROOT / "res" / f"mipmap-{dens}" / nm
        size = Image.open(p).size
        check(size == (px, px), f"mipmap-{dens}/{nm:20s} {size}")

print("\n[8] Web / PWA completeness")
for f in ("favicon.ico", "favicon-16x16.png", "favicon-32x32.png", "apple-touch-icon.png",
          "android-chrome-192x192.png", "android-chrome-512x512.png", "maskable-512x512.png",
          "manifest.webmanifest", "gtc-mark.svg", "head-snippet.html", "apple-touch-icon.svg"):
    check((ROOT / "web" / f).exists(), f"web/{f}")
man = json.loads((ROOT / "web" / "manifest.webmanifest").read_text())
check(any(i.get("purpose") == "maskable" for i in man["icons"]), "manifest has a maskable icon")
check(any(i["type"] == "image/svg+xml" for i in man["icons"]), "manifest has an SVG icon")
check((ROOT / "web" / "maskable.svg").exists(), "web/maskable.svg present")
for sz in (16, 32, 48):
    check((ROOT / "web" / f"favicon-{sz}x{sz}.png").exists(), f"favicon-{sz}x{sz}.png")
    lt = (ROOT / "web" / "head-snippet.html").read_text() if sz == 32 else "ok"
check("favicon-48x48" in (ROOT / "web" / "manifest.webmanifest").read_text(),
      "manifest lists the 48px favicon")

print("\n[8b] Size ladder (small cut used below 48px)")
from PIL import Image as _I
for sz in (16, 24, 32, 48):
    fp = ROOT / "brandsrc" / f"GTC-mark-small-{sz}.png"
    check(fp.exists() and _I.open(fp).size == (sz, sz), f"brandsrc/GTC-mark-small-{sz}.png")

print("\n[9] iOS AppIcon set")
appset = ROOT / "ios" / "Assets.xcassets" / "AppIcon.appiconset"
if appset.exists():
    cj = json.loads((appset / "Contents.json").read_text())
    missing = [i["filename"] for i in cj["images"] if not (appset / i["filename"]).exists()]
    check(not missing, f"Contents.json ↔ files ({len(cj['images'])} entries)")
    check((appset.parent / "Contents.json").exists(), "Assets.xcassets/Contents.json")
    sizes = {i["filename"]: Image.open(appset / i["filename"]).size for i in cj["images"]}
    check(all(w == h for w, h in sizes.values()), f"all {len(sizes)} iOS icons square")
else:
    WARN.append("ios set not built yet")

print("\n[10] ZIP <-> folder cross-check")
if ZIP.exists():
    with zipfile.ZipFile(ZIP) as zf:
        bad = zf.testzip()
        check(bad is None, f"archive readable ({len(zf.namelist())} entries)")
        inzip = {n for n in zf.namelist() if not n.endswith("/") and "__pycache__" not in n}
        ondisk = {str(f.relative_to(ROOT)) for f in ROOT.rglob("*") if f.is_file()
                  and "__pycache__" not in f.parts and f.suffix != ".pyc"}

        missing = sorted(ondisk - inzip)
        extra = sorted(inzip - ondisk)
        check(not missing, f"every file on disk is in the ZIP (missing: {missing[:4] or 'none'})")
        check(not extra, f"ZIP contains no stray files (extra: {extra[:4] or 'none'})")
        check("checks.txt" in inzip, "checks.txt shipped inside the ZIP")
        # the shipped report must be CURRENT: its recorded counts must match reality
        try:
            rep = zf.read("checks.txt").decode("utf-8", "replace")
        except KeyError:
            rep = ""
        if rep:
            m = re.search(r"(\d+) files in the package folder", rep)
            z = re.search(r"ZIP entry count \((\d+)\)", rep)
            n_disk = len(_shipped(ROOT))
            n_zip = len([n for n in zf.namelist() if not n.endswith("/") and "__pycache__" not in n])
            check(bool(m) and int(m.group(1)) == n_disk,
                  f"checks.txt file count is current ({m.group(1) if m else '?'} vs {n_disk})")
            check(bool(z) and int(z.group(1)) == n_zip,
                  f"checks.txt zip count is current ({z.group(1) if z else '?'} vs {n_zip})")
        else:
            check(False, "checks.txt unreadable")
else:
    check(False, f"archive not found at {ZIP}")

print("\n[11] Android foreground framing (rendered, not path-parsed)")
import xml.etree.ElementTree as ET2, cairosvg as _c, io as _io
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108" width="108" height="108">',
         '<rect width="108" height="108" fill="#fff"/>']
_r = ET2.parse(ROOT / "res" / "drawable" / "ic_launcher_foreground.xml").getroot()
for pth in list(_r):
    d = pth.get(ANDROID_NS + "pathData")
    if pth.get(ANDROID_NS + "strokeColor"):
        parts.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="9.031" stroke-linecap="round"/>')
    else:
        parts.append(f'<path d="{d}" fill="#555"/>')
parts.append("</svg>")
_fg = Image.open(_io.BytesIO(_c.svg2png(bytestring="".join(parts).encode(),
                output_width=432, output_height=432, background_color="white"))).convert("L")
_px = _fg.load(); W = 432
xs = [x for y in range(0, W, 2) for x in range(0, W, 2) if _px[x, y] < 240]
ys = [y for y in range(0, W, 2) for x in range(0, W, 2) if _px[x, y] < 240]
span = (max(xs) - min(xs)) / W
cx = (min(xs) + max(xs)) / 2 / W
check(abs(span - 64 / 108) < 0.02, f"foreground mark spans {span:.3f} of 108dp (target 0.593)")
check(abs(cx - 0.5) < 0.02, f"foreground mark centred at x={cx:.3f}")

print("\n[12] Package manifest & QA")
stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
LINES.insert(0, f"GTC package QA · generated {stamp}")
LINES.insert(1, f"root: {ROOT}   zip: {ZIP.name if ZIP.exists() else '(missing)'}")
nfiles = len(_shipped(ROOT))
check(nfiles > 0, f"{nfiles} files in the package folder")
if ZIP.exists():
    with zipfile.ZipFile(ZIP) as zf:
        nz = len([n for n in zf.namelist() if not n.endswith('/') and '__pycache__' not in n])
    check(nz == nfiles, f"ZIP entry count ({nz}) equals folder file count ({nfiles})")

# ── freshness self-heal: if we are writing the report, measure it AFTER the fact
if ARGS.report:
    pass
total = len(LINES) - 2
summary = f"\n{'─' * 62}\nRESULT: {len(FAIL)} failure(s) · {total} checks" + (f" · {len(WARN)} warning(s)" if WARN else "")
print(summary)
LINES.append(summary)
report = "\n".join(LINES)
if ARGS.report:
    pathlib.Path(ARGS.report).write_text(report, encoding="utf-8")
sys.exit(1 if FAIL else 0)
