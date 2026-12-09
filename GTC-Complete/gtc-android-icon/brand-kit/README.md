# GTC · Brand Identity Kit v3

## بالعربية — اقرأ هذا أولاً

**حزمة واحدة، شعار واحد.** كل ملف هنا — الأيقونة، الشعار الأفقي، العمودي، النسخة العربية،
أفاتار السوشيال، بطاقة العمل، إعلان المتجر — يُبنى من **نفس المسارات الثلاثة** في `mark/MARK.json`.
الاختلاف = الترتيب وعدد الأحبار فقط.

| تريد | افتح |
|---|---|
| الشعار الرسمي | `logo/primary/gtc-horizontal-on-navy-with-descriptor.svg` |
| نسخة عربية | `logo/primary/gtc-horizontal-on-navy-with-descriptor-ar.svg` |
| نسخة مربّعة | `logo/stacked/gtc-stacked-on-navy-with-descriptor.svg` |
| العلامة فقط | `mark/gtc-mark-white.svg` |
| لون واحد (طباعة) | `mark/gtc-mark-single-black.svg` |
| عرض كامل بصفحة واحدة | `preview.html` |
| عرض تقديمي جاهز | `GTC-identity-deck.pptx` |
| دليل عربي مبسّط | `GTC-guidelines-ar.docx` |
| أي ملف أستخدم؟ | `USAGE.md` |
| القواعد | `docs/IDENTITY.md` |

**النسخة العربية** مكتوبة بخط Kufam ومُشكّلة بـ HarfBuzz (أشكال الحروف المتصلة
والتراكيب صحيحة)، ومحوّلة إلى مسارات — لا تعتمد على أي خط مثبّت عند المشاهد.

---

## English

**One mark, one system.** `mark/MARK.json` is the single source of truth:

- **mark** — three paths (ring · arm · liquid) + the `lens` cut for single ink
- **type** — `tools/kit_text.py`: HarfBuzz shaping, Inter + Kufam / Reem Kufi, outlines only
- **layout** — `tools/kit_layout.py`: four measured configurations, no hand-nudging

### Contents
| folder | what |
|---|---|
| `mark/` | the mark alone, every colourway + single ink + small sizes |
| `logo/primary` | horizontal lockup, 5 colourways × descriptor/plain × English/Arabic |
| `logo/stacked` | the same lockup squared |
| `colour/` | tokens, CSS/XML/Swift/JSON, swatches, contrast matrix |
| `typography/` | specimen, stack, licences |
| `layout/` | construction grid, clear space, minimum size, misuse, spacing, rules.json |
| `stationery/` | card (with bleed), letterhead ×2, envelope, editable vectors, print spec |
| `social/` | 9 sizes incl. Play feature and OG image |
| `print/` | 100 % K artwork + PDF |
| `app/` | Android res, iOS assets, PWA, appearance proof |
| `docs/` | the law + changelog |
| `GTC-guidelines-ar.docx` | دليل عربي مبسّط لمن لا يصمّم |
| `USAGE.md` | «أي ملف أستخدم؟» — جدول واحد يجيب |
| `MANIFEST.json` | كل ملف مع بصمته وحجمه |
| `preview.html` | one scrolling page, all images embedded, works offline |
| `GTC-identity-deck.pptx` | 6-slide editable presentation |

### Verified
`python3 tools/verify_kit.py` → 0 failures (the guard prints the live count): identical mark paths everywhere ·
zero `<text>` · palette consistent across four code formats · iOS RGB/RGBA correctness ·
maskable safe circle · app icons byte-identical · preview loads nothing from the network.

### Not included
Trademark registration · photography · motion · invented contact details.
