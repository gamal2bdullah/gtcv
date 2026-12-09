# GTC · Validation Kit — كيف تُعاد كل نتيجة في التقرير

هذا المجلد هو **الأدلة**، لا التصميم. كل رقم في `docs/VALIDATION-v7.md` يُشتق من هنا.

```
tools/     6 مدققات قابلة للتشغيل
data/      نتائج JSON/CSV (كل رقم في التقرير موجود هنا كمُدخل مقروء)
corpus/    57 أيقونة منافسة حقيقية + بياناتها الوصفية + صفائح المقارنة
evidence/  صور التصيير (أندرويد / iOS / PWA / سلّم المقاسات / أقرب المنافسين)
```

## التشغيل

```bash
cd /home/user
python3 GTC-Validation/tools/distinctiveness.py    # التميّز  (§2)
python3 GTC-Validation/tools/shape_signature.py    # نحو العلامة (§2b)
python3 GTC-Validation/tools/recognition_sim.py    # 42 خلية وضوح (§3)
python3 GTC-Validation/tools/palette_stats.py      # ألوان الفئة (§2)
python3 GTC-Validation/tools/device_render.py      # صور المنصات (§4)
python3 GTC-Validation/tools/validation.py         # 90 فحصاً — يجب أن ينتهي بـ 0 failure
```

كل مدقق يطبع نتيجته ويخرج بكود خطأ إذا انحرف أي رقم عن العتبة المعلنة في التقرير.

## المصادر

| الأصل | المصدر | وقت السحب |
|---|---|---|
| أيقونات Google Play (30) | صفحة البحث `?q=tank volume calculator&c=apps` ← `og:image` لكل تطبيق | 2026-11-24 |
| أيقونات App Store (27) | `itunes.apple.com/search?entity=software` ← `artworkUrl512` | 2026-11-24 |
| الوقائع القانونية | `trademarks.justia.com` (مرآة USPTO) — كل سجل يحمل رابطه في `data/external_facts.json` | 2026-11-24 |

## ما لا يوجد هنا

- **اختبار تعرّف بشري** — لم يُنفَّذ (بطلبك). لا يوجد ملف نتائج، ولا رقم مُقدَّر.
- **فحص EUIPO / WIPO / الخليج** — غير متاح من هذه البيئة؛ مسجّل كفجوة صريحة.
- **بناء APK / `assetutil`** — يحتاج SDK وXcode.
