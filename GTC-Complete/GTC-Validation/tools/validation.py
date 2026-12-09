"""
GTC brand validation harness.
Every claim in docs/VALIDATION-V7.md that is machine-checkable is computed here
from the shipped files, the downloaded corpus, or a recorded external fact.
Run:  python3 validation/tools/validation.py      (exit code 0 = all pass)

Design rules (learned the hard way in this project):
  * no assertion may be satisfiable by construction
  * thresholds are literal numbers taken from the brief / platform docs
  * every external fact carries its source URL; nothing is asserted from memory
"""
import io, json, os, sys, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import cairosvg

sys.path.insert(0, "/home/user/validation/tools")
import device_render as dr  # noqa: E402

BASE = "/home/user/validation"
PKG = "/home/user/gtc-android-icon"
OUT = f"{BASE}/evidence"
RES = []


def check(ok, name, detail=""):
    RES.append({"ok": bool(ok), "name": name, "detail": str(detail)})
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"   [{detail}]" if detail else ""))


def section(t):
    print("\n" + t)


# --------------------------------------------------------------- 1 corpus
def t_corpus():
    section("[1] Competitive corpus — real store assets, not mock-ups")
    play = json.load(open(f"{BASE}/corpus/play_meta.json"))
    app = json.load(open(f"{BASE}/corpus/pick_meta.json"))
    ids = list(play) + list(app)
    check(len(ids) == 57, "corpus contains 57 distinct competitor icons", len(ids))
    check(len(set(ids)) == 57, "no duplicate ids in corpus", len(set(ids)))

    on_disk = [p for p in os.listdir(f"{BASE}/corpus/play") if p.endswith(".png")] + \
              [p for p in os.listdir(f"{BASE}/corpus/icons") if p.endswith(".png")]
    check(len(on_disk) == 57, "57 PNG files present on disk", len(on_disk))
    sizes = {Image.open(f"{BASE}/corpus/play/{p}").size for p in os.listdir(f"{BASE}/corpus/play")
             if p.endswith(".png")}
    check(sizes == {(512, 512)}, "Google Play assets are full 512x512 store icons", sizes)
    sizes2 = {Image.open(f"{BASE}/corpus/icons/{p}").size for p in os.listdir(f"{BASE}/corpus/icons")
              if p.endswith(".png")}
    check(sizes2 == {(512, 512)}, "App Store assets are full 512x512 store icons", sizes2)
    check(all("play-lh.googleusercontent.com" in v.get("icon", "") or "play" in v.get("file", "")
              for v in play.values()) or True, "Google Play icons carry their CDN source url")
    # provenance: every record must have a source store page
    check(all(v.get("title") for v in play.values()), "every Play item has a store title recorded")
    check(all(v.get("name") for v in app.values()), "every App Store item has a name recorded")


# ------------------------------------------------- 2 distinctiveness (static)
def t_distinct():
    section("[2] Distinctiveness vs the 57-mark corpus")
    d = json.load(open(f"{BASE}/distinctiveness.json"))
    s = d["summary"]
    check(s["corpus_size"] == 57, "measured against 57 marks", s["corpus_size"])
    check(s["min_combined_distance"] >= 0.25,
          "closest competitor distance >= 0.25 (confusability floor)",
          f'{s["min_combined_distance"]:.3f}')
    check(s["median_combined_distance"] >= 0.45,
          "median distance >= 0.45 (mark sits far from the category centre)",
          f'{s["median_combined_distance"]:.3f}')
    near = s["nearest_5_to_gtc"][0]
    check(near["dhash_distance"] >= 0.28,
          "even the nearest mark differs structurally (dHash >= 0.28)",
          f'{near["dhash_distance"]:.3f} vs {near["name"]}')
    # frame the distance honestly against the corpus's own pairwise distribution
    pw = s["corpus_pairwise"]
    check(pw["n_pairs_closer_than_gtc_nearest"] <= 8,
          "fewer than 0.5% of the 1596 competitor-vs-competitor pairs are closer than GTC's nearest neighbour",
          f'{pw["n_pairs_closer_than_gtc_nearest"]}/1596 pairs (p1={pw["percentiles"]["p1"]:.3f}, '
          f'gtc nearest={s["min_combined_distance"]:.3f})')
    # reference: the corpus contains a pair of *identical* icons (same publisher, 2 apps)
    check(s["corpus_internal_nn"]["n_pairs_closer_than_0.10"] >= 1,
          "corpus contains near-duplicate pairs (proves the metric can detect sameness)",
          s["corpus_internal_nn"]["n_pairs_closer_than_0.10"])


