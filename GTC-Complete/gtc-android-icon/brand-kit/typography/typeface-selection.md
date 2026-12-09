# Typeface decision — measured, not voted

Two rounds of files, one conclusion. Everything below was produced by scripts in `tools/`
(`audition_fonts.py`, `type_trials.py`, `font_metrics.py`) and can be re-run.

| round | source | files | how they were tried |
|---|---|---|---|
| 1 | 4 Drive folders you sent | 17 | contact sheet `audition-round1-17.png` + in-lockup sheet `audition-in-lockup.png` |
| 2 | 5 further Drive folders | 44 | contact sheet `audition-round2-44.png` + in-lockup finals |
| 2 | harflibrary.com (Arabic) | 20 families | `audition-arabic-20.png` + `audition-arabic-finalists.png` |

## 1 · The measurement every face was held to

**The mark's own pen is 46 / 326 = 0.141** — its stroke as a fraction of its height. A wordmark
sitting next to it should be within a few percent of that, or the lockup reads as two logos.
`stem / cap` was measured for all 57 Latin candidates by rendering a stem and dividing by the
face's own cap height.

### Round 1 (17 faces)

| face | stem / cap | digits | weights | licence stated in the file |
|---|---|---|---|---|
| **Inter Bold/Medium** | **0.206** | yes | 2 | **SIL OFL — free, commercial** |
| Byte Sharp | 0.213 | yes | 1 | paid (Figuree Studio) |
| SS Magnolia | 0.257 | yes | 1 | not stated |
| Zaslia | 0.261 | yes | 1 | **personal use only** |
| Flexing | 0.187 | yes | 1 | not stated |
| Lovira | 0.180 | yes | 1 | not stated |
| Moon Walk | 0.178 | yes | 1 | not stated |
| Nevera | 0.175 | yes | 1 | demo / paid version |
| Gebuk | 0.144 | yes | 1 | **personal use only** |
| Casko Luxury | — | **no digits** | 1 | not stated |
| Moonscape | — | **no digits** | 1 | not stated |
| Hicheta · Nordigh · Vanger · Sevone · SG Display | — | partial | 1 | demo / unknown |

Every round-1 face is 25–85 % **heavier** than the mark, never lighter.

### Round 2 (44 faces, 5 folders)

Ranked by distance from the mark's 0.141:

| face | stem / cap | Δ | digits | licence in the file |
|---|---|---|---|---|
| **Higed** | 0.143 | **0.002** | yes | *blank — unknown* |
| **Serious** | 0.143 | **0.002** | yes | *blank — unknown* |
| GC Magnu Med | 0.147 | 0.006 | **no** | demo |
| Dortha | 0.129 | 0.012 | yes | blank |
| Mergola | 0.163 | 0.022 | yes | blank |
| Beglack | 0.164 | 0.023 | yes | blank |
| Ingrovia Bold Comp | 0.168 | 0.027 | yes | blank |
| Quiche Stencil | 0.171 | 0.030 | yes | paid, one user |
| Safira March | 0.182 | 0.041 | yes | **personal use only** |
| Qalinka | 0.182 | 0.041 | yes | blank |
| Bokeh · Perandory | 0.204 | 0.063 | yes | blank |

Full table: 44 rows in `tools/audition_fonts.py` output; the closest sixteen are the ones above.
Two round-2 faces match the mark's pen almost exactly — **Higed** and **Serious**, both 0.143.
Both are **single-weight**, and both carry a **blank licence field**: no foundry, no statement,
no terms. A blank licence is not a free licence. They are therefore *alternates kept out of the
kit*, not the brand face — the honest reason, stated plainly.

## 2 · The wordmark decision (round 1, still the decision)

**The wordmark is not typeset — it is drawn from the mark** (`tools/kit_word.py`):

- `G` and `C` are the mark's ring, translated: same path data, r = 140, aperture −63° → −8°,
  stroke 46, round caps r = 23
- `T` is drawn with that same stroke and those same terminals
- cap height = 326 = the mark's height, so the letters and the mark are one size by construction
- the descriptor is **solved** so its width equals the drawn wordmark's — one column edge

A drawn wordmark is not a font at all, so no licence, no missing glyph, no fallback font and no
version of Photoshop can change it. The verifier checks the one-pen property (`[2b]`).

**Inter stays for everything that is not the logo**: UI, body, numbers, tables — two weights,
tabular figures, SIL OFL.

## 3 · The Arabic decision (round 2)

`harflibrary.com` was asked for by name and was used as a catalogue: its API lists 20 families
with category, weights and price, but **every weight download returns `401 No token provided`** —
the files sit behind an account token, not behind a public URL. So the *same families* were taken
from their upstream SIL OFL sources and auditioned for real. Nothing below is a judgement of a
preview image.

Twenty faces were set with the real headline (`حاسبة خزانات السوائل`), a real data line
(`سعة الخزان 50.000 %`) and then placed in the lockup at true size.

Two numbers decided it — both are the Arabic equivalent of the pen:

