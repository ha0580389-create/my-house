"""Shared HTML rendering. Every page uses the same app-like shell and assets."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
from datetime import datetime

BASE = "https://ha0580389-create.github.io/my-house"
WHATSAPP = "https://wa.me/201016961083"
CATEGORIES = [
    ("فلل", "Villas", "villas.html"),
    ("شقق", "Apartments", "apartments.html"),
    ("أراضي", "Land", "lands.html"),
    ("محلات", "Shops", "shops.html"),
]


def esc(value) -> str:
    return html.escape(str(value or ""), quote=True)


def wa_link(message: str) -> str:
    return WHATSAPP + "?text=" + urllib.parse.quote(message)


def normalize_phone(value: str) -> str:
    digits = str(value or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    digits = re.sub(r"[^0-9]", "", digits)
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0"):
        digits = "20" + digits[1:]
    return digits


def icon(name: str) -> str:
    icons = {
        "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 10 9-7 9 7v11h-6v-7H9v7H3z"/></svg>',
        "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg>',
        "heart": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"/></svg>',
        "plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg>',
        "bell": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/></svg>',
        "user": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
        "villa": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 11 9-8 9 8v10H3z"/><path d="M9 21v-7h6v7"/></svg>',
        "land": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 9 9-6 9 6v12H3zM8 21v-8h8v8"/></svg>',
        "apartment": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h3M8 11h3M8 15h3M14 7h2M14 11h2"/></svg>',
        "shop": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9 5 4h14l2 5M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M5 12v8h14v-8"/></svg>',
    }
    return icons.get(name, "")


def header() -> str:
    return f"""<header class="site-header">
<div class="header-row">
<a class="brand" href="{BASE}/"><svg class="brand-mark" viewBox="0 0 100 36" fill="none" aria-hidden="true"><path d="M12 30 50 6 88 30" stroke="#E5B44B" stroke-width="4.5" stroke-linecap="round"/><path d="M26 27 50 12 74 27" stroke="#fff" stroke-width="2.5"/><rect x="65" y="9" width="5" height="9" rx="1" fill="#E5B44B"/></svg><span>منزلي</span></a>
<div class="header-tools"><button id="language-toggle" class="language-button" type="button" aria-label="Change language">EN</button><a class="account-icon" href="{BASE}/account.html" aria-label="حسابي">{icon("user")}</a></div>
</div></header>
<nav class="top-nav" aria-label="التنقل الرئيسي">
<a href="{BASE}/" data-ar="الرئيسية" data-en="Home">الرئيسية</a>
<a href="{BASE}/properties.html" data-ar="العقارات" data-en="Properties">العقارات</a>
<a href="{BASE}/add-property.html" data-ar="اعرض عقارك" data-en="List property">اعرض عقارك</a>
</nav>"""


def bottom_nav(active: str) -> str:
    links = [
        ("home", "الرئيسية", "Home", BASE + "/", "home"),
        ("favorites", "المفضلة", "Favorites", BASE + "/favorites.html", "heart"),
        ("add", "اعرض عقارك", "List property", BASE + "/add-property.html", "plus"),
        ("notifications", "الإشعارات", "Alerts", BASE + "/notifications.html", "bell"),
        ("account", "حسابي", "Account", BASE + "/account.html", "user"),
    ]
    result = []
    for key, ar, en, href, symbol in links:
        cls = "active" if key == active else ""
        if key == "add":
            result.append(f'<a class="add-link {cls}" href="{href}"><i>＋</i><span data-ar="{ar}" data-en="{en}">{ar}</span></a>')
        else:
            result.append(f'<a class="{cls}" href="{href}">{icon(symbol)}<span data-ar="{ar}" data-en="{en}">{ar}</span></a>')
    return '<nav class="site-bottom-nav" aria-label="التنقل السفلي">' + "".join(result) + "</nav>"


def page(title: str, description: str, path: str, body: str, page_id: str = "", robots: str = "index,follow", active: str = "", jsonld=None, include_firebase: bool = False) -> str:
    canonical = BASE + ("/" + path if path else "/")
    schema = ""
    if jsonld:
        schema = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    return f"""<!doctype html>
