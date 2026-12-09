# Type

| role | face | weight | notes |
|---|---|---|---|
| Wordmark | **none — it is drawn** | — | `G T C` are the mark's ring and stroke, translated (`tools/kit_word.py`) |
| Display / UI | **Inter** | 400–700 | everything that is not the logo |
| Descriptor | **Inter** | 500 | `GAMALTANKCALC`, +20 % tracking, caps |
| UI / body | **Inter** | 400–600 | tabular figures for volumes |
| Arabic — UI, labels, numerals, lockup line | **Kufam** | 400 / 500 | shaped with HarfBuzz; geometric Kufi |
| Arabic — display | **Reem Kufi** | 600 | only above ~40 px / 14 pt |
| Arabic fallback | Noto Kufi Arabic | 500 | old documents only, in no asset |
| Fallback (unstyled) | system sans | — | never used inside the logo files |

All shipped families are **SIL OFL 1.1**; licence texts in `typography/licences/`.

The logo contains **no live text**. Every glyph is an outline, so nothing reflows and no fallback
font can ever appear — the root cause of the old "two different logos" defect. Arabic uses real
shaping (`init`/`medial`/`final` forms, ligatures, mark positioning) and real bidi run ordering,
not per-letter drawing.

## Sizes

| context | Kufam | Inter |
|---|---|---|
| lockup Arabic line | solved to the descriptor's width (22–30 % of the wordmark's cap) | — |
| app label | 13–15 px medium | 13–15 px medium |
| data / results | 18–34 px, tabular figures | 18–34 px, tabular figures |
| print body | 9.5–10.5 pt | 9.5–10.5 pt |

## Never

Synthetic bold · outline stroke on type · letter-spaced Arabic (it breaks the joins) · mirrored
Arabic · any face not listed above · mixing two Arabic weights in one lockup.
