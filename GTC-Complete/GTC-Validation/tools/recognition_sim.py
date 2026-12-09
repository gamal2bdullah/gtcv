"""
Degradation / identifiability test for the GTC mark.

NOT a human recognition test. It is a machine measurement of one specific question:
"at size S and degradation D, does the mark remain uniquely distinguishable from a
corpus of 57 real competitor icons in the same category?"

Pipeline (identical for the mark and for every corpus icon, so it is fair):
  1. rasterise / load at the test size S (mark: from SVG at S, corpus: downscale to S)
  2. upscale back to 128x128 with Lanczos (models the loss of detail)
  3. apply the degradation (none / blur / jpeg)
  4. fingerprint = dHash(8x8) + HSV histogram + edge grid
  5. nearest neighbour inside the corpus; report whether the closest match is
     "not GTC" (correct: GTC is unique) and the margin to the runner-up.

Outputs validation/recognition.json  +  validation/recognition.csv
"""
import json, glob, os, io, csv
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
import cairosvg

BASE = "/home/user/validation"
SVG_NAVY = "/home/user/gtc-android-icon/brandsrc/GTC-icon-navy.svg"
SVG_MONO = "/home/user/gtc-android-icon/brandsrc/GTC-mark-mono.svg"

SIZES = [256, 128, 64, 48, 32, 24, 16]


def render_static(svg, size, bg=None, fg=None):
    kw = {}
    if bg:
        kw["background_color"] = bg
    png = cairosvg.svg2png(url=svg, output_width=size, output_height=size, **kw)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    if fg:  # mono svg is transparent; flatten onto white with chosen ink
        rgb = tuple(int(fg.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
        plate = Image.new("RGBA", im.size, rgb + (255,))
        plate.alpha_composite(im)
        im = plate
    else:
        plate = Image.new("RGBA", im.size, (255, 255, 255, 255))
        plate.alpha_composite(im)
        im = plate
    return im.convert("RGB")


def degrade(im, mode, size):
    if mode == "clean":
        return im
    if mode == "blur":
        r = {256: 1.5, 128: 1.0, 64: 0.8, 48: 0.7, 32: 0.6, 24: 0.5, 16: 0.45}[size]
        return im.filter(ImageFilter.GaussianBlur(r))
    if mode == "jpeg":
        q = {256: 45, 128: 35, 64: 25, 48: 20, 32: 15, 24: 10, 16: 8}[size]
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q)
        b.seek(0)
        return Image.open(b).convert("RGB")
    raise ValueError(mode)


HASH_S = 16          # 16x16 gradient bits = 256 bits


def dhash128(im):
    a = np.asarray(im.convert("L").resize((HASH_S + 1, HASH_S), Image.LANCZOS), dtype=int)
    return (a[:, 1:] > a[:, :-1]).flatten()


def hist(im):
    h = np.asarray(im.convert("HSV").resize((48, 48), Image.LANCZOS), dtype=float).reshape(-1, 3)
    idx = ((h[:, 0] // 32) * 16 + (h[:, 1] // 64) * 4 + (h[:, 2] // 64)).astype(int)
    v = np.bincount(idx, minlength=128).astype(float)
    return v / v.sum()


def edge(im, g=4):
    a = np.asarray(im.convert("L").resize((128, 128), Image.LANCZOS), dtype=float)
    gx = np.abs(np.diff(a, axis=1))[:-1, :]
    gy = np.abs(np.diff(a, axis=0))[:, :-1]
    e = gx + gy
    n = 128 // g
    v = np.array([[e[r * n:(r + 1) * n, c * n:(c + 1) * n].mean() for c in range(g)] for r in range(g)]).flatten()
    return v / (v.sum() + 1e-9)


def dist(a, b):
    dD = float((a["d"] != b["d"]).sum()) / float(a["d"].size)
    da, db = a["h"] + 1e-6, b["h"] + 1e-6
    dC = float(np.sqrt(np.sum((da - db) ** 2 / (da + db)) / 2))
    dE = float(np.abs(a["e"] - b["e"]).sum() / 2)
    return 0.5 * dD + 0.3 * min(dC, 1.0) + 0.2 * dE, dD, dC, dE


def corpus_items():
    meta = {**json.load(open(f"{BASE}/corpus/play_meta.json")), **json.load(open(f"{BASE}/corpus/pick_meta.json"))}
    items = []
    for p in sorted(glob.glob(f"{BASE}/corpus/play/*.png")):
        i = os.path.basename(p)[:-4]
        items.append({"id": i, "name": meta.get(i, {}).get("title", i).replace(" - Apps on Google Play", ""), "file": p})
    for p in sorted(glob.glob(f"{BASE}/corpus/icons/*.png")):
        i = os.path.basename(p)[:-4]
        items.append({"id": i, "name": meta.get(i, {}).get("name", i), "file": p})
    return items


def main():
    items = corpus_items()
    rows = []
    for size in SIZES:
        # corpus rendered at the same size (downscale, then back up)
        cfeat = []
        for it in items:
            im = Image.open(it["file"]).convert("RGB").resize((size, size), Image.LANCZOS)
            im = im.resize((128, 128), Image.LANCZOS)
            cfeat.append({"d": dhash128(im), "h": hist(im), "e": edge(im)})

        for variant, svg, bg, fg in [
            ("navy", SVG_NAVY, None, None),
            ("mono", SVG_MONO, "#FFFFFF", "#0F2A52"),
        ]:
            for mode in ("clean", "blur", "jpeg"):
                base = render_static(svg, size, bg, fg)
                im = degrade(base, mode, size).resize((128, 128), Image.LANCZOS)
                g = {"d": dhash128(im), "h": hist(im), "e": edge(im)}
                scored = []
                for it, f in zip(items, cfeat):
                    c, dD, dC, dE = dist(g, f)
                    scored.append((c, it["name"]))
                scored.sort()
                rows.append({
                    "size": size, "variant": variant, "degradation": mode,
                    "nearest_competitor": scored[0][1],
                    "distance_to_nearest": round(scored[0][0], 4),
                    "runner_up_distance": round(scored[1][0], 4),
                    "margin": round(scored[1][0] - scored[0][0], 4),
                    "distinct": scored[0][0] > 0.15,   # below 0.15 = visually confusable
                })
    with open(f"{BASE}/recognition.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    by_size = {}
    for r in rows:
        by_size.setdefault(r["size"], {"n": 0, "distinct": 0, "min_dist": 1})
        by_size[r["size"]]["n"] += 1
        by_size[r["size"]]["distinct"] += int(r["distinct"])
        by_size[r["size"]]["min_dist"] = min(by_size[r["size"]]["min_dist"], r["distance_to_nearest"])

    summary = {
        "note": "Machine identifiability measurement, not a human recognition test.",
        "corpus_size": len(items),
        "threshold_confusable": 0.15,
        "per_size": {str(k): v for k, v in sorted(by_size.items(), reverse=True)},
        "worst_case": min(rows, key=lambda r: r["distance_to_nearest"]),
        "all_distinct": all(r["distinct"] for r in rows),
        "rows": len(rows),
    }
    json.dump({"summary": summary, "rows": rows}, open(f"{BASE}/recognition.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