<html lang="ar-EG" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}"><meta name="robots" content="{robots}">
<link rel="canonical" href="{esc(canonical)}"><meta name="theme-color" content="#071d3b">
<link rel="icon" href="{BASE}/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{BASE}/assets/css/site.css?v=20261211.7">
{schema}</head><body data-page="{esc(page_id)}"><div class="site-shell">
{header()}{body}
<footer class="site-footer">© {datetime.now().year} منزلي · <a href="{BASE}/privacy.html" data-ar="الخصوصية" data-en="Privacy">الخصوصية</a> · <a href="{BASE}/contact.html" data-ar="تواصل معنا" data-en="Contact">تواصل معنا</a></footer>
{bottom_nav(active)}
</div>
{"<script type='module' src='"+BASE+"/firebase-client.js?v=20261211.7'></script>" if include_firebase else ""}
<script defer src="{BASE}/assets/js/site.js?v=20261211.7"></script>
</body></html>"""


def country_options() -> str:
    values = [("all", "كل الدول", "All countries"), ("EG", "مصر", "Egypt"), ("AE", "الإمارات", "UAE"), ("SA", "السعودية", "Saudi Arabia"), ("QA", "قطر", "Qatar")]
    return "".join(f'<option value="{code}" data-ar="{ar}" data-en="{en}">{ar}</option>' for code, ar, en in values)


def property_reference(post: dict) -> str:
    existing = str(post.get("property_code") or "").strip()
    if existing:
        return existing
    seed = str(post.get("id") or post.get("slug") or post.get("title") or "property").strip()
    return "MZ-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8].upper()


def property_card(post: dict) -> str:
    ident = str(post.get("id") or post.get("slug") or "")
    code = property_reference(post)
    title = post.get("title") or "عقار"
    title_en = post.get("title_en") or title
    category = post.get("category") or "عقارات"
    category_en = {"فلل": "Villas", "شقق": "Apartments", "أراضي": "Land", "محلات": "Shops"}.get(category, "Property")
    country = post.get("country") or "مصر"
    country_code = post.get("country_code") or "EG"
    price = post.get("price") or "راجع تفاصيل الإعلان"
    location = post.get("location") or country
    images = post.get("images") or []
    image = f'<img loading="lazy" decoding="async" src="{esc(images[0])}" alt="{esc(title)}">' if images else '<div class="page-empty">صورة العقار غير متاحة</div>'
    image_note = '<span class="image-disclosure">صورة توضيحية</span>' if post.get("image_is_illustrative") else ""
    slug = post.get("slug") or ident
    href = BASE + "/properties/" + urllib.parse.quote(slug) + ".html"
    status = post.get("status") or "تفاصيل الإعلان"
    meta = [post.get("area", ""), post.get("rooms", ""), post.get("baths", "")]
    meta_html = "".join(f"<span>{esc(item)}</span>" for item in meta if item)
    country_en = {"مصر": "Egypt", "الإمارات": "UAE", "السعودية": "Saudi Arabia", "قطر": "Qatar"}.get(country, country)
    source_name = post.get("source_name") or ""
    source_url = post.get("source_url") or ""
    source_line = (
        f'<a class="property-source" href="{esc(source_url)}" target="_blank" rel="noopener noreferrer">المصدر: {esc(source_name)} · الإعلان الأصلي ↗</a>'
        if source_name and source_url else (
            f'<div class="property-source">المصدر: {esc(source_name)}</div>' if source_name else ""
        )
    )
    return f"""<article class="property-card" data-property-card data-property-id="{esc(ident)}" data-property-code="{esc(code)}" data-country="{esc(country_code)}" data-category="{esc(category)}" data-search="{esc(' '.join([title,title_en,location,country,category,code,source_name]))}">
<div class="property-image">{image}{image_note}<span class="property-status">{esc(status)}</span>
<button type="button" class="favorite-button" data-favorite aria-label="أضف إلى المفضلة" aria-pressed="false">{icon("heart")}</button></div>
<div class="property-body"><h3><a href="{href}"><span data-ar="{esc(title)}" data-en="{esc(title_en)}">{esc(title)}</span></a></h3>
<div class="property-place">{esc(location)} · <span data-ar="{esc(country)}" data-en="{esc(country_en)}">{esc(country)}</span></div>
{source_line}
<div class="property-price"><small data-ar="السعر" data-en="Price">السعر</small> {esc(price)}</div>
<div class="property-meta"><span class="property-code" data-ar="رقم العقار" data-en="Property ID">{esc(code)}</span>{meta_html}<span data-ar="{esc(category)}" data-en="{esc(category_en)}">{esc(category)}</span></div>
<div class="property-actions"><a class="action-details" href="{href}" data-ar="التفاصيل" data-en="Details">التفاصيل</a><a class="action-contact" href="{href}#lead-request" data-ar="استفسر من منزلي" data-en="Ask Menzely">استفسر من منزلي</a></div>
</div></article>"""



def property_page(post: dict) -> str:
    title = post.get("title") or "تفاصيل العقار"
    title_en = post.get("title_en") or title
    slug = post.get("slug") or post.get("id")
    code = property_reference(post)
    price = post.get("price") or "راجع تفاصيل الإعلان"
    images = post.get("images") or []
    gallery = "".join(f'<img loading="lazy" decoding="async" src="{esc(url)}" alt="{esc(title)}">' for url in images[:8])
    if not gallery:
        gallery = '<div class="page-empty">صور العقار غير متاحة حاليًا.</div>'
    image_disclosure = (
        '<p class="image-disclosure-note">الصورة المعروضة توضيحية ومن تصميم منزلي، وليست صورة الوحدة الفعلية.</p>'
        if post.get("image_is_illustrative") else ""
    )
    fields = [
        ("رقم العقار", code),
        ("نوع العقار", post.get("type") or post.get("category", "")),
        ("الدولة", post.get("country") or "مصر"),
        ("الموقع", post.get("location", "")),
        ("السعر المنشور", price),
        ("المساحة", post.get("area", "")),
        ("الغرف", post.get("rooms", "")),
        ("الحمامات", post.get("baths", "")),
        ("الحالة", post.get("status", "")),
        ("مرجع المصدر", post.get("source_ref", "")),
    ]
    fields_html = "".join(f'<div class="detail-field"><b>{esc(label)}</b>{esc(value)}</div>' for label, value in fields if value)
    description = post.get("description") or "لا يوجد وصف إضافي منشور لهذا العقار."
    seller_phone = normalize_phone(post.get("contact") or "")
    map_url = post.get("maps") or ""
    map_link = f'<a class="button-dark" href="{esc(map_url)}" target="_blank" rel="noopener">عرض الموقع على الخريطة</a>' if map_url.startswith("https://") else ""
    source_name = post.get("source_name") or "المعلن"
    source_url = post.get("source_url") or ""
    source_ref = post.get("source_ref") or ""
    source_published = post.get("source_published") or ""
    source_checked = post.get("source_checked") or ""
    source_note = post.get("source_note") or ""
    source_panel = ""
    if source_url:
        source_panel = f"""<section class="source-panel">
