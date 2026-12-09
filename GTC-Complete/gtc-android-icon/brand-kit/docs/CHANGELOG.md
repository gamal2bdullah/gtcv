# Changelog

## 3.0.0 — the system, not the folder
- **Arabic wordmark added properly** (Noto Kufi Arabic 500, HarfBuzz-shaped: contextual forms
  and ligatures, outlined — not letter-by-letter drawing). New `bilingual` configuration.
- **Type engine replaced**: `tools/kit_text.py` shapes with HarfBuzz, so Inter kerning and
  Arabic joining are real, and the old character-loop outliner is gone.
- **Layout engine extracted**: `tools/kit_layout.py` measures every lockup from cap height and
  shaping advance; the Arabic line is right-aligned to the type block instead of colliding.
- **Stationery rebuilt to spec**: trim + 3 mm bleed, real 300 dpi geometry, Arabic line on the
  card back, letterhead first page *and* continuation, editable vector sources.
- **New**: spacing system, minimum-size ladder, one-page `preview.html`, editable PPTX deck,
  print PDF, licence texts for both typefaces.
- **Duplicates removed**: the `logo/`-vs-`mark/` overlap that produced two sets of look-alike
  files is now one `mark/` + three lockup folders.

## 2.0.0 — locked logo system
- wordmark as outlines; single-ink unified on the lens cut; iOS 26 alpha mask

## 1.0.0 — first brand layer (v8 package)
