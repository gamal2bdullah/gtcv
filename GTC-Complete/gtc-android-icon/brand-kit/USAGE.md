# Which file, when

| situation | file | why |
|---|---|---|
| website header, app splash | `logo/primary/gtc-horizontal-on-navy-with-descriptor.svg` | the default lockup |
| dark UI | `…-on-navy-…` | white ring + cyan liquid |
| light UI / documents | `…-on-white-…` or `…-on-paper-…` | navy ring, Deep Cyan for type |
| square tile, avatar, WhatsApp | `logo/stacked/gtc-stacked-on-navy-with-descriptor.svg` | mark over wordmark |
| app icon, favicon, stamp | `mark/gtc-mark-*.svg` | mark only |
| embroidery, engraving, fax, one-colour print | `mark/gtc-mark-single-*.svg` / `print/` | lens cut keeps the level |
| Arabic-first page or audience | any `*-ar.svg` | Arabic line under the English, right-aligned |
| presentation | `GTC-identity-deck.pptx` | editable |
| guidelines to hand over | `GTC-guidelines-ar.docx` | Arabic, plain language |
| everything at a glance | `preview.html` | one page, offline |

## Three rules that cover 95 % of mistakes
1. **Never redraw.** Every file is generated from `mark/MARK.json`; a redraw is a new logo.
2. **Pick the ground, not the colours.** The mark is navy-on-light or white-on-navy. Nothing else.
3. **One idea per space.** Clear space is a rule, not a suggestion.

## File formats
`.svg` is the master (infinite scale, no font dependency) · `.png` at the size you need ·
`.pdf` for print · `.pptx` / `.docx` when someone has to edit text rather than artwork.