<div class="source-panel-head"><strong>مصدر الإعلان: {esc(source_name)}</strong><span>مرجع المصدر: {esc(source_ref)}</span></div>
<p>البيانات والسعر معاد صياغتهما من الإعلان الأصلي. تاريخ النشر أو التحديث بالمصدر: {esc(source_published)}. تاريخ رصد منزلي: {esc(source_checked)}.</p>
{f'<p>{esc(source_note)}</p>' if source_note else ''}
<a class="source-link" href="{esc(source_url)}" target="_blank" rel="noopener noreferrer">راجع الإعلان الأصلي وتحقق من التوافر والسعر</a>
<p class="source-disclaimer">منزلي يستقبل استفسارك كقناة تسويق وإحالة، وليس هو البائع أو مالك الوحدة. رقم واتساب منزلي لا يمثل رقم صاحب الإعلان.</p>
</section>"""

    lead_form = f"""<section class="lead-panel" id="lead-request">
<h2 data-ar="استفسر عن العقار من منزلي" data-en="Ask Menzely about this property">استفسر عن العقار من منزلي</h2>
<p data-ar="أرسل اسمك ورقمك إلى فريق منزلي. نسجل الطلب ثم نفتح واتساب على رقم منزلي لمتابعة طلبك وتوجيهك إلى مصدر الإعلان." data-en="Share your name and phone with Menzely. We register your request, then open WhatsApp to follow up and direct you to the original source.">أرسل اسمك ورقمك إلى فريق منزلي. نسجل الطلب ثم نفتح واتساب على رقم منزلي لمتابعة طلبك وتوجيهك إلى مصدر الإعلان.</p>
<form id="property-lead-form" class="lead-form" data-property-id="{esc(post.get('id') or slug)}" data-property-code="{esc(code)}" data-property-title="{esc(title)}" data-seller-phone="{esc(seller_phone)}" data-fallback-phone="201016961083" data-source-name="{esc(source_name)}" data-source-ref="{esc(source_ref)}">
<div class="form-field"><label for="buyer-name" data-ar="اسم العميل" data-en="Your name">اسم العميل</label><input id="buyer-name" name="buyerName" type="text" maxlength="80" required autocomplete="name" placeholder="الاسم بالكامل"></div>
<div class="form-field"><label for="buyer-phone" data-ar="رقم هاتف العميل" data-en="Your phone number">رقم هاتف العميل</label><input id="buyer-phone" name="buyerPhone" type="tel" inputmode="tel" maxlength="20" required autocomplete="tel" placeholder="01xxxxxxxxx"></div>
<label class="consent-line"><input id="lead-consent" type="checkbox" required><span data-ar="أوافق على إرسال اسمي ورقم هاتفي إلى منزلي لتسجيل الطلب ومتابعته." data-en="I agree to share my name and phone with Menzely to register and follow up this request.">أوافق على إرسال اسمي ورقم هاتفي إلى منزلي لتسجيل الطلب ومتابعته.</span></label>
<button class="button-gold lead-submit" type="submit" data-ar="إرسال الاستفسار إلى منزلي" data-en="Send inquiry to Menzely">إرسال الاستفسار إلى منزلي</button>
<div id="lead-feedback" class="auth-message" role="status" aria-live="polite"></div>
</form></section>"""
    body = f"""<section class="page-hero"><h1 data-ar="{esc(title)}" data-en="{esc(title_en)}">{esc(title)}</h1><p>{esc(post.get("category","عقارات"))} · {esc(post.get("country","مصر"))} · {esc(post.get("location",""))}</p></section>
