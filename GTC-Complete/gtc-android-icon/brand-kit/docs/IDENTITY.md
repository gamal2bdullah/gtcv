# GTC — the law

**Mark revision** `GTC-MARK-1` · **hash** `985d1d7d84d71bff` · every asset in this kit carries it.

## 1 · One mark
Three paths, one file (`mark/MARK.json`):

| path | what it is |
|---|---|
| `ring` | the G — arc on the centreline r = 140.0, stroke 46.0, aperture -63.0° → -8.0°, round caps |
| `arm` | the horizontal arm; its underside **is** the liquid datum `LEVEL = 256.0` |
| `liquid` | the fill inside the counter — exactly **50.000 %** of the counter area |
| `lens` | the single-ink separator: a half-disc cut that preserves the level in one colour |

`liquid` and `lens` are mutually exclusive. That single rule is what stops the kit from ever
containing "two logos" again.

## 2 · One lockup, four configurations
| configuration | file | when |
|---|---|---|
| horizontal | `logo/primary/gtc-horizontal-on-navy-with-descriptor.svg` | default, everything |
| stacked | `logo/stacked/…` | square formats, stationery, product tile |
| mark only | `mark/gtc-mark-*.svg` | app icon, favicon, stamp, embroidery |
| bilingual | `*-ar.svg` | Arabic-first contexts (home market) |

Differences are **arrangement and ink count only**. Geometry, tracking and spacing come from
`kit_layout.py`; nothing is hand-nudged.

## 3 · Clear space, minimum size, grid
- clear space: 0.25 × outer diameter (81.5 units) on all four sides
- minimum: 10 mm print · 24 px digital; below that, the app-icon build (optical correction)
- spacing base 4, rhythm 8 — every lockup value is a multiple

## 4 · Typography
Inter (latin) + Kufam (Arabic, Reem Kufi for display), all SIL OFL, all **outlined** in the logo.
Arabic is shaped with HarfBuzz — contextual forms and ligatures, never letter-by-letter.

## 5 · Colour
Navy `#0F2A52` ground · White `#FFFFFF` · Cyan `#06B6D4` liquid · Deep Cyan `#0098B8` for
type on light · Paper `#F2F7FB` · Ink `#0A1D33`. **White on cyan is forbidden** (2.43:1).

## 6 · What is not allowed
Recolour · stretch · rotate · outline-only · busy imagery · low-contrast liquids ·
re-spacing the lockup · adding shadows or gradients · redrawing any path.

## 7 · Proof
`python3 tools/verify_kit.py` — every assertion reads the shipped bytes.
Nothing in this document is a promise the scripts do not enforce.
