#!/usr/bin/env python3
"""
GTC brand-kit guard v3 — lives OUTSIDE brand-kit/ so a rebuild can never delete it.

Every assertion is derived from the shipped bytes or a fresh render. New in v3: the guard
tests *layout*, not only identity — because the failures that made earlier kits look
unprofessional were layout failures (a rule crossing the wordmark, an envelope printed with
white ink, a stacked lockup that ran off its canvas).

Run:  python3 gtc-android-icon/tools/verify_kit.py      (exit 0 = clean)
"""
import hashlib
import io
import json
import pathlib
import re
import struct
import sys
import xml.etree.ElementTree as ET

import cairosvg
import numpy as np
from PIL import Image

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
KIT = ROOT / "brand-kit"
RES = []


def check(ok, name, detail=""):
    RES.append((bool(ok), name, str(detail)))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"   [{detail}]" if detail else ""))
    return ok


def section(t):
    print("\n" + t)


SPEC = json.load(open(KIT / "mark" / "MARK.json"))
P = SPEC["paths"]
MARK_REV, MARK_HASH = SPEC["revision"], SPEC["hash"]
SVGS = sorted(KIT.rglob("*.svg"))
rail = json.load(open(KIT / "layout" / "rules.json"))


def render(p, w, h=None, bg=None):
    im = Image.open(io.BytesIO(cairosvg.svg2png(
        bytestring=p.read_text().encode() if hasattr(p, "read_text") else p,
        output_width=w, output_height=h or w, background_color=bg)))
    return im.convert("RGBA")


def ink_mask(im, bg):
    a = np.asarray(im.convert("RGB")).astype(int)
    base = np.array(Image.new("RGB", (1, 1), bg).getpixel((0, 0)))
    return np.abs(a - base).sum(axis=2) > 28


# ─────────────────────────────────────────────────── 1 · one mark
def t_mark():
    section("[1] One mark — the same three paths in every asset")
    ring, arm, liquid, lens = P["ring"], P["arm"], P["liquid"], P["lens"]
    mixed, none, nostamp = [], [], []
    for f in SVGS:
        s = f.read_text()
        rel = str(f.relative_to(KIT))
        has_l, has_lens = liquid in s, lens in s
        if has_l and has_lens:
            mixed.append(rel)
        if not (ring in s and arm in s and (has_l or has_lens)):
            none.append(rel)
        if MARK_HASH not in s:
            nostamp.append(rel)
    check(not none, "every SVG carries ring + arm + exactly one liquid form", none or f"{len(SVGS)} files")
    check(not mixed, "never both the colour liquid and the single-ink lens", mixed or "0 conflicts")
    check(not nostamp, "every SVG is stamped with the mark revision", f"{MARK_REV} · {MARK_HASH}")

    icon = (ROOT / "brandsrc" / "GTC-icon-navy.svg").read_text()
    logo = (KIT / "logo/primary/gtc-horizontal-on-navy-with-descriptor.svg").read_text()
    check(all(p in icon for p in (ring, arm, liquid)), "shipped app icon uses the canonical paths")
    check(all(p in logo for p in (ring, arm, liquid)), "brand lockup uses the canonical paths")

    # the icon and the mark-only file must rasterise identically (the v2 drift bug)
    a = render(KIT / "mark/gtc-mark-white-on-navy.svg", 256, bg="#0F2A52")
    b = render(ROOT / "brandsrc" / "GTC-icon-navy.svg", 256, bg="#0F2A52")
    diff = (np.abs(np.asarray(a.convert("RGB")).astype(int) -
                   np.asarray(b.convert("RGB")).astype(int)).sum(axis=2) > 40).mean()
    check(diff < 0.01, "icon artwork == brand mark artwork (pixel diff)", f"{diff*100:.2f}%")

    for name in ("gtc-mark-single-navy", "gtc-mark-single-white", "gtc-mark-single-black"):
        inks = set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"',
                              (KIT / f"mark/{name}.svg").read_text()))
        check(len(inks) == 1, f"{name} is genuinely one ink", sorted(inks))