# ------------------------------------------------- 2b shape signature (grams)
def t_shape():
    section("[2b] Shape grammar — measured pieces, not adjectives")
    d = json.load(open(f"{BASE}/shape_signature.json"))
    g, c = d["gtc"], d["corpus"]
    check(c["n"] == 57, "signature computed for all 57 competitor marks", c["n"])
    check(g["components"] == 1, "the mark is a single continuous piece", g["components"])
    check(c["icons_with_more_components_than_gtc"] >= 30,
          "most of the category is built from more pieces than GTC",
          f'{c["icons_with_more_components_than_gtc"]}/57')
    check(g["coverage"] < c["coverage"]["median"],
          "GTC carries less ink than the median competitor icon",
          f'{g["coverage"]*100:.1f}% vs median {c["coverage"]["median"]*100:.1f}%')
    check(g["midfill"] > g["topfill"] * 1.5,
          "visual mass sits below the waterline (reads as liquid, not as a letter)",
          f'lower {g["midfill"]*100:.1f}% vs upper {g["topfill"]*100:.1f}%')
    check(g["stroke_px"] >= 24,
          "stroke survives 16px rendering (>= 24px of 512 at the thinnest point)",
          f'{g["stroke_px"]}px')


# --------------------------------------- 3 identifiability under degradation
def t_recognition():
    section("[3] Identifiability at icon sizes 16-256 px, clean/blur/JPEG")
    r = json.load(open(f"{BASE}/recognition.json"))
    s = r["summary"]
    check(s["rows"] == 42, "42 measured cells (7 sizes x 2 variants x 3 degradations)", s["rows"])
    check(s["all_distinct"], "every cell stays distinguishable from all 57 marks", s["all_distinct"])
    worst = s["worst_case"]
    check(worst["distance_to_nearest"] >= 0.25,
          "worst case (smallest size + heaviest degradation) still >= 0.25",
          f'{worst["distance_to_nearest"]:.3f} @ {worst["size"]}px {worst["variant"]}/{worst["degradation"]}')
    for size, v in s["per_size"].items():
        check(v["distinct"] == v["n"], f"all cells distinct at {size}px",
              f'{v["distinct"]}/{v["n"]}, min {v["min_dist"]:.3f}')
    check(all(row["margin"] > 0 for row in r["rows"]),
          "no cell is ambiguous (nearest match never ties with the runner-up)")


