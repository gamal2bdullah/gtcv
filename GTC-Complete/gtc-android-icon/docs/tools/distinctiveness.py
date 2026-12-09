"""
Computational distinctiveness analysis for the GTC mark against a real corpus.
Metrics: dHash (64-bit), colour histogram distance (HSV 8x4x4 -> chi2), edge-density grid (4x4).
Outputs JSON + CSV so every number in the report is reproducible.
"""
import json, os, glob, math
import numpy as np
from PIL import Image

BASE = "/home/user/validation"
GTC = "/home/user/validation/evidence/gtc_1024.png"

def dh(img, s=16):
    im = img.convert("L").resize((s+1, s), Image.LANCZOS)
    a = np.asarray(im, dtype=int)
    return (a[:, 1:] > a[:, :-1]).flatten()

def hist(img):
    im = img.convert("RGB").resize((64, 64), Image.LANCZOS)
    h = np.asarray(im.convert("HSV"), dtype=float).reshape(-1, 3)
    idx = ((h[:, 0] // 32) * 16 + (h[:, 1] // 64) * 4 + (h[:, 2] // 64))
    v = np.bincount(idx.astype(int), minlength=128).astype(float)
    return v / v.sum()

def edgegrid(img, g=4):
    a = np.asarray(img.convert("L").resize((128, 128), Image.LANCZOS), dtype=float)
    gx = np.abs(np.diff(a, axis=1))[:-1, :]
    gy = np.abs(np.diff(a, axis=0))[:, :-1]
    e = gx + gy
    n = 128 // g
    grid = [[e[r*n:(r+1)*n, c*n:(c+1)*n].mean() for c in range(g)] for r in range(g)]
    v = np.array(grid).flatten()
    return v / (v.sum() + 1e-9)

def dist(a, b):
    dD = float((a["d"] != b["d"]).sum()) / float(a["d"].size)
    da, db = a["h"] + 1e-6, b["h"] + 1e-6
    dC = float(np.sqrt(np.sum((da - db) ** 2 / (da + db)) / 2))
    dE = float(np.abs(a["e"] - b["e"]).sum() / 2)
    return 0.5 * dD + 0.3 * min(dC, 1.0) + 0.2 * dE, dD, dC, dE


def load(p):
    im = Image.open(p).convert("RGB")
    if im.size != (128, 128):
        im = im.resize((128, 128), Image.LANCZOS)
    return im

def collect():
    items = []
    for p in sorted(glob.glob(f"{BASE}/corpus/play/*.png")):
        items.append({"src": "Google Play", "id": os.path.basename(p)[:-4], "file": p})
    for p in sorted(glob.glob(f"{BASE}/corpus/icons/*.png")):
        items.append({"src": "App Store", "id": os.path.basename(p)[:-4], "file": p})
    play = json.load(open(f"{BASE}/corpus/play_meta.json"))
    app = json.load(open(f"{BASE}/corpus/pick_meta.json"))
    for it in items:
        if it["src"] == "Google Play":
            it["name"] = play.get(it["id"], {}).get("title", it["id"]).replace(" - Apps on Google Play", "")
        else:
            it["name"] = app.get(it["id"], {}).get("name", it["id"])
    return items

def main():
    items = collect()
    gtc = load(GTC)
    gd, gh, ge = dh(gtc), hist(gtc), edgegrid(gtc)
    for it in items:
        im = load(it["file"]); it["_im"] = im
        it["d"], it["h"], it["e"] = dh(im), hist(im), edgegrid(im)

    # competitor-vs-competitor nearest neighbour (corpus redundancy)
    nn = []
    for i, a in enumerate(items):
        best = 1e9
        for j, b in enumerate(items):
            if i == j: continue
            dd = (a["d"] != b["d"]).sum() / float(a["d"].size)
            best = min(best, dd)
        nn.append(best)
    for it, v in zip(items, nn):
        it["nn_dhash_to_other_competitor"] = round(v, 4)

    # full pairwise distance matrix inside the corpus (for percentile framing)
    P = np.zeros((len(items), len(items)))
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            c, _, _, _ = dist(items[i], items[j])
            P[i, j] = P[j, i] = c
    iu = np.triu_indices(len(items), 1)
    pair = P[iu]

    rows = []
    for it in items:
        dD = (it["d"] != gd).sum() / float(it["d"].size)
        a1 = it["h"] + 1e-6; b1 = gh + 1e-6
        dC = float(np.sqrt(np.sum((a1 - b1) ** 2 / (a1 + b1)) / 2))
        dE = float(np.abs(it["e"] - ge).sum() / 2)
        combined = 0.5 * dD + 0.3 * min(dC, 1.0) + 0.2 * dE
        rows.append({"src": it["src"], "id": it["id"], "name": it["name"],
                     "dhash_distance": round(dD, 4), "colour_distance": round(dC, 4),
                     "edge_profile_distance": round(dE, 4), "combined": round(combined, 4),
                     "nn_to_other_competitor": it["nn_dhash_to_other_competitor"]})
    rows.sort(key=lambda r: r["combined"])

    comp = [r for r in rows]
    nn_all = [r["nn_to_other_competitor"] for r in comp]
    out = {
        "gtc": GTC,
        "corpus_size": len(rows),
        "corpus_sources": {"Google Play": sum(1 for r in rows if r["src"] == "Google Play"),
                           "App Store": sum(1 for r in rows if r["src"] == "App Store")},
        "nearest_5_to_gtc": rows[:5],
        "farthest_3_from_gtc": rows[-3:],
        "median_combined_distance": round(float(np.median([r["combined"] for r in rows])), 4),
        "min_combined_distance": rows[0]["combined"],
        "corpus_pairwise": {
            "n_pairs_closer_than_gtc_nearest": int((pair < s_min).sum()) if (s_min := rows[0]["combined"]) else 0,
            "closest_pairs": sorted(
                [{"a": items[i]["name"][:34], "b": items[j]["name"][:34], "d": round(float(P[i, j]), 4)}
                 for i, j in zip(*iu) if P[i, j] == pair.min()], key=lambda x: x["d"])[:4],
            "n_pairs": int(pair.size),
            "percentiles": {f"p{p}": round(float(np.percentile(pair, p)), 4)
                            for p in (1, 5, 10, 25, 50, 75)},
            "min": round(float(pair.min()), 4),
        },
        "corpus_internal_nn": {
            "mean": round(float(np.mean(nn_all)), 4),
            "median": round(float(np.median(nn_all)), 4),
            "min": round(float(np.min(nn_all)), 4),
            "n_pairs_closer_than_0.10": int(sum(1 for v in nn_all if v < 0.10)),
        },
    }
    json.dump({"summary": out, "all": rows}, open(f"{BASE}/distinctiveness.json", "w"), indent=1, ensure_ascii=False)
    with open(f"{BASE}/distinctiveness.csv", "w") as f:
        f.write("source,id,name,dhash,colour,edge,combined,nn_other\n")
        for r in rows:
            f.write(f'{r["src"]},{r["id"]},"{r["name"]}",{r["dhash_distance"]},{r["colour_distance"]},{r["edge_profile_distance"]},{r["combined"]},{r["nn_to_other_competitor"]}\n')
    print(json.dumps(out, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
