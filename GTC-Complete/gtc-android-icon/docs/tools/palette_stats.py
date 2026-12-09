"""
Palette statistics for the tank/liquid category.

The GTC palette (navy ground + white + cyan) was frozen by the client, and that decision
is not up for review. What this script answers is a different, factual question:
*how common is that palette in the category?*  If it is common, then in-category
differentiation must be carried by structure, and the report has to say so.

Classification is by the icon's dominant background colour (mode of a coarse
quantisation) and by whether a cyan-family accent occupies >2% of the pixels.

Output: validation/palette_stats.json
"""
import glob, json, os
import numpy as np
from PIL import Image
from matplotlib.colors import rgb_to_hsv

BASE = "/home/user/validation"


def classify(rgb):
    r, g, b = [min(1.0, max(0.0, c / 255.0)) for c in rgb]
    h, s, v = rgb_to_hsv([r, g, b])
    h *= 360
    if v < 0.22:
        return "near-black"
    if s < 0.10:
        return "white / light grey" if v > 0.75 else "grey"
    if 180 <= h <= 210 and s > 0.35:
        fam = "navy / deep blue"
    elif 200 < h <= 250:
        fam = "blue"
    elif 160 <= h < 200 and v > 0.7:
        fam = "cyan / teal"
    elif h < 20 or h > 340:
        fam = "red / orange"
    elif 20 <= h < 70:
        fam = "yellow / gold"
    elif 70 <= h < 160:
        fam = "green"
    else:
        fam = "purple / magenta"
    return fam


def analyse(im):
    im = im.convert("RGB").resize((128, 128), Image.LANCZOS)
    a = np.asarray(im).astype(int)
    q = (a // 12)
    vals, counts = np.unique(q.reshape(-1, 3), axis=0, return_counts=True)
    bg = np.minimum(vals[counts.argmax()] * 12 + 6, 255)
    hsv = rgb_to_hsv(a.reshape(-1, 3) / 255.0)
    h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]
    cyan = ((h >= 165) & (h <= 205) & (s > 0.45) & (v > 0.45)).mean()
    navy = ((h >= 195) & (h <= 225) & (s > 0.35) & (v > 0.10) & (v < 0.45)).mean()
    # "container-ish" structure: strong horizontal band of uniform colour = drawn liquid level
    return {"bg_family": classify(bg), "bg_rgb": bg.tolist(),
            "cyan_pixels": round(float(cyan), 4), "navy_pixels": round(float(navy), 4)}


def main():
    rows = [{"name": "GTC (ours)", **analyse(Image.open(f"{BASE}/evidence/gtc_1024.png"))}]
    for p in sorted(glob.glob(f"{BASE}/corpus/play/*.png")):
        rows.append({"name": os.path.basename(p)[:-4], **analyse(Image.open(p))})
    for p in sorted(glob.glob(f"{BASE}/corpus/icons/*.png")):
        rows.append({"name": os.path.basename(p)[:-4], **analyse(Image.open(p))})

    others = rows[1:]
    fams = {}
    for r in others:
        fams[r["bg_family"]] = fams.get(r["bg_family"], 0) + 1
    n = len(others)
    out = {
        "gtc": rows[0],
        "corpus_n": n,
        "background_families": dict(sorted(fams.items(), key=lambda kv: -kv[1])),
        "share_with_blue_or_navy_ground": round(sum(v for k, v in fams.items()
                                                    if k in ("navy / deep blue", "blue")) / n, 3),
        "share_with_cyan_accent_over_2pct": round(sum(1 for r in others if r["cyan_pixels"] > 0.02) / n, 3),
        "share_with_both_blue_ground_and_cyan_accent": round(
            sum(1 for r in others if r["bg_family"] in ("navy / deep blue", "blue")
                and r["cyan_pixels"] > 0.02) / n, 3),
        "rows": rows,
    }
    json.dump(out, open(f"{BASE}/palette_stats.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