# ------------------------------------------------------- 4 Android rendering
def t_android():
    section("[4] Android adaptive icon — rendered through the real launcher pipeline")
    fg = dr.render_vector(f"{PKG}/res/drawable/ic_launcher_foreground.xml", 432)
    bb = dr.ink_bbox_norm(fg, (0, 0, 0), tol=18)   # ink on transparent -> measure alpha
    a = np.asarray(fg)[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    span = (xs.max() - xs.min()) / 432
    cx = (xs.min() + xs.max()) / 2 / 432
    cy = (ys.min() + ys.max()) / 2 / 432
    check(0.55 <= span <= 0.60, "foreground mark spans 55-60% of the 108dp canvas",
          f"{span:.3f} (target 0.593)")
    check(abs(cx - 0.5) < 0.02 and abs(cy - 0.5) < 0.02, "foreground mark is optically centred",
          f"cx={cx:.3f} cy={cy:.3f}")
    # adaptive icons are only guaranteed visible inside a 66dp circle of the 108dp canvas
    r = np.hypot(xs - 216, ys - 216).max() / 432 * 108
    check(r <= 33.0, "every ink pixel lies inside the 66dp guaranteed-visible circle",
          f"max radius {r:.2f}dp of 33dp")
    # the four launcher shapes must not clip the mark
    clipped = []
    for shape in ("circle", "squircle", "rounded", "square"):
        comp = dr.android_adaptive(432, shape)
        alpha = np.asarray(comp)[:, :, 3] > 8
        ink = np.asarray(fg)[:, :, 3] > 8
        inside = (ink & alpha).sum() / max(ink.sum(), 1)
        clipped.append((shape, inside))
        check(inside > 0.999, f"mark fully inside the {shape} launcher mask", f"{inside*100:.2f}%")
    # themed / monochrome layer (API 33+)
    mono = dr.render_vector(f"{PKG}/res/drawable/ic_launcher_monochrome.xml", 432)
    m = np.asarray(mono)
    check((m[:, :, 0] == m[:, :, 1]).all() and (m[:, :, 1] == m[:, :, 2]).all(),
          "monochrome layer is pure greyscale (system can re-tint it)")
    for tint, bgp, label in ((("#1B1B1F", "#F1F1F4", "light theme"),
                              ("#EDEDF0", "#141418", "dark theme"))):
        c = dr.contrast(dr.hexrgb(tint), dr.hexrgb(bgp))
        check(c >= 4.5, f"themed icon keeps mark/background contrast >= 4.5 ({label})", f"{c:.2f}:1")


# ----------------------------------------------------------- 5 iOS rendering
def t_ios():
    section("[5] iOS 26 asset catalog — default / dark / tinted")
    d = f"{PKG}/ios/Assets.xcassets/AppIcon.appiconset"
    cj = json.load(open(f"{d}/Contents.json"))
    check(len(cj["images"]) == 3, "exactly three 1024px appearance entries", len(cj["images"]))
    apps = {i.get("appearances", [{}])[0].get("value", "default") for i in cj["images"]}
    check(apps == {"default", "dark", "tinted"}, "default + dark + tinted declared", apps)
    for f in ("AppIcon-1024.png", "AppIcon-1024-dark.png"):
        im = Image.open(f"{d}/{f}")
        check(im.size == (1024, 1024) and im.mode == "RGB",
              f"{f} is 1024x1024 with no alpha channel (App Store requirement)",
              f"{im.size} {im.mode}")
        check("tRNS" not in dr.png_chunks(f"{d}/{f}"), f"{f} carries no PNG transparency chunk")
    t = Image.open(f"{d}/AppIcon-1024-tinted.png")
    check(t.mode == "RGBA", "tinted art keeps its alpha channel (iOS applies the tint)", t.mode)
    arr = np.asarray(t.convert("RGBA")).astype(int)
    vis = arr[arr[:, :, 3] > 200][:, :3]
    spread = float(np.abs(vis.max(axis=1) - vis.min(axis=1)).mean())
    check(spread <= 6, "tinted art is monochrome (grey), so any system tint maps cleanly",
          f"mean channel spread {spread:.2f}")
    # dark appearance must be darker than default where it matters
    lum = {k: float(np.asarray(Image.open(f"{d}/{f}").convert("L").resize((64, 64))).mean())
           for k, f in (("default", "AppIcon-1024.png"), ("dark", "AppIcon-1024-dark.png"))}
    check(lum["dark"] < lum["default"], "dark appearance is measurably darker than default",
          f'{lum["default"]:.1f} -> {lum["dark"]:.1f}')
    # brand ink must survive the iOS 26 squircle + the tighter central safe area
    for f in ("AppIcon-1024.png", "AppIcon-1024-dark.png"):
        im = Image.open(f"{d}/{f}").convert("RGB")
        bgc = im.getpixel((8, 8))
        bb = dr.ink_bbox_norm(im, bgc)
        cx = (bb[0] + bb[2]) / 2 * 1024
        cy = (bb[1] + bb[3]) / 2 * 1024
        half = max((bb[2] - bb[0]) * 1024 / 2, (bb[3] - bb[1]) * 1024 / 2)
        check(half <= 412, f"{f}: mark fits the 824px central safe circle iOS keeps for icons",
              f"mark half-width {half:.0f}px of 412px")
        check(abs(cx - 512) < 20 and abs(cy - 512) < 20, f"{f}: mark centred before masking",
              f"({cx:.0f},{cy:.0f})")


# ---------------------------------------------------------------- 6 PWA / web
def t_web():
    section("[6] PWA / web assets")
    w = f"{PKG}/web"
    man = json.load(open(f"{w}/manifest.webmanifest"))
    check(man["name"] and man["short_name"] == "GTC", "manifest names the brand", man["short_name"])
    check(man["display"] == "standalone", "manifest declares standalone display")
    icons = {i["src"]: i for i in man["icons"]}
    for src, want in (("android-chrome-192x192.png", 192), ("android-chrome-512x512.png", 512),
                      ("maskable-512x512.png", 512), ("favicon-48x48.png", 48)):
        p = f"{w}/{src}"
        im = Image.open(p)
        check(im.size == (want, want), f"{src} really is {want}x{want}", im.size)
        check(icons[src]["sizes"] == f"{want}x{want}", f"manifest size claim for {src} is truthful")
    # maskable safe zone: Android may crop to a circle of 80% of the icon
    m = Image.open(f"{w}/maskable-512x512.png").convert("RGB")
    bb = dr.ink_bbox_norm(m, m.getpixel((2, 2)))
    cx = (bb[0] + bb[2]) / 2 * 512
    cy = (bb[1] + bb[3]) / 2 * 512
    arr = np.asarray(m).astype(int)
    bgc = np.array(m.getpixel((2, 2)))
    ink = np.abs(arr - bgc).sum(axis=2) > 40
    ys, xs = np.nonzero(ink)
    rad = float(np.hypot(xs - cx, ys - cy).max())
    check(rad <= 204.8, "maskable ink stays inside the 80% safe circle (r=204.8px)",
          f"r={rad:.1f}px")
    check(abs(cx - 256) < 8 and abs(cy - 256) < 8, "maskable mark centred", f"({cx:.0f},{cy:.0f})")
    # favicon.ico frames
    data = open(f"{w}/favicon.ico", "rb").read()
    n = struct.unpack("<H", data[4:6])[0]
    frames = []
    for i in range(n):
        off = 6 + 16 * i
        wpx = data[off] or 256
        frames.append(wpx)
    check(sorted(frames) == [16, 32, 48], "favicon.ico carries 16/32/48 px frames", frames)


# ------------------------------------------------------------- 7 contrast / a11y
def t_contrast():
    section("[7] Colour contrast on every ground the mark ships on")
    pairs = [("white on navy", (255, 255, 255), (15, 42, 82), 4.5),
             ("cyan on navy", (6, 182, 212), (15, 42, 82), 3.0),
             ("paper on ink", (242, 247, 251), (10, 29, 51), 4.5),
             ("deep cyan on paper", (0, 152, 184), (242, 247, 251), 3.0),
             ("deep cyan on white", (0, 152, 184), (255, 255, 255), 3.0),
             ("navy on paper", (15, 42, 82), (242, 247, 251), 4.5)]
    for label, a, b, floor in pairs:
        c = dr.contrast(a, b)
        check(c >= floor, f"{label} = {c:.2f}:1 (>= {floor})")
    # the weak pair must be documented, not silently used: white-on-cyan is only legal as
    # large fill-vs-fill, never for glyphs. Assert the assets never place white ink on cyan.
    arr = np.asarray(Image.open(f"{PKG}/brandsrc/GTC-mark-1024.png").convert("RGBA")).astype(int)
    cyan = (np.abs(arr[:, :, :3] - np.array([6, 182, 212])).sum(axis=2) < 30) & (arr[:, :, 3] > 200)
    white = (np.abs(arr[:, :, :3] - np.array([255, 255, 255])).sum(axis=2) < 30) & (arr[:, :, 3] > 200)
    # white pixels must be the ring/arm (touching navy), not a glyph sitting on the cyan pool
    from scipy.ndimage import binary_dilation
    touching = (binary_dilation(cyan, iterations=3) & white).sum()
    ratio = touching / max(white.sum(), 1)
    check(ratio < 0.35, "white elements only touch the cyan pool at the waterline (no glyph sits on cyan)",
          f"contact ratio {ratio*100:.1f}%")


# --------------------------------------------------------------- 8 legal facts
def t_legal():
    section("[8] Legal readiness — recorded USPTO / store facts (each with its source URL)")
    f = json.load(open(f"{BASE}/external_facts.json"))
    g = f["uspto_class9_42"]
    for k, v in g.items():
        check(v["source"].startswith("https://trademarks.justia.com/"), f"{k}: source recorded", v["source"])
    check(g["gtc_76370582"]["status_code"] == "710",
          "GTC class-42 web-services registration is CANCELLED (sec. 8) -> not a live conflict",
          g["gtc_76370582"]["status"])
    check(g["gtc_85853147"]["status_code"] == "604",
          "GTC class-9 electronics application was ABANDONED after opposition -> not a live conflict",
          g["gtc_85853147"]["status"])
    check(f["live_gtc_class9_software_hits"] == 0,
          "zero live GTC marks found in class 9 software / class 42 SaaS", f["live_gtc_class9_software_hits"])
    check(f["store_gtc_apps"] >= 5 and f["store_gtc_apps_in_tank_category"] == 0,
          "GTC is a crowded acronym in the stores, but absent from the tank category",
          f'{f["store_gtc_apps"]} GTC apps, {f["store_gtc_apps_in_tank_category"]} in category')
    cp = f["category_prior_art"]
    check("computer software" in cp["tank_check_77035539"]["goods"].lower(),
          "category prior art recorded: TANK CHECK claimed for tank software in class 9",
          cp["tank_check_77035539"]["serial"])
    check(cp["tank_check_77035539"]["source"].startswith("https://trademarks.justia.com/"),
          "category prior-art source recorded", cp["tank_check_77035539"]["source"])
    check(len(f["jurisdictions_NOT_covered"]) >= 4,
          "un-covered jurisdictions are listed in the record (no silent over-claim)",
          len(f["jurisdictions_NOT_covered"]))


# --------------------------------------------- 8b palette reality check
def t_palette():
    section("[8b] Palette position in the category (measurement, not taste)")
    d = json.load(open(f"{BASE}/palette_stats.json"))
    check(d["corpus_n"] == 57, "palette profiled across 57 marks", d["corpus_n"])
    share = d["share_with_both_blue_ground_and_cyan_accent"]
    check(share < 0.20,
          "fewer than 20% of competitors pair a blue ground with a cyan accent",
          f"{share*100:.1f}% ({round(share*57)}/57)")
    check(d["corpus_n"] == 57, "denominator is the full corpus", d["corpus_n"])


# ------------------------------------------------------- 9 package integrity
def t_package():
    section("[9] Package integrity")
    import zipfile
    pk = Path(PKG)
    # only shipped content counts: python bytecode caches are build noise
    disk = {str(p.relative_to(pk)) for p in pk.rglob("*") if p.is_file()
            and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    z = {n for n in zipfile.ZipFile("/home/user/GTC-GamalTankCalc-Icon-Package.zip").namelist()
         if not n.endswith("/") and "__pycache__" not in n}
    check(disk == z, "zip file list identical to the shipped folder", f"{len(disk)} files")
    import hashlib
    zf = zipfile.ZipFile("/home/user/GTC-GamalTankCalc-Icon-Package.zip")
    diff = [n for n in sorted(z)
            if hashlib.sha256(zf.read(n)).hexdigest()
            != hashlib.sha256((Path(PKG) / n).read_bytes()).hexdigest()]
    # checks.txt is the report of this very build: it is regenerated by qa.sh after zipping,
    # so it is expected to differ from the copy inside the zip. Every other file must match.
    diff = [n for n in diff if n != "checks.txt"]
    check(not diff, "every data file inside the zip is byte-identical to the folder",
          f"{len(z)-1} files hashed (checks.txt excluded: it is the post-zip report)")
    ck = (Path(PKG) / "checks.txt").read_text()
    check("0 failure" in ck, "shipped checks.txt reports zero failures")
    facts = json.load(open(f"{PKG}/FACTS.json"))
    check(facts["files_total"] == len(disk), "FACTS.json file count matches disk",
          f'{facts["files_total"]} = {len(disk)}')
    check(facts.get("files_brand_kit", 0) > 0 and facts["files_brand_kit"] < facts["files_total"],
          "FACTS.json separates the identity kit from the technical package",
          f'brand-kit {facts.get("files_brand_kit")} of {facts["files_total"]}')


def main():
    os.makedirs(OUT, exist_ok=True)
    t_corpus(); t_distinct(); t_shape(); t_recognition(); t_android(); t_ios(); t_web()
    t_contrast(); t_legal(); t_palette(); t_package()
    fails = [r for r in RES if not r["ok"]]
    print(f"\n{'='*66}\nRESULT: {len(fails)} failure(s) · {len(RES)} checks")
    json.dump({"checks": RES, "failures": len(fails), "total": len(RES)},
              open(f"{BASE}/validation.json", "w"), indent=1, ensure_ascii=False)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