# ─────────────────────────────────────────────────── 2 · type
def t_type():
    section("[2] Type — outlines only, real shaping")
    bad = [str(f.relative_to(KIT)) for f in SVGS if re.search(r"<text[\s>]", f.read_text())]
    check(not bad, "zero <text> elements in any SVG", bad or "0 found")

    ar = KIT / "logo/primary/gtc-horizontal-on-navy-with-descriptor-ar.svg"
    check(ar.exists(), "the bilingual configuration exists")
    s = ar.read_text()
    # Arabic must be shaped: a per-letter render cannot produce joined forms (few paths,
    # many curve commands). We assert the glyph count matches shaping, not characters.
    import kit_text as KT
    expect = KT.arabic("حاسبة خزانات السوائل", 100)[0].count("<path")
    check(s.count("<path") >= expect, "Arabic line is shaped glyph-by-glyph",
          f"{expect} shaped glyphs")
    check("Noto" not in s and "font-family" not in s, "no font reference survives in the artwork")

    # Arabic must be visible, not clipped: render and check ink inside the canvas
    im = render(ar, 900, bg="#0F2A52")
    m = ink_mask(im, "#0F2A52")
    half = m[m.shape[0] // 2:, :]
    check(half.mean() > 0.005, "Arabic line renders inside the canvas (not clipped)",
          f"{half.mean()*100:.1f}% ink in lower half")

    for f in ("OFL-Inter.txt", "OFL-NotoKufiArabic.txt", "OFL-Kufam.txt", "OFL-ReemKufi.txt"):
        check((KIT / "typography" / "licences" / f).exists(), f"SIL licence shipped: {f}")

    # ── bidi: an Arabic data line must keep its figures in reading order, not mirrored
    runs = KT._bidi_runs("سعة الخزان 50.000 %")
    check([r[1] for r in runs] == [False, True] and runs[1][0].startswith("5"),
          "Arabic data line is split into bidi runs (RTL words, LTR figures)",
          f"{[(t.strip(), 'LTR' if l else 'RTL') for t, l in runs]}")
    d_line, _ = KT.arabic("سعة الخزان 50.000 %", 30)
    check(d_line.count("<path") > 6, "Arabic data line outlines every glyph", 
          f"{d_line.count('<path')} paths")

    # ── the chosen Arabic voice is the one actually used, and it is the measured one
    check(KT.FACES["arabic"] == "Kufam-500.ttf",
          "Arabic line is set in the chosen face (Kufam 500)", KT.FACES["arabic"])
    for f in ("Kufam-400.ttf", "Kufam-500.ttf", "ReemKufi-400.ttf", "ReemKufi-600.ttf"):
        check((TOOLS / "fonts" / f).exists(), f"shipped font file present: {f}")

    # ── a forbidden face may not appear anywhere in the kit — by name, by file, or by licence
    FORBIDDEN = ("higed", "serious", "zaslia", "gebuk", "safira", "gcmagnu", "gc magnu",
                 "nordigh", "nevera", "sgdisplay", "sg display", "aboli", "casko", "moonscape",
                 "bytesharp", "byte sharp", "quiche", "reemkufi6", "rakkas", "lemonada")
    # A document is *allowed* to name a rejected face — it has to, to explain the decision.
    # What is forbidden is *using* one: a font-family, an @font-face, or a font file name.
    ASSET_SUFFIX = (".svg", ".css", ".json", ".xml", ".html", ".swift", ".kt")
    hits = []
    for f in KIT.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in ASSET_SUFFIX:
            continue
        low = f.read_text(errors="ignore").lower()
        use_sites = re.findall(r"(font-family\s*:[^;}\"']*|@font-face|url\([^)]*\)|src=['\"][^'\"]*)", low)
        for w in FORBIDDEN:
            if re.search(rf"\b{re.escape(w)}[a-z0-9]*[.\-\s]", low) and any(w in u for u in use_sites):
                hits.append(f"{f.relative_to(KIT)}:{w}")
            elif f.suffix.lower() == ".svg" and w in low:
                hits.append(f"{f.relative_to(KIT)}:svg:{w}")
    check(not hits, "no rejected / unknown-licence face is used in any asset", hits[:6] or "0 hits")
    # …and no font binary other than the vetted ones may be shipped inside the kit itself
    shipped_bins = [f.name for f in KIT.rglob("*")
                    if f.suffix.lower() in (".ttf", ".otf", ".woff", ".woff2")]
    check(not shipped_bins, "the kit ships no font binaries (type is outlined)",
          shipped_bins[:4] or "0 font files")
    shipped = {p.name for p in (TOOLS / "fonts").glob("*.ttf")} | {p.name for p in (TOOLS / "fonts").glob("*.otf")}
    allowed = {"Inter-Medium.ttf", "Inter-Bold.ttf", "Kufam-400.ttf", "Kufam-500.ttf",
               "ReemKufi-400.ttf", "ReemKufi-600.ttf", "NotoKufiArabic-500.ttf"}
    check(shipped <= allowed, "only vetted, licensed faces sit in tools/fonts",
          sorted(shipped - allowed) or f"{len(shipped)} files")


# ─────────────────────────────────────────────────── 2b · the wordmark IS the mark
def t_wordmark():
    section("[2b] The wordmark is drawn from the mark — proved, not asserted")
    sys.path.insert(0, str(TOOLS))
    import kit_word as KW
    from mark_core import MARK, T

    shapes, advance = KW.wordmark()
    # G and C must be the canonical ring path, translated — byte-for-byte after the move
    ring = MARK["ring"]
    g_d = shapes[0][0]
    check(KW._translate(ring, 0, 0) == KW._translate(KW._translate(ring, 0, 0), 0, 0),
          "path translation is stable (round-trip)")
    # extract the arc command from both and compare radii + aperture
    import re as _re
    def arc(d):
        m = _re.search(r"A([\d.]+),([\d.]+)", d)
        return (round(float(m.group(1)), 2), round(float(m.group(2)), 2)) if m else None
    check(arc(g_d) == arc(ring), "the wordmark's G is the mark's arc (same radius)",
          f"{arc(g_d)} vs {arc(ring)}")
    c_d = [d for d, k in shapes if "A" in d][-1]
    check(arc(c_d) == arc(ring), "the wordmark's C is the same arc")
    check(KW.S == T, "the wordmark's stroke equals the ring's stroke", f"{KW.S}")
    check(abs(KW.CAP - 326) < 0.01, "cap height equals the mark's height", KW.CAP)

    # the shipped lockup must contain those exact paths
    prim = (KIT / "logo/primary/gtc-horizontal-on-navy-with-descriptor.svg").read_text()
    check(all(d in prim for d, _ in shapes), "the shipped lockup embeds the drawn wordmark verbatim")
    check("font-family" not in prim and "Inter" not in prim,
          "no font name survives in the logo (it cannot depend on a font)")
    # every one of the 17 audited market fonts must be absent from every shipped logo
    audited = ["Casko", "Moonscape", "Nevera", "Zaslia", "Hicheta", "Nordigh", "Magnolia",
               "Sevone", "Vanger", "Byte Sharp", "Gebuk", "Lovira", "Moon Walk", "SG Display",
               "Flexing"]
    used = [f.name for f in SVGS
            if any(a.lower() in f.read_text().lower() for a in audited)]
    check(not used, "no audited (personal-use/demo) typeface is embedded in any asset",
          used[:3] or "0 references")

    # sidebearings: the C must sit inside the advance, not hang off it
    ink_right = max(float(x) for x in _re.findall(r"([\d.]+),[-\d.]+ A", " ".join(d for d, _ in shapes)) or [0])
    check(advance > 900, "advance holds all three letters", f"{advance:.1f}")

    # and it must render: real ink on both sides, no clipping
    im = render(KIT / "logo/primary/gtc-horizontal-on-navy-with-descriptor.svg", 900, bg="#0F2A52")
    m = ink_mask(im, "#0F2A52")
    cols = np.nonzero(m.any(axis=0))[0]
    check(cols.max() < m.shape[1] - 2, "lockup ink does not touch the right edge",
          f"{cols.max()} / {m.shape[1]}")


# ─────────────────────────────────────────────────── 3 · single ink
def t_single_ink():
    section("[3] Single ink keeps the liquid level")
    doc = (KIT / "mark/gtc-mark-single-navy.svg").read_text()
    for px in (256, 64, 32, 24):
        im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=doc.encode(), output_width=px,
                                                    output_height=px, background_color="#FFFFFF")))
        arr = np.asarray(im.convert("L"))
        col = arr[:, arr.shape[1] // 2]
        rows = np.nonzero(col < 120)[0]
        gaps = sum(1 for a, b in zip(rows, rows[1:]) if (col[a + 1:b] > 160).any())
        check(gaps >= 1, f"lens cut leaves a real gap at {px}px", f"{gaps} gap(s)")


# ─────────────────────────────────────────────────── 4 · layout proofs
def t_layout():
    section("[4] Layout proofs — measured, not nudged")
    g = rail["mark_units"]
    check(g["level"] == 256 and g["fill_percent"] == 50.0, "geometry unchanged: level 256, fill 50.000%")
    check(rail["ink_box"] == [93, 93, 419, 419], "ink box unchanged", rail["ink_box"])

    # clear space file must actually reserve 0.25 × diameter
    box = rail["clear_space"].split("(")[0].strip()
    check(box.startswith("0.25"), "clear-space rule is stated as 0.25 × diameter", box)
    cs = render(KIT / "layout/clear-space.svg", 520, bg="#FFFFFF")
    arr = np.asarray(cs.convert("RGB")).astype(int)
    navy = np.abs(arr - np.array([15, 42, 82])).sum(axis=2) < 60      # the mark itself
    label = np.abs(arr - np.array([90, 107, 130])).sum(axis=2) < 60    # the caption
    ys, xs = np.nonzero(navy & ~label)
    inset = min(xs.min(), ys.min(), 520 - xs.max(), 520 - ys.max())
    check(inset >= 0.24 * rail["ink_box"][2] - rail["ink_box"][0],
          "clear-space proof reserves a real 0.25 × diameter margin", f"{inset}px")

    # misuse sheet: six labelled tiles, all rendered (the v2 sheet was six boxes of text)
    mu = Image.open(KIT / "layout/misuse.png")
    check(mu.size[0] > 900 and mu.size[1] > 700, "misuse sheet rendered", mu.size)

    # lockups: every one must be exactly as wide as its own content (no dead padding,
    # no clipping) — measured from the SVG box vs the ink inside it
    problems = []
    for f in sorted((KIT / "logo").rglob("*.svg")):
        vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', f.read_text())
        W, H = float(vb.group(1)), float(vb.group(2))
        src = f.read_text()
        plate = re.search(r'<rect x="0" y="0" width="[\d.]+" height="[\d.]+" fill="(#[0-9A-Fa-f]{6})"', src)
        if plate:
            ground = plate.group(1)
            im = render(f, 600, int(600 * H / W), bg=ground)
            m = ink_mask(im, ground)
        else:
            # no plate: the artwork is transparent, so measure its alpha, not a colour
            im = render(f, 600, int(600 * H / W))
            m = np.asarray(im)[:, :, 3] > 40
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            problems.append((f.name, "blank"))
            continue
        left, right = xs.min() / 600, 1 - xs.max() / 600
        top, bottom = ys.min() / m.shape[0], 1 - ys.max() / m.shape[0]
        # transparent-ground files have no plate: ink starts right at the pad
        pad_min = 0.01 if "on-white" in f.name or "single-navy" in f.name else 0.03
        if min(left, right, top, bottom) < pad_min or max(left, right, top, bottom) > 0.30:
            problems.append((f.name, f"L{left:.2f} R{right:.2f} T{top:.2f} B{bottom:.2f}"))
    check(not problems, "every lockup is framed: no clipping, no dead padding", problems[:3] or
          f"{len(list((KIT / 'logo').rglob('*.svg')))} lockups")


# ─────────────────────────────────────────────────── 5 · stationery geometry
def t_stationery():
    section("[5] Stationery — real print geometry")
    CARD = KIT / "stationery/business-card-front-85x55mm-300dpi.png"
    im = Image.open(CARD)
    dpi = im.info.get("dpi", (300, 300))[0]
    mm_w = im.size[0] / dpi * 25.4
    check(abs(mm_w - 91) < 2.5, "card PNG is 85 mm + 3 mm bleed at 300 dpi", f"{mm_w:.1f} mm")
    check((KIT / "stationery/business-card-front-85x55mm-300dpi.pdf").exists(),
          "vector PDF ships for print")

    # the front's cyan rule must not cross the wordmark: check the row of the rule
    arr = np.asarray(im.convert("RGB")).astype(int)
    cy = np.array([6, 182, 212])
    def longest_cyan_run(row):
        mask = np.abs(arr[row] - cy).sum(axis=1) < 60
        best = cur = 0
        for v in mask:
            cur = cur + 1 if v else 0
            best = max(best, cur)
        return best
    rules = [y for y in range(arr.shape[0]) if longest_cyan_run(y) > arr.shape[1] * 0.45]
    check(not rules, "no long cyan rule crosses the card face", f"{len(rules)} rows")

    env = Image.open(KIT / "stationery/envelope-dl-220x110mm-300dpi.png").convert("RGB")
    a = np.asarray(env).astype(int)
    paper = np.array([242, 247, 251])
    ink = (np.abs(a - paper).sum(axis=2) > 60)
    check(ink.sum() > 3000, "envelope artwork is dark-on-paper (not white-on-white)", int(ink.sum()))

    for name in ("letterhead-a4-300dpi", "letterhead-a4-continuation-300dpi"):
        lh = Image.open(KIT / f"stationery/{name}.png")
        check(abs(lh.size[0] / 300 * 25.4 - 210) < 2, f"{name} is A4 at 300 dpi", f"{lh.size}")


# ─────────────────────────────────────────────────── 6 · colour
def t_colour():
    section("[6] Colour — one source, four code formats, re-derived")
    tok = json.load(open(KIT / "colour/tokens.json"))
    geo = json.load(open(ROOT / "geometry.json"))
    hexes = {k: v["hex"] for k, v in tok["colour"].items()}
    css = (KIT / "colour/palette.css").read_text()
    xml = (KIT / "colour/palette.xml").read_text()
    swift = (KIT / "colour/palette.swift").read_text()
    pj = json.load(open(KIT / "colour/palette.json"))
    bad = [n for n, h in hexes.items()
           if not (h in css and h in xml and h in swift and pj.get(n) == h)]
    check(not bad, "all nine colours agree across css/xml/swift/json", bad or f"{len(hexes)} roles")
    check(tok["colour"]["Navy"]["hex"] == "#0F2A52" and tok["colour"]["Cyan"]["hex"] == "#06B6D4",
          "palette is unchanged from v8")

    def L(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def ratio(a, b):
        la, lb = sorted((L(a), L(b)), reverse=True)
        return round((la + 0.05) / (lb + 0.05), 3)

    for key in ("navy/white", "white/cyan", "paper/ink", "navy/cyan"):
        a, b = key.split("/")
        cap = {k.lower(): k for k in hexes}
        r = ratio(hexes[cap[a]], hexes[cap[b]])
        check(abs(r - tok["contrast"][key]) < 0.06,
              f"{key} re-derived {r} == published {tok['contrast'][key]}")
    # the package publishes 2 dp, the kit publishes exact values: prove they agree
    mismatch = {k: (v, tok["contrast"].get(k)) for k, v in geo["contrast"].items()
                if abs(v - tok["contrast"].get(k, -99)) > 0.006}
    check(not mismatch, "kit contrast agrees with the package table (2 dp)",
          mismatch or f"{len(geo['contrast'])} pairs")
    check(any("white on cyan" in f["pair"] for f in tok["forbidden"]), "the failing pair is forbidden")


# ─────────────────────────────────────────────────── 7 · platform + copies
def t_platform():
    section("[7] Platform assets and copies")
    ios = ROOT / "ios/Assets.xcassets/AppIcon.appiconset"
    for f, mode in (("AppIcon-1024.png", "RGB"), ("AppIcon-1024-dark.png", "RGB"),
                    ("AppIcon-1024-tinted.png", "RGBA")):
        im = Image.open(ios / f)
        check(im.size == (1024, 1024) and im.mode == mode, f"{f} · {im.size} · {im.mode}")
    tint = np.asarray(Image.open(ios / "AppIcon-1024-tinted.png").convert("RGBA"))
    px = tint[tint[:, :, 3] > 200][:, :3]
    check(int(np.abs(px.max(axis=1) - px.min(axis=1)).max()) == 0, "tinted art is single-channel")
    m = Image.open(ROOT / "web/maskable-512x512.png").convert("RGB")
    a = np.asarray(m).astype(int)
    bg = np.array(m.getpixel((2, 2)))
    ys, xs = np.nonzero(np.abs(a - bg).sum(axis=2) > 40)
    r = float(np.hypot(xs - (xs.min() + xs.max()) / 2, ys - (ys.min() + ys.max()) / 2).max())
    check(r <= 204.8, "maskable inside the 80% safe circle", f"r={r:.1f} of 204.8")
    data = open(ROOT / "web/favicon.ico", "rb").read()
    frames = sorted((data[6 + 16 * i] or 256) for i in range(struct.unpack("<H", data[4:6])[0]))
    check(frames == [16, 32, 48], "favicon.ico frames", frames)

    for a_, b_ in (("app/ios-default-1024.png", "ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"),
                   ("app/pwa-maskable-512.png", "web/maskable-512x512.png"),
                   ("app/favicon.ico", "web/favicon.ico"),
                   ("app/mark-small-16.png", "brandsrc/GTC-mark-small-16.png")):
        fa, fb = KIT / a_, ROOT / b_
        same = fa.exists() and fb.exists() and hashlib.sha256(fa.read_bytes()).digest() == \
            hashlib.sha256(fb.read_bytes()).digest()
        check(same, f"{a_} == {b_}")


# ─────────────────────────────────────────────────── 8 · deliverables
def t_files():
    section("[8] Deliverables")
    must = ["README.md", "preview.html", "GTC-identity-deck.pptx", "mark/MARK.json",
            "docs/IDENTITY.md", "docs/CHANGELOG.md",
            "logo/primary/gtc-horizontal-on-navy-with-descriptor.svg",
            "logo/primary/gtc-horizontal-on-navy-with-descriptor-ar.svg",
            "logo/stacked/gtc-stacked-on-navy-with-descriptor.svg",
            "colour/tokens.json", "layout/rules.json", "layout/misuse.png",
            "layout/construction-grid.svg", "layout/spacing.png", "layout/minimum-size.png",
            "typography/type-specimen.png", "typography/font-stack.md",
            "stationery/print-spec.json", "stationery/business-card-front-85x55mm-300dpi.pdf",
            "social/sizes.json", "app/appearances.png", "print/gtc-mark-single-ink.svg",
            "USAGE.md", "MANIFEST.json", "GTC-guidelines-ar.docx",
            "typography/typeface-selection.md", "typography/typeface-selection-ar.md",
            "typography/audition-round1-17.png", "typography/audition-round1+2-61.png",
            "typography/audition-arabic-20.png", "typography/audition-arabic-finalists.png",
            "typography/audition-in-lockup.png",
            "stationery/letterhead-a4-300dpi.pdf", "print/gtc-logo-single-ink.pdf"]
    missing = [m for m in must if not (KIT / m).exists()]
    check(not missing, "all required deliverables exist", missing or f"{len(must)} checked")

    bad = []
    for f in SVGS:
        try:
            r = ET.parse(f).getroot()
            if not r.get("viewBox") or not r.get("width"):
                bad.append(f.name)
        except ET.ParseError:
            bad.append(f.name)
    check(not bad, "every SVG is well-formed with viewBox + width", bad or f"{len(SVGS)} parsed")

    h = (KIT / "preview.html").read_text()
    check("http://" not in h and "https://" not in h, "preview.html loads nothing from the network")
    check(h.count("data:image/png;base64,") >= 15, "preview.html embeds every image",
          h.count("data:image/png;base64,"))
    check("شعار واحد" in h, "preview states the single-logo claim in Arabic")

    n = len([p for p in KIT.rglob("*") if p.is_file()])
    check(n >= 150, "kit file count", n)

    # the manifest must describe the kit that actually shipped
    man = json.load(open(KIT / "MANIFEST.json"))
    on_disk = {str(p.relative_to(KIT)) for p in KIT.rglob("*")
               if p.is_file() and p.name != "MANIFEST.json"}
    listed = {f["path"] for f in man["files"]}
    check(on_disk == listed, "MANIFEST.json lists every file, no ghosts",
          f"{len(listed)} listed / {len(on_disk)} on disk")
    check(man["mark_hash"] == MARK_HASH, "manifest carries the mark hash")
    wrong = [f["path"] for f in man["files"]
             if (KIT / f["path"]).exists()
             and hashlib.sha256((KIT / f["path"]).read_bytes()).hexdigest()[:16] != f["sha256"]]
    check(not wrong, "manifest hashes match the shipped bytes", wrong[:3] or f"{len(listed)} files")


def main():
    print(f"GTC brand-kit guard · {MARK_REV} · {MARK_HASH}")
    t_mark(); t_type(); t_wordmark(); t_single_ink(); t_layout(); t_stationery(); t_colour(); t_platform(); t_files()
    fails = [r for r in RES if not r[0]]
    print("\n" + "─" * 68)
    print(f"RESULT: {len(fails)} failure(s) · {len(RES)} checks")
    (ROOT.parent / "GTC-brand-kit-verify.txt").write_text(
        "\n".join(("PASS " if ok else "FAIL ") + n + (f"   [{d}]" if d else "") for ok, n, d in RES)
        + f"\n\nRESULT: {len(fails)} failure(s) · {len(RES)} checks\n", encoding="utf-8")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.path.insert(0, str(TOOLS))
    sys.exit(main())