<a class="page-back" href="{BASE}/properties.html" data-ar="← العودة إلى العقارات" data-en="← Back to properties">← العودة إلى العقارات</a>
<section class="detail-layout"><article class="detail-main"><div class="detail-gallery">{gallery}</div>{image_disclosure}<div class="detail-info-grid">{fields_html}</div><h2 data-ar="تفاصيل العقار" data-en="Property details">تفاصيل العقار</h2><p class="detail-description">{esc(description)}</p>{source_panel}{map_link}</article>
<aside class="detail-side"><h2>{esc(title)}</h2><p class="property-code"><b>رقم العقار:</b> {esc(code)}</p><div class="detail-price">{esc(price)}</div>{lead_form}</aside></section>"""
    robots = "noindex,follow" if post.get("starter_card") else "index,follow"
    canonical = BASE + "/properties/" + urllib.parse.quote(slug) + ".html"
    schema = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": canonical}
    return page(title + " | منزلي", description[:160], "properties/" + slug + ".html", body, page_id="property-detail", robots=robots, active="home", jsonld=schema, include_firebase=True)



def search_block(input_id: str = "listing-search") -> str:
    return f"""<div class="listing-tools"><input id="{input_id}" type="search" placeholder="ابحث بالمنطقة أو نوع العقار" data-ar-placeholder="ابحث بالمنطقة أو نوع العقار" data-en-placeholder="Search location or property type">
<select class="country-filter" aria-label="اختر الدولة">{country_options()}</select><button type="button" data-action="filter" aria-label="بحث">⌕</button></div>"""


def listing_page(posts: list[dict], title: str = "كل العقارات", description: str = "تصفح العقارات المنشورة على منزلي.", page_id: str = "properties", category: str = "") -> str:
    filtered = [post for post in posts if not category or post.get("category") == category]
    cards = "".join(property_card(post) for post in filtered)
    if not cards:
        cards = '<div class="page-empty">لا توجد إعلانات منشورة في هذا القسم حاليًا.</div>'
    body = f"""<section class="page-hero"><h1 data-ar="{esc(title)}" data-en="Properties">{esc(title)}</h1><p>{esc(description)}</p></section>
<main class="page-content">{search_block()}<p id="listing-count" class="result-count">{len(filtered)} عقار</p><div class="property-grid">{cards}</div></main>"""
    return page(title + " | منزلي", description, page_id + ".html", body, page_id=page_id, active="home")


def home_page(posts: list[dict]) -> str:
    cards = "".join(property_card(post) for post in posts[:12])
    if not cards:
        cards = '<div class="page-empty">لا توجد عقارات منشورة حاليًا. أضف إعلانًا في مدونة منزلي ليظهر هنا.</div>'
    categories = [
        ("فلل", "Villas", "villas.html", "villa"),
        ("أراضي", "Land", "lands.html", "land"),
        ("شقق", "Apartments", "apartments.html", "apartment"),
        ("محلات", "Shops", "shops.html", "shop"),
    ]
    category_html = "".join(
        f'<a class="category-button" href="{BASE}/{href}"><span class="category-icon">{icon(svg)}</span><span data-ar="{ar}" data-en="{en}">{ar}</span></a>'
        for ar, en, href, svg in categories
    )
    wa = wa_link("السلام عليكم، أبحث عن عقار. النوع:\nالدولة:\nالمنطقة:\nالميزانية:\nشراء أم إيجار؟")
    hero_image = "https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=88"
    body = f"""<main class="home-main"><section class="home-hero"><img src="{hero_image}" alt="منزل" onerror="this.style.display='none'"><div class="hero-shade"></div>
