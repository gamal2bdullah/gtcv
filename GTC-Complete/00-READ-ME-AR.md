# GTC · الحزمة الكاملة — اقرأ هذا أولاً

> اسم الملف لاتيني (`00-READ-ME-AR.md`) ليفتح بلا مشاكل ترميز على أي نظام.
> المحتوى عربي بالكامل.

تاريخ التوليد: 2026-11-24 · العلامة `GTC-MARK-1` (`985d1d7d84d71bff`)

## ما داخل هذا الملف المضغوط

| المسار | ماذا فيه |
|---|---|
| `gtc-android-icon/brand-kit/` | **الحزمة البصرية**: العلامة، الشعار الأفقي والعمودي (إنجليزي/عربي)، اللون، الخط، التخطيط، المطبوعات، السوشيال، التطبيق، الدليل العربي، العرض التقديمي، `preview.html` |
| `gtc-android-icon/tools/` | السكربتات التي تبني كل شيء + الخطوط المشحونة (Inter · Kufam · Reem Kufi · Noto Kufi احتياطياً) وتراخيصها |
| `gtc-android-icon/` (الجذر) | ملفات الأيقونة الفنية، `FACTS.json`، `checks.txt` — تقرير الفحص |
| `GTC-Validation/` | أدوات التحقق الآلي + `data/validation.json` + `validation-report.html` (90 فحصاً) |
| `fonts_candidates/` `fonts_candidates2/` `fonts_arabic/` | **الملفات الأصلية** التي جُرّبت: 17 + 44 + 20 خطاً — للتوثيق، لا للاستخدام |
| `font-audition*.png` `arabic-audition.png` `arabic-finalists.png` | لوحات التجربة الخمس، نفسها الموجودة في `brand-kit/typography/` |
| `GTC-Brand-Kit-Preview.html` | نسخة من صفحة العرض في جذر الحزمة |

## من أين تبدأ

1. `gtc-android-icon/brand-kit/preview.html` — صفحة واحدة تعرض كل شيء (تعمل بلا إنترنت).
2. `gtc-android-icon/brand-kit/USAGE.md` — «أي ملف أستخدم؟» جدول واحد.
3. `gtc-android-icon/brand-kit/typography/typeface-selection-ar.md` — قرار الخط بالعربية، بالقياسات.
4. `gtc-android-icon/brand-kit/GTC-guidelines-ar.docx` — دليل مبسّط لمن لا يصمّم.

## التحقق

- `git`-less: لا حاجة لأدوات. كل ملف SVG في الحزمة مسارات، لا نص حي، فلا يعتمد على خط مثبّت.
- لإعادة الفحص: `python3 gtc-android-icon/tools/verify_kit.py` (81 فحصاً) ·
  `bash gtc-android-icon/tools/qa.sh` (85) · `python3 GTC-Validation/tools/validation.py` (91).
- النتائج المشحونة: **0 فشل** في الثلاثة.

## ما لم يُفعل (مذكور صراحةً)

- لا اختبار مع قرّاء عرب، ولا ادّعاء بذلك.
- لا فحص تسجيل علامة تجارية.
- لا تحميل لملفات harflibrary.com (كل روابطها تعيد `401 No token provided`)؛ استُخدمت كفهرس فقط.
- الخطوط المرفوضة (`Higed`, `Serious`, وغيرها) **ليست** في الحزمة: ترخيصها فارغ أو شخصي.
