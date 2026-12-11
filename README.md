# منزلي | موقع عقاري

الموقع العام: https://ha0580389-create.github.io/my-house/

## بنية المشروع
- `scripts/build_site.py`: يبني صفحات موقع HTML ثابتة من منشورات Blogger.
- `index.html`: مخرج الموقع الرئيسي في نشر GitHub Pages.
- `app.html`: نسخة الواجهة التفاعلية القديمة محفوظة خارج فهرسة البحث.
- `firebase-client.js` و`firestore.rules`: خدمات الحسابات وطلبات المعاينة في النسخة التفاعلية القديمة.
- `sitemap.xml` و`robots.txt`: تُولّد عند كل عملية بناء.

## تحديث العقارات
تُقرأ المنشورات التي تحمل Label `عقار-منزلي` من:
https://my-h0u2e.blogspot.com/

ينشئ GitHub Actions صفحات مستقلة للإعلانات وصفحات الأقسام، ويعيد البناء عند كل تحديث إلى الفرع main وكذلك كل 6 ساعات.

## تطوير محلي
شغّل:
`python scripts/build_site.py`

السكربت يستخدم مكتبات Python القياسية فقط. إذا تعذّر الاتصال بخلاصة Blogger، ينشئ صفحات الأقسام مع حالة عدم وجود إعلانات بدل اختراع إعلانات.

## الظهور في Google
بعد النشر، أضف خاصية URL-prefix في Google Search Console لهذا الرابط:
https://ha0580389-create.github.io/my-house/

أكمل طريقة التحقق التي توفرها Google، ثم أرسل:
`https://ha0580389-create.github.io/my-house/sitemap.xml`

لا يوجد ضمان بالترتيب أو الفهرسة الفورية؛ القرار النهائي لمحرك البحث.


## Firebase setup for accounts and buyer leads
Before testing live account registration or buyer enquiry logging, follow `FIREBASE_SETUP_REQUIRED.md`. Email/Password and Anonymous Auth must be enabled, Firestore must exist, and `firestore.rules` must be published from Firebase Console. The website build cannot perform those Console actions automatically.