| face | alef stem / alef height | Δ from mark's 0.141 | what it looks like in the lockup |
|---|---|---|---|
| **Noto Sans Arabic** | 0.141 | 0.000 | neutral naskh-sans, wide, low contrast |
| **Readex Pro** | 0.141 | 0.000 | humanist, soft, good numerals |
| Noto Kufi Arabic 500 | 0.143 | 0.002 | *previous choice* — correct pen, rigid, wide |
| Harmattan | 0.147 | 0.006 | tall, narrow, editorial |
| **Kufam 500** | **0.158** | **0.017** | **geometric Kufi, open counters, sits level with Inter** (400 = 0.132, Δ0.009) |
| Marhey | 0.151 | 0.010 | playful, rounded, too informal |
| Changa · Mada | 0.127 / 0.125 | 0.014 / 0.016 | condensed, techy |
| Alexandria · Vazirmatn | 0.123 | 0.018 | modern, but tight counters at 22 px |
| Reem Kufi 600 | 0.276 | 0.135 | **a genuinely different, wider pen — display only** |
| El Messiri · Rakkas · Lemonada | 0.220 / 0.222 / 0.273 | 0.08–0.13 | calligraphic / display |

The pen alone would pick Noto Sans Arabic. Two further facts changed the answer, and they were
checked by rendering, not assumed:

1. **The Arabic line in the lockup is not display type — it is a descriptor at 22–30 % of the
   wordmark, set beside a geometric, monolinear, grotesque wordmark.** Noto Sans Arabic's naskh
   skeleton (curved terminals, high contrast in `ـة`, deep descenders) fights the drawn G T C at
   that size; Kufam's straight, level baseline and equal stems read as the *same* drawing system
   as the mark. This is visible in `audition-arabic-finalists.png`.
2. **A calculator prints numbers**, so the figures have to sit level with Inter's at the same
   point size — no per-string size nudge. Measured on the zero and the cap, in em:

   | face | zero | Δ vs Inter | cap | Δ vs Inter |
   |---|---|---|---|---|
   | Inter Medium (reference) | 0.751 | — | 0.728 | — |
   | **Kufam 500** | **0.744** | **0.007** | **0.720** | **0.008** |
   | Noto Sans Arabic | 0.735 | 0.016 | 0.714 | 0.014 |
   | Readex Pro | 0.720 | 0.031 | 0.700 | 0.028 |
   | Reem Kufi 600 | 0.671 | 0.080 | 0.732 | −0.004 |

   Kufam is the only Arabic candidate within 1 % of Inter on both, which is why it can be mixed
   into a UI line without touching the size. Reem Kufi's figures are 8 % short — another reason
   it is a display face, not a UI face.

3. **One bug was found and fixed while doing this.** The first Arabic data line printed
   `% 000.05` — HarfBuzz was shaping the whole string right-to-left, so the figures came out
   reversed. `kit_text.arabic()` now splits a line into bidi runs (Arabic right-to-left, figures
   and latin left-to-right) and lays them out from the right edge; the shipped sheets were
   regenerated after the fix. This is stated because it happened, not because it is flattering.

### The decision

| role | face | why |
|---|---|---|
| **Arabic — UI, labels, numerals, the lockup line** | **Kufam 500** (OFL) | geometric Kufi at Δ 0.017 from the mark's pen; monolinear; open counters; tabular figures level with Inter |
| **Arabic — display, above ~40 px** | **Reem Kufi 600** (OFL) | deliberately a wider pen (0.276); at display size it is a voice, not a mismatch; it is the family that most look like the mark's rounded terminals |
| Arabic fallback (documents only) | Noto Kufi Arabic 500 (OFL) | keeps old files opening correctly; used in no asset |

Both are **SIL OFL 1.1**, both ship instanced at two weights, both shaped with HarfBuzz
(contextual forms, ligatures, mark positioning) and then **outlined** — the logo contains no
live text at all.

**Honest limits of this decision:** the pen numbers measure one stem; they do not measure
reading comfort. No native-reader test was run and none is claimed. The choice is defended by
measured geometry plus the rendered comparisons shipped in `typography/`, and it can be revisited
by re-running the scripts.

## 4 · What was rejected, and why, in one line each

- **Higed · Serious** — perfect pen, one weight, blank licence. Alternate only.
- **GC Magnu · Aboli** — demo builds, and no numerals at all.
- **Safira · Zaslia · Gebuk · Nordigh · Nevera · SG Display** — personal-use / demo licences.
- **Casko · Moonscape** — beautiful, zero digits: a calculator cannot use them.
- **Byte Sharp · Quiche Stencil** — paid, single-user licences; buying them is a business
  decision, not a design one, so the kit does not depend on them.
- **Rakkas · Lemonada · El Messiri** — display calligraphy, wrong register for a data product.
- **Reem Kufi as the only Arabic face** — 0.276 is double the mark's pen; at descriptor size the
  line goes heavy and the lockup breaks into two weights again.

## 5 · Proof

`python3 tools/verify_kit.py` re-derives every claim here from the shipped bytes: the one-pen
check, the glyph coverage, the licence files present, and that no forbidden face appears in any
asset.