<div class="hero-title"><strong data-ar="منزلي" data-en="Menzely">منزلي</strong><span data-ar="بيتك القادم يبدأ من هنا" data-en="Your next home starts here">بيتك القادم يبدأ من هنا</span></div>
<div class="search-wrap"><div class="search-bar"><input id="property-search" type="search" placeholder="ابحث عن منطقة أو نوع عقار" data-ar-placeholder="ابحث عن منطقة أو نوع عقار" data-en-placeholder="Search area or property type"><select class="country-filter" aria-label="اختر الدولة">{country_options()}</select><button type="button" class="search-button" data-action="filter" aria-label="بحث">⌕</button></div></div>
</section>
<section class="section"><div class="section-heading"><div><h2 data-ar="تصفح الأقسام" data-en="Browse categories">تصفح الأقسام</h2><p data-ar="اختر نوع العقار الذي تبحث عنه" data-en="Choose the property type you need">اختر نوع العقار الذي تبحث عنه</p></div></div><div class="category-row">{category_html}</div></section>
<section class="section compact"><div class="section-heading"><div><h2 data-ar="أحدث العقارات" data-en="Latest properties">أحدث العقارات</h2><p data-ar="فرص سوقية بأسعار وروابط من مصادرها الأصلية" data-en="View each property's details and price">شاهد تفاصيل كل عقار وسعره</p></div><a class="view-all" href="{BASE}/properties.html" data-ar="عرض الكل ←" data-en="View all →">عرض الكل ←</a></div><p id="listing-count" class="result-count">{len(posts)} عقارات</p><div class="property-grid">{cards}</div></section>
<section class="market-sources section"><div class="section-heading"><div><h2 data-ar="تصفح إعلانات السوق من مصدرها" data-en="Browse market listings at their source">تصفح إعلانات السوق من مصدرها</h2><p data-ar="اعرف المصادر التي نرصد منها الفرص العقارية، وافتح الإعلان الأصلي من بطاقة كل وحدة." data-en="Explore our property sources and open the original listing from each property card.">اعرف المصادر التي نرصد منها الفرص العقارية، وافتح الإعلان الأصلي من بطاقة كل وحدة.</p></div></div><div class="market-source-grid"><a href="https://www.dubizzle.com.eg/properties/" target="_blank" rel="noopener noreferrer"><strong>دوبيزل مصر (OLX)</strong><span>عقارات للبيع والإيجار</span><small>تصفح المصدر ←</small></a><a href="https://www.propertyfinder.eg/en/buy/properties-for-sale.html" target="_blank" rel="noopener noreferrer"><strong>Property Finder</strong><span>عقارات للبيع في مصر</span><small>تصفح المصدر ←</small></a><a href="https://aqarmap.com.eg/" target="_blank" rel="noopener noreferrer"><strong>عقارماب</strong><span>بحث عن عقارات للبيع والإيجار</span><small>تصفح المصدر ←</small></a><a href="https://www.bayut.eg/en/" target="_blank" rel="noopener noreferrer"><strong>Bayut Egypt</strong><span>شقق وفلل للبيع والإيجار</span><small>تصفح المصدر ←</small></a><a href="https://novaterraegypt.com/ar/" target="_blank" rel="noopener noreferrer"><strong>Nova Terra</strong><span>عقارات ريسيل في الشيخ زايد</span><small>تصفح المصدر ←</small></a><a href="https://www.emlikk.com/" target="_blank" rel="noopener noreferrer"><strong>اِملِك</strong><span>إعلانات عقارية موثقة من الناشرين</span><small>تصفح المصدر ←</small></a></div><p class="market-source-note">بيانات كل وحدة مربوطة بصفحة الإعلان الأصلية. الصور التوضيحية داخل منزلي لا تمثل صورة العقار الفعلية، ويجب التأكد من التوفر والسعر من المصدر قبل اتخاذ قرار.</p></section>
<section class="request-banner"><h2 data-ar="تبحث عن عقار بمواصفات معينة؟" data-en="Looking for a specific property?">تبحث عن عقار بمواصفات معينة؟</h2><p data-ar="أرسل نوع العقار والبلد والمنطقة والميزانية، وسنتابع طلبك." data-en="Send your type, country, area and budget and we will follow up.">أرسل نوع العقار والبلد والمنطقة والميزانية، وسنتابع طلبك.</p><a class="button-gold" href="{wa}" target="_blank" rel="noopener" data-ar="أرسل طلبك عبر واتساب" data-en="Send your request">أرسل طلبك عبر واتساب</a></section></main>"""
    schema = {"@context": "https://schema.org", "@type": "WebSite", "name": "منزلي", "url": BASE + "/", "inLanguage": "ar-EG"}
    return page("منزلي | عقارات للبيع والإيجار", "تصفح العقارات وابحث حسب المنطقة والنوع والدولة.", "", body, active="home", jsonld=schema)


def account_page() -> str:
    body = """<main class="account-card">
