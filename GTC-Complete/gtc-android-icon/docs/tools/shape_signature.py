"""
Shape-signature analysis: what the marks are made of, measured rather than described.

For every icon (GTC + the 57 competitor marks) we derive a signature from the rendered
pixels only:

  coverage          fraction of the icon covered by "ink" (anything that differs from the
                    dominant background colour) — tells how much noise the icon carries
  stroke_px         median stroke thickness = 2 * median(distance-transform of the ink),
                    normalised to a 512px canvas. Thin line-art is the norm in this category;
  components        number of connected ink regions (visual complexity / piece count)
  holes             number of enclosed background regions (Euler characteristic)
  midfill           fraction of the lower half that is filled — separates "container with a
                    liquid level" from "outline drawing"

Output: validation/shape_signature.json
"""
import glob, json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

BASE = "/home/user/validation"
S = 512


def signature(im):
    im = im.convert("RGB").resize((S, S), Image.LANCZOS)
    a = np.asarray(im).astype(int)
    # dominant colour = background (mode of a coarse quantisation)
    q = (a // 16).reshape(-1, 3)
    vals, counts = np.unique(q, axis=0, return_counts=True)
    bg = vals[counts.argmax()] * 16 + 8
    ink = (np.abs(a - bg).sum(axis=2) > 40)
    coverage = float(ink.mean())

    dt = ndi.distance_transform_edt(ink)
    stroke = float(np.median(dt[ink]) * 2) if ink.any() else 0.0

    lab, n = ndi.label(ink)
    sizes = ndi.sum(ink, lab, range(1, n + 1))
    big = int((sizes > 0.005 * S * S).sum())

    # holes: background regions fully enclosed by ink
    bgmask = ~ink
    lab2, n2 = ndi.label(bgmask)
    border = set(lab2[0, :]) | set(lab2[-1, :]) | set(lab2[:, 0]) | set(lab2[:, -1])
    holes = int(sum(1 for i in range(1, n2 + 1)
                    if i not in border and (lab2 == i).sum() > 0.002 * S * S))

    midfill = float(ink[S // 2:, :].mean())
    topfill = float(ink[:S // 2, :].mean())
    return {"coverage": round(coverage, 4), "stroke_px": round(stroke, 1),
            "components": big, "holes": holes,
            "midfill": round(midfill, 4), "topfill": round(topfill, 4)}


def main():
    rows = []
    gtc = Image.open(f"{BASE}/evidence/gtc_1024.png")
    rows.append({"name": "GTC (ours)", "src": "brand", **signature(gtc)})
    for p in sorted(glob.glob(f"{BASE}/corpus/play/*.png")):
        rows.append({"name": os.path.basename(p)[:-4], "src": "Google Play",
                     **signature(Image.open(p))})
    for p in sorted(glob.glob(f"{BASE}/corpus/icons/*.png")):
        rows.append({"name": os.path.basename(p)[:-4], "src": "App Store",
                     **signature(Image.open(p))})

    others = rows[1:]
    strokes = sorted(r["stroke_px"] for r in others)
    covs = sorted(r["coverage"] for r in others)
    g = rows[0]
    out = {
        "gtc": g,
        "corpus": {
            "n": len(others),
            "stroke_px": {"median": round(float(np.median(strokes)), 1), "p90": round(float(np.percentile(strokes, 90)), 1),
                          "max": strokes[-1]},
            "coverage": {"median": round(float(np.median(covs)), 3), "p90": round(float(np.percentile(covs, 90)), 3),
                         "max": covs[-1]},
            "components": {"median": int(np.median([r["components"] for r in others])),
                           "max": max(r["components"] for r in others)},
            "icons_with_more_components_than_gtc": int(sum(1 for r in others if r["components"] > g["components"])),
            "icons_with_thinner_stroke_than_gtc": int(sum(1 for r in others if r["stroke_px"] < g["stroke_px"])),
        },
        "rows": rows,
    }
    json.dump(out, open(f"{BASE}/shape_signature.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
