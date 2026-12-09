# Licences

| face | file(s) | licence | role in the kit |
|---|---|---|---|
| Inter | `Inter-Medium.ttf`, `Inter-Bold.ttf` | SIL OFL 1.1 (`OFL-Inter.txt`) | UI / body / data — never inside a logo file |
| Kufam | `Kufam-400.ttf`, `Kufam-500.ttf` | SIL OFL 1.1 (`OFL-Kufam.txt`) | Arabic line in the lockup, labels, numerals |
| Reem Kufi | `ReemKufi-400.ttf`, `ReemKufi-600.ttf` | SIL OFL 1.1 (`OFL-ReemKufi.txt`) | Arabic display only (above ~40 px) |
| Noto Kufi Arabic | `NotoKufiArabic-500.ttf` | SIL OFL 1.1 (`OFL-NotoKufiArabic.txt`) | fallback for old documents — used in no asset |

All four are SIL OFL 1.1: commercial use is allowed, redistribution is allowed with the licence
text, and embedding/outlining is allowed. Outlining glyphs does **not** lift the licence — the
OFL still covers the outline — which is why the texts ship here.

## Faces that were auditioned and are **not** shipped

1. **Licence unknown or personal-use.** `Higed` and `Serious` (the two closest pens to the mark,
   0.143) carry **blank** licence fields — no foundry, no statement. `Zaslia`, `Gebuk`,
   `Safira March`, `Aboli Demo`, `GC Magnu Demo`, `Nordigh`, `Nevera`, `SG Display` are
   personal-use or demo builds. Blank is not "free": shipping them would be a legal defect.
2. **No numerals, or missing `·` `%` `³`.** A tank calculator prints numbers; a face that cannot
   set `50.000 %` cannot be the brand face.
3. **One weight only.** A descriptor, a label and a data line need at least two.

`harflibrary.com` (named in the brief) lists 20 Arabic families, but **every weight download
returns `401 No token provided`** — the files are behind an account. Those families were taken
from their upstream OFL sources (`google/fonts`) and auditioned for real; the site was used as a
catalogue, not as a source of files.