<h1 data-ar="حسابك في منزلي" data-en="Your Menzely account">حسابك في منزلي</h1>
<p data-ar="سجّل الدخول لإدارة بياناتك وطلباتك." data-en="Sign in to manage your profile and requests.">سجّل الدخول لإدارة بياناتك وطلباتك.</p>
<div id="auth-entry">
<div class="auth-tabs"><button id="auth-login-tab" class="active-login" type="button" data-ar="تسجيل الدخول" data-en="Log in">تسجيل الدخول</button><button id="auth-register-tab" type="button" data-ar="إنشاء حساب" data-en="Create account">إنشاء حساب</button></div>
<form id="login-form" class="auth-form"><div><label for="login-email" data-ar="البريد الإلكتروني" data-en="Email">البريد الإلكتروني</label><input id="login-email" type="email" required autocomplete="email"></div><div><label for="login-password" data-ar="كلمة المرور" data-en="Password">كلمة المرور</label><input id="login-password" type="password" required minlength="6" autocomplete="current-password"></div><button class="auth-submit login" type="submit" data-ar="تسجيل الدخول" data-en="Log in">تسجيل الدخول</button><button id="reset-password" type="button" class="auth-link" data-ar="نسيت كلمة المرور؟" data-en="Forgot password?">نسيت كلمة المرور؟</button></form>
<form id="register-form" class="auth-form" hidden><div><label for="register-name" data-ar="الاسم بالكامل" data-en="Full name">الاسم بالكامل</label><input id="register-name" required autocomplete="name"></div><div><label for="register-phone" data-ar="رقم الهاتف" data-en="Phone number">رقم الهاتف</label><input id="register-phone" required autocomplete="tel" inputmode="tel"></div><div><label for="register-email" data-ar="البريد الإلكتروني" data-en="Email">البريد الإلكتروني</label><input id="register-email" type="email" required autocomplete="email"></div><div><label for="register-type" data-ar="نوع الحساب" data-en="Account type">نوع الحساب</label><select id="register-type"><option value="buyer" data-ar="باحث عن عقار" data-en="Property seeker">باحث عن عقار</option><option value="owner" data-ar="مالك عقار / بائع" data-en="Owner / Seller">مالك عقار / بائع</option><option value="broker" data-ar="وسيط عقاري / تاجر" data-en="Real estate broker">وسيط عقاري / تاجر</option></select></div><div><label for="register-password" data-ar="كلمة المرور (6 أحرف على الأقل)" data-en="Password (6+ characters)">كلمة المرور (6 أحرف على الأقل)</label><input id="register-password" type="password" required minlength="6" autocomplete="new-password"></div><button class="auth-submit register" type="submit" data-ar="إنشاء حساب جديد" data-en="Create account">إنشاء حساب جديد</button></form>
</div>
<section id="account-dashboard" class="account-dashboard" hidden>
<div class="account-user-head"><div class="account-avatar">م</div><div class="account-user-copy"><strong data-ar="حسابك نشط" data-en="Your account is active">حسابك نشط</strong><span id="account-email"></span><small id="account-type-label"></small></div><button id="account-logout" type="button" class="account-logout" data-ar="تسجيل الخروج" data-en="Sign out">تسجيل الخروج</button></div>
<section class="account-settings-section"><h2 data-ar="ضبط الحساب" data-en="Account settings">ضبط الحساب</h2>
<form id="account-profile-form" class="auth-form">
<div><label for="account-profile-name" data-ar="اسم الحساب" data-en="Account name">اسم الحساب</label><input id="account-profile-name" required minlength="2" maxlength="80" autocomplete="name"></div>
<div><label for="account-profile-phone" data-ar="رقم الهاتف" data-en="Phone number">رقم الهاتف</label><input id="account-profile-phone" type="tel" inputmode="tel" required autocomplete="tel"></div>
<div><label for="account-profile-type" data-ar="نوع الحساب: مشتري أم تاجر؟" data-en="Account type: buyer or seller?">نوع الحساب: مشتري أم تاجر؟</label><select id="account-profile-type"><option value="buyer">مشتري / باحث عن عقار</option><option value="owner">تاجر / مالك عقار</option><option value="broker">تاجر / وسيط عقاري</option></select></div>
<button class="auth-submit login" type="submit" data-ar="حفظ بيانات الحساب" data-en="Save account details">حفظ بيانات الحساب</button>
</form></section>
<section class="account-settings-section"><h2 data-ar="تغيير كلمة المرور" data-en="Change password">تغيير كلمة المرور</h2>
<form id="change-password-form" class="auth-form">
<div><label for="account-current-password" data-ar="كلمة المرور الحالية" data-en="Current password">كلمة المرور الحالية</label><input id="account-current-password" type="password" required autocomplete="current-password"></div>
<div><label for="account-new-password" data-ar="كلمة المرور الجديدة" data-en="New password">كلمة المرور الجديدة</label><input id="account-new-password" type="password" required minlength="6" autocomplete="new-password"></div>
<div><label for="account-confirm-password" data-ar="تأكيد كلمة المرور الجديدة" data-en="Confirm new password">تأكيد كلمة المرور الجديدة</label><input id="account-confirm-password" type="password" required minlength="6" autocomplete="new-password"></div>
<button class="auth-submit register" type="submit" data-ar="تغيير كلمة المرور" data-en="Update password">تغيير كلمة المرور</button>
</form></section>
</section>
<div id="auth-message" class="auth-message" role="status" aria-live="polite"></div>
</main>"""
    return page("حسابي | منزلي", "تسجيل الدخول وإدارة بيانات الحساب في منصة منزلي.", "account.html", body, page_id="account", robots="noindex,follow", active="account", include_firebase=True)


def favorites_page(posts: list[dict]) -> str:
    cards = "".join(property_card(post) for post in posts)
    if not cards:
        cards = '<div class="page-empty">لا توجد عقارات للعرض حاليًا.</div>'
    body = f"""<section class="page-hero"><h1 data-ar="عقاراتك المفضلة" data-en="Your favorites">عقاراتك المفضلة</h1><p data-ar="العقارات التي تحفظها ستظهر هنا." data-en="Properties you save will appear here.">العقارات التي تحفظها ستظهر هنا.</p></section><main class="page-content"><p id="listing-count" class="result-count">{len(posts)} عقارات</p><div class="property-grid">{cards}</div><div id="favorites-empty" class="page-empty" hidden><strong data-ar="لم تضف عقارات إلى المفضلة بعد" data-en="No favorites yet">لم تضف عقارات إلى المفضلة بعد</strong><p><a class="button-dark" href="{BASE}/properties.html" data-ar="تصفح العقارات" data-en="Browse properties">تصفح العقارات</a></p></div></main>"""
    return page("المفضلة | منزلي", "العقارات التي أضفتها إلى المفضلة.", "favorites.html", body, page_id="favorites", robots="noindex,follow", active="favorites")


def notifications_page() -> str:
    body = '<section class="page-hero"><h1 data-ar="الإشعارات" data-en="Notifications">الإشعارات</h1><p data-ar="آخر التحديثات المتعلقة بطلباتك." data-en="Updates related to your requests.">آخر التحديثات المتعلقة بطلباتك.</p></section><main class="page-content"><div class="page-empty" data-ar="لا توجد إشعارات جديدة حاليًا." data-en="No new notifications right now.">لا توجد إشعارات جديدة حاليًا.</div></main>'
    return page("الإشعارات | منزلي", "إشعارات حسابك على منزلي.", "notifications.html", body, page_id="notifications", robots="noindex,follow", active="notifications")


def simple_page(title: str, description: str, body: str, path: str) -> str:
    return page(title + " | منزلي", description, path, body, active="home")


def add_property_page() -> str:
    body = f"""<section class="page-hero"><h1 data-ar="اعرض عقارك" data-en="List your property">اعرض عقارك</h1><p data-ar="املأ بيانات العقار الأساسية، ثم أرسلها لنا عبر واتساب مع الصور." data-en="Enter the property details, then send them with photos through WhatsApp.">املأ بيانات العقار الأساسية، ثم أرسلها لنا عبر واتساب مع الصور.</p></section>
<main class="page-content">
<section class="content-card owner-form-card">
<h2 data-ar="بيانات العقار" data-en="Property details">بيانات العقار</h2>
<form id="add-property-form" class="lead-form">
<div class="form-grid">
<div class="form-field"><label for="owner-property-title" data-ar="عنوان العقار" data-en="Property title">عنوان العقار</label><input id="owner-property-title" name="title" required maxlength="100" placeholder="مثال: شقة للبيع في مدينة نصر"></div>
<div class="form-field"><label for="owner-property-type" data-ar="نوع العقار" data-en="Property type">نوع العقار</label><select id="owner-property-type" name="type" required><option value="">اختر النوع</option><option>شقة</option><option>فيلا</option><option>أرض</option><option>محل تجاري</option><option>مكتب</option><option>شاليه</option><option>عقار آخر</option></select></div>
<div class="form-field"><label for="owner-property-status" data-ar="الغرض" data-en="Listing type">الغرض</label><select id="owner-property-status" name="status" required><option value="">اختر</option><option>للبيع</option><option>للإيجار</option></select></div>
<div class="form-field"><label for="owner-property-country" data-ar="الدولة" data-en="Country">الدولة</label><select id="owner-property-country" name="country"><option>مصر</option><option>الإمارات</option><option>السعودية</option><option>قطر</option><option>دولة أخرى</option></select></div>
<div class="form-field"><label for="owner-property-location" data-ar="المنطقة / المدينة" data-en="Area / city">المنطقة / المدينة</label><input id="owner-property-location" name="location" required maxlength="120"></div>
<div class="form-field"><label for="owner-property-price" data-ar="السعر المعلن" data-en="Listed price">السعر المعلن</label><input id="owner-property-price" name="price" required maxlength="60" placeholder="اكتب السعر والعملة بوضوح"></div>
<div class="form-field"><label for="owner-property-area" data-ar="المساحة" data-en="Area">المساحة</label><input id="owner-property-area" name="area" required maxlength="40" placeholder="مثال: 160 متر"></div>
<div class="form-field"><label for="owner-property-phone" data-ar="رقم هاتف المعلن" data-en="Advertiser phone">رقم هاتف المعلن</label><input id="owner-property-phone" name="phone" type="tel" inputmode="tel" required maxlength="20"></div>
<div class="form-field form-wide"><label for="owner-property-description" data-ar="وصف مختصر" data-en="Short description">وصف مختصر</label><textarea id="owner-property-description" name="description" rows="4" maxlength="1200"></textarea></div>
<div class="form-field form-wide"><label for="owner-property-maps" data-ar="رابط الموقع على خرائط Google (اختياري)" data-en="Google Maps link (optional)">رابط الموقع على خرائط Google (اختياري)</label><input id="owner-property-maps" name="maps" type="url" placeholder="https://maps.google.com/..."></div>
</div>
<button class="button-gold lead-submit" type="submit" data-ar="إرسال بيانات العقار عبر واتساب" data-en="Send property details on WhatsApp">إرسال بيانات العقار عبر واتساب</button>
<p class="form-hint" data-ar="بعد فتح واتساب، أرسل صور العقار والمستندات التي تثبت حقك في الإعلان عنه. لا ننشر بيانات غير مكتملة أو غير موثقة." data-en="After WhatsApp opens, send property photos and documents confirming your right to advertise it. Incomplete or unverified details are not published.">بعد فتح واتساب، أرسل صور العقار والمستندات التي تثبت حقك في الإعلان عنه. لا ننشر بيانات غير مكتملة أو غير موثقة.</p>
</form></section></main>
<a class="whatsapp-float" href="{WHATSAPP}" target="_blank" rel="noopener" aria-label="واتساب منزلي"><svg viewBox="0 0 32 32" aria-hidden="true"><path fill="currentColor" d="M16 3C8.83 3 3 8.72 3 15.78c0 2.48.73 4.9 2.1 6.96L3 29l6.49-2.03a13.2 13.2 0 0 0 6.5 1.7h.01C23.17 28.67 29 22.95 29 15.89 29 8.82 23.17 3 16 3zm0 23.4c-2.01 0-3.98-.53-5.7-1.54l-.41-.24-3.86 1.2 1.26-3.73-.27-.42a10.6 10.6 0 0 1-1.7-5.69C5.32 10.1 10.1 5.4 16 5.4s10.68 4.8 10.68 10.49S21.9 26.4 16 26.4zm5.86-7.86c-.32-.16-1.9-.92-2.2-1.02-.3-.11-.52-.16-.74.16-.22.32-.85 1.02-1.04 1.23-.19.21-.38.24-.7.08-.32-.16-1.34-.49-2.55-1.56-.94-.82-1.58-1.82-1.77-2.14-.19-.32-.02-.49.14-.65.14-.14.32-.38.48-.57.16-.19.21-.32.32-.54.1-.22.05-.4-.03-.57-.08-.16-.74-1.74-1.01-2.38-.27-.63-.54-.54-.74-.55l-.63-.01c-.22 0-.57.08-.87.4-.3.32-1.14 1.1-1.14 2.68s1.17 3.1 1.34 3.31c.16.21 2.3 3.47 5.57 4.86.78.33 1.38.53 1.85.68.78.24 1.49.2 2.05.12.63-.09 1.9-.76 2.17-1.5.27-.74.27-1.37.19-1.5-.08-.13-.3-.21-.62-.37z"/></svg><span>واتساب</span></a>"""
    return page("اعرض عقارك | منزلي", "أرسل بيانات عقارك وصوره إلى فريق منزلي لمراجعتها.", "add-property.html", body, page_id="add-property", active="add")


def generate_site(posts: list[dict], output_dir) -> int:
    output = __import__("pathlib").Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "properties").mkdir(exist_ok=True)

    (output / "index.html").write_text(home_page(posts), encoding="utf-8")
    (output / "properties.html").write_text(listing_page(posts), encoding="utf-8")
    (output / "account.html").write_text(account_page(), encoding="utf-8")
    (output / "favorites.html").write_text(favorites_page(posts), encoding="utf-8")
    (output / "notifications.html").write_text(notifications_page(), encoding="utf-8")
    (output / "add-property.html").write_text(add_property_page(), encoding="utf-8")

    for filename, category, title, description in [
        ("villas.html", "فلل", "فلل", "تصفح الفلل."),
        ("apartments.html", "شقق", "شقق", "تصفح الشقق."),
        ("lands.html", "أراضي", "أراضي", "تصفح الأراضي."),
        ("shops.html", "محلات", "محلات", "تصفح المحلات التجارية."),
    ]:
        (output / filename).write_text(listing_page(posts, title, description, filename[:-5], category), encoding="utf-8")

    content_pages = {
        "about.html": ("عن منزلي", "منصة منزلي العقارية", '<section class="page-hero"><h1>عن منزلي</h1><p>منصة تساعد الباحثين عن العقارات على استكشاف الإعلانات والتواصل بشأنها.</p></section>'),
        "contact.html": ("تواصل معنا", "تواصل مع منصة منزلي", f'<section class="page-hero"><h1>تواصل معنا</h1><p>للاستفسارات حول العقارات أو التعاون، تواصل معنا عبر <a href="{WHATSAPP}">واتساب</a>.</p></section>'),
        "privacy.html": ("سياسة الخصوصية", "سياسة الخصوصية لمنصة منزلي", '<section class="page-hero"><h1>سياسة الخصوصية</h1><p>قد نجمع الاسم ورقم الهاتف والبريد الإلكتروني وبيانات العقار ورقم الطلب عند التسجيل أو طلب التواصل. تُستخدم هذه المعلومات لإدارة الحساب ومتابعة طلبات العقارات والتواصل مع العميل بشأن العقار المحدد. تُحفظ طلبات التواصل في قاعدة بيانات خاصة ولا تُعرض للعامة. عند متابعة الطلب عبر واتساب، تُرسل الرسالة إلى رقم المعلن أو فريق منزلي بحسب البيانات المتاحة. لا يتضمن الموقع بوابة دفع إلكترونية.</p></section>'),
    }
    for filename, (title, description, body) in content_pages.items():
        (output / filename).write_text(simple_page(title, description, body, filename), encoding="utf-8")

    for post in posts:
        slug = post.get("slug") or post.get("id")
        target = output / "properties" / (slug + ".html")
        target.write_text(property_page(post), encoding="utf-8")

    sitemap_urls = [BASE + "/", BASE + "/properties.html", BASE + "/account.html", BASE + "/favorites.html", BASE + "/notifications.html", BASE + "/add-property.html", BASE + "/villas.html", BASE + "/apartments.html", BASE + "/lands.html", BASE + "/shops.html", BASE + "/about.html", BASE + "/contact.html", BASE + "/privacy.html"]
    sitemap_urls += [BASE + "/properties/" + p["slug"] + ".html" for p in posts if not p.get("starter_card")]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{html.escape(url)}</loc></url>\n" for url in sitemap_urls) + "</urlset>\n"
    (output / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (output / "sitemap.txt").write_text("\n".join(sitemap_urls) + "\n", encoding="utf-8")
    (output / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (output / "favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="#071d3b"/><path d="M8 31 32 9l24 22M14 28v28h36V28M26 56V38h12v18" fill="none" stroke="#e5b44b" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/></svg>', encoding="utf-8")
    (output / ".nojekyll").write_text("", encoding="utf-8")
    return len(posts)
