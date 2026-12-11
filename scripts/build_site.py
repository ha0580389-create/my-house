#!/usr/bin/env python3
"""Build the public, crawlable Arabic Menzely real-estate website from Blogger posts.

This script uses only Python's standard library. If Blogger is temporarily unavailable,
it still builds all public category and information pages with an honest empty-state.
"""
from __future__ import annotations
import html
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://ha0580389-create.github.io/my-house"
BLOG = "https://my-h0u2e.blogspot.com"
LABEL = "عقار-منزلي"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT
FEED_URL = BLOG + "/feeds/posts/default/-/" + urllib.parse.quote(LABEL, safe="") + "?alt=json&max-results=150"
WHATSAPP = "https://wa.me/201016961083"
NAVY = "#071D3B"
GOLD = "#E5B44B"

CATEGORIES = [
    ("villas.html", "فلل", "فلل للبيع والإيجار", "تصفح الفلل المعروضة للبيع أو الإيجار، وتعرّف على المساحة والموقع والسعر والتفاصيل المتاحة لكل عقار."),
    ("apartments.html", "شقق", "شقق للبيع والإيجار", "اكتشف الشقق المعروضة للبيع أو الإيجار في المناطق المختلفة، مع تفاصيل الإعلان والصور ووسيلة التواصل المتاحة."),
    ("lands.html", "أراضي", "أراضي للبيع", "تصفح إعلانات الأراضي المتاحة، وراجع المساحة والموقع والسعر والبيانات المنشورة لكل قطعة أرض."),
    ("shops.html", "محلات", "محلات تجارية للبيع والإيجار", "شاهد إعلانات المحلات والمساحات التجارية المتاحة، وتواصل بشأن العقار من خلال بيانات الإعلان."),
]
STATIC_PAGES = ["properties.html", "villas.html", "apartments.html", "lands.html", "shops.html", "about.html", "contact.html", "privacy.html", "add-property.html"]

CSS = r"""
:root{--navy:#071d3b;--navy2:#0e3155;--gold:#e5b44b;--ink:#172438;--muted:#69778b;--paper:#f5f7fa;--line:#e6ebf1;--white:#fff}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font-family:Tahoma,Arial,sans-serif;line-height:1.75}a{color:inherit;text-decoration:none}img{max-width:100%;display:block}
.wrap{width:min(1160px,calc(100% - 36px));margin-inline:auto}.topbar{background:var(--navy);color:#fff;border-bottom:3px solid var(--gold)}.topbar-inner{min-height:76px;display:flex;align-items:center;justify-content:space-between;gap:20px}.brand{display:flex;align-items:center;gap:12px;font-weight:900;font-size:24px;color:var(--gold)}.brand-mark{width:44px;height:44px;border:2px solid var(--gold);border-radius:14px;display:grid;place-items:center}.brand-mark svg{width:30px;height:30px}.nav{display:flex;align-items:center;gap:22px;flex-wrap:wrap;font-size:14px}.nav a{color:#fff;opacity:.9}.nav a:hover{color:var(--gold)}.nav .nav-cta{background:var(--gold);color:var(--navy);padding:9px 15px;border-radius:10px;font-weight:900}
.hero{background:linear-gradient(125deg,#06172c,#0d3157 65%,#164267);color:#fff;padding:65px 0 58px;position:relative;overflow:hidden}.hero:after{content:"";position:absolute;width:480px;height:480px;border-radius:50%;border:1px solid #e5b44b35;left:-110px;top:-250px;box-shadow:0 0 0 42px #e5b44b0a,0 0 0 88px #e5b44b08}.hero-content{position:relative;z-index:1;max-width:760px}.eyebrow{display:inline-block;color:#f4d58d;background:#e5b44b19;border:1px solid #e5b44b45;border-radius:40px;padding:5px 13px;font-size:12px;font-weight:800}.hero h1{font-size:clamp(30px,5vw,48px);line-height:1.35;margin:17px 0 12px;font-weight:900}.hero p{font-size:17px;color:#dce6f1;max-width:720px;margin:0 0 25px}.search{display:flex;max-width:700px;background:#fff;border:1px solid #ffffff55;border-radius:15px;padding:6px;gap:6px;box-shadow:0 12px 35px #0002}.search input{flex:1;min-width:0;border:0;outline:0;padding:12px 15px;font:inherit;color:var(--ink);background:transparent}.search button,.btn{background:var(--gold);border:0;color:var(--navy);font:inherit;font-weight:900;padding:11px 22px;border-radius:11px;cursor:pointer}.btn-dark{display:inline-flex;align-items:center;justify-content:center;background:var(--navy);color:#fff;padding:11px 19px;border-radius:11px;font-weight:900}.btn-outline{display:inline-flex;align-items:center;border:1px solid #d9e0e8;padding:10px 16px;border-radius:11px;font-weight:800;color:var(--navy)}
.section{padding:48px 0}.section-head{display:flex;align-items:end;justify-content:space-between;gap:18px;margin-bottom:23px}.section-head h2{margin:0;color:var(--navy);font-size:27px}.section-head p{margin:5px 0 0;color:var(--muted);font-size:14px}.text-link{font-weight:900;color:#956818;font-size:14px}.categories{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}.category-card{background:#fff;border:1px solid var(--line);border-radius:18px;padding:23px 17px;text-align:center;box-shadow:0 6px 22px #0b23400a;transition:transform .2s,border-color .2s}.category-card:hover{transform:translateY(-4px);border-color:var(--gold)}.category-icon{width:64px;height:64px;margin:0 auto 12px;background:#f2f5f9;border-radius:50%;display:grid;place-items:center;color:var(--navy)}.category-icon svg{width:34px;height:34px}.category-card h3{margin:0;color:var(--navy);font-size:19px}.category-card p{margin:7px 0 0;font-size:12px;color:var(--muted)}
.listings{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.property-card{background:#fff;border:1px solid var(--line);border-radius:17px;overflow:hidden;box-shadow:0 5px 20px #0b23400a;display:flex;flex-direction:column}.property-card img{width:100%;height:210px;object-fit:cover;background:#e8edf2}.property-placeholder{height:210px;background:linear-gradient(135deg,#e9eef4,#f8f9fb);display:grid;place-items:center;color:#9aa7b7;font-size:14px}.property-body{padding:16px;display:flex;flex-direction:column;gap:7px;flex:1}.property-type{font-size:11px;color:#92691f;font-weight:900}.property-card h3{margin:0;color:var(--navy);font-size:17px;line-height:1.5}.property-location{color:var(--muted);font-size:12px}.property-price{font-size:18px;font-weight:900;color:var(--navy);margin-top:auto;padding-top:7px}.property-meta{display:flex;gap:12px;flex-wrap:wrap;font-size:11px;color:#68778b}.property-body .btn-outline{margin-top:8px;justify-content:center}
.empty{padding:34px;text-align:center;background:#fff;border:1px dashed #ccd5df;border-radius:18px;color:var(--muted)}.empty strong{display:block;color:var(--navy);font-size:18px;margin-bottom:6px}.intro-grid{display:grid;grid-template-columns:1.2fr .8fr;gap:28px;align-items:center}.info-panel{background:#fff;border:1px solid var(--line);border-radius:20px;padding:25px}.info-panel h2{color:var(--navy);margin:0 0 8px}.info-panel p{color:var(--muted);font-size:14px}.note{background:#fff8e7;border:1px solid #f2dfb6;border-radius:14px;padding:13px;color:#76551c;font-size:12px;line-height:1.9}
.page-hero{background:linear-gradient(120deg,#071d3b,#123e68);color:white;padding:38px 0}.page-hero h1{font-size:32px;margin:0 0 8px}.page-hero p{margin:0;color:#dce6f1;max-width:800px}.breadcrumbs{font-size:12px;color:#79889a;margin:18px 0}.breadcrumbs a{color:#92691f}
.content{background:#fff;border:1px solid var(--line);border-radius:18px;padding:25px;margin:22px 0}.content h2,.content h3{color:var(--navy)}.content p,.content li{color:#4f5d70;font-size:14px;line-height:2}.content ul{padding-right:22px}
.detail-layout{display:grid;grid-template-columns:1.4fr .6fr;gap:22px}.detail-main,.detail-side{background:#fff;border:1px solid var(--line);border-radius:18px;padding:20px}.detail-gallery{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.detail-gallery img{height:245px;width:100%;object-fit:cover;border-radius:13px;background:#e9eef4}.field-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:18px 0}.field{background:#f5f7fa;padding:12px;border-radius:12px;font-size:12px;color:var(--muted)}.field b{display:block;color:var(--navy);font-size:14px}.footer{background:#06172c;color:#dce6f1;margin-top:30px;padding:34px 0 20px}.footer-grid{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:25px}.footer h3{color:var(--gold);margin:0 0 10px}.footer a{display:block;color:#dce6f1;font-size:13px;margin:6px 0}.footer p{font-size:12px;color:#b9c6d5}.copyright{border-top:1px solid #ffffff20;margin-top:25px;padding-top:15px;font-size:11px;color:#aebdcc}
.market-discovery{background:#fff}
.market-source-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.market-source-card{display:flex;flex-direction:column;gap:9px;padding:21px;background:#fff;border:1px solid var(--line);border-radius:17px;box-shadow:0 6px 22px #0b23400a;transition:transform .2s,border-color .2s}
.market-source-card:hover{transform:translateY(-3px);border-color:var(--gold)}
.market-source-brand{font-size:12px;color:#956818;font-weight:900}
.market-source-card h3{margin:0;color:var(--navy);font-size:18px}
.market-source-card p{margin:0;color:var(--muted);font-size:13px;line-height:1.9}
.market-source-card strong{margin-top:auto;color:var(--navy);font-size:13px}
.market-request{margin-top:19px;padding:22px;background:linear-gradient(120deg,#071d3b,#123e68);border-radius:18px;color:#fff}
.market-request h3{margin:0 0 5px;color:#fff}.market-request p{margin:0 0 13px;color:#dce6f1;font-size:13px}
@media(max-width:850px){.market-source-grid{grid-template-columns:1fr 1fr}}
@media(max-width:560px){.market-source-grid{grid-template-columns:1fr}}
@media(max-width:850px){.nav{gap:12px}.categories{grid-template-columns:repeat(2,1fr)}.listings{grid-template-columns:repeat(2,1fr)}.intro-grid,.detail-layout{grid-template-columns:1fr}.footer-grid{grid-template-columns:1fr 1fr}}
@media(max-width:560px){.wrap{width:min(100% - 26px,1160px)}.topbar-inner{padding:12px 0;align-items:flex-start;flex-direction:column;gap:10px}.nav{width:100%;gap:9px 16px;font-size:12px}.nav .nav-cta{margin-right:auto;padding:7px 11px}.hero{padding:43px 0}.hero p{font-size:14px}.search{flex-direction:column}.search button{width:100%}.section{padding:34px 0}.section-head h2{font-size:22px}.categories{gap:10px}.category-card{padding:17px 9px}.category-card h3{font-size:16px}.category-card p{font-size:11px}.listings{grid-template-columns:1fr}.property-card img,.property-placeholder{height:225px}.page-hero h1{font-size:26px}.content,.detail-main,.detail-side{padding:16px}.footer-grid{grid-template-columns:1fr}.detail-gallery{grid-template-columns:1fr 1fr}.detail-gallery img{height:160px}.field-grid{grid-template-columns:1fr 1fr}}
"""

def esc(value):
    return html.escape(str(value or ""), quote=True)

def brand_svg():
    return '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M5 23 24 7l19 16" fill="none" stroke="#e5b44b" stroke-width="3.5" stroke-linecap="round"/><path d="M11 21v21h26V21" fill="none" stroke="#e5b44b" stroke-width="3.5" stroke-linejoin="round"/><path d="M20 42V29h9v13" fill="none" stroke="#fff" stroke-width="2.5"/></svg>'

def nav():
    links = [
        ("index.html","الرئيسية"),("properties.html","كل العقارات"),
        ("apartments.html","شقق"),("villas.html","فلل"),("lands.html","أراضي"),("shops.html","محلات"),
    ]
    return '<nav class="nav" aria-label="القائمة الرئيسية">' + "".join(
        f'<a href="{BASE}/{u}">{t}</a>' for u,t in links
    ) + f'<a class="nav-cta" href="{BASE}/add-property.html">اعرض عقارك</a></nav>'

def footer():
    return f"""
<footer class="footer"><div class="wrap"><div class="footer-grid">
<div><a class="brand" href="{BASE}/"><span class="brand-mark">{brand_svg()}</span><span>منزلي</span></a>
<p>منصة عقارية تساعدك على تصفح إعلانات العقارات والتواصل بشأنها بسهولة.</p></div>
<div><h3>تصفح العقارات</h3><a href="{BASE}/properties.html">كل العقارات</a><a href="{BASE}/apartments.html">شقق</a><a href="{BASE}/villas.html">فلل</a><a href="{BASE}/lands.html">أراضي</a><a href="{BASE}/shops.html">محلات</a></div>
<div><h3>منزلي</h3><a href="{BASE}/about.html">عن منزلي</a><a href="{BASE}/add-property.html">اعرض عقارك</a><a href="{BASE}/contact.html">تواصل معنا</a><a href="{BASE}/privacy.html">سياسة الخصوصية</a></div>
</div><div class="copyright">© {datetime.now().year} منزلي. جميع الحقوق محفوظة.</div></div></footer>"""

def page(title, description, path, body, jsonld=None, robots="index,follow"):
    canonical = BASE + ("/" + path if path else "/")
    schema = ""
    if jsonld:
        schema = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False).replace("</","<\\/") + "</script>"
    return f"""<!doctype html>
<html lang="ar-EG" dir="rtl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}">
<meta name="robots" content="{robots}"><link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website"><meta property="og:locale" content="ar_EG">
<meta property="og:site_name" content="منزلي"><meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{esc(canonical)}">
<meta name="theme-color" content="{NAVY}"><link rel="icon" href="{BASE}/favicon.svg" type="image/svg+xml">
<link rel="sitemap" type="application/xml" href="{BASE}/sitemap.xml">
<style>{CSS}</style>{schema}
</head><body>
<header class="topbar"><div class="wrap topbar-inner"><a class="brand" href="{BASE}/"><span class="brand-mark">{brand_svg()}</span><span>منزلي</span></a>{nav()}</div></header>
{body}{footer()}
</body></html>"""

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.images=[]
        self.links=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag in ("br","p","div","li","tr","h1","h2","h3"):
            self.parts.append("\n")
        if tag=="img":
            src=attrs.get("src") or attrs.get("data-src")
            if src and src.startswith("https://"):
                self.images.append(src)
        if tag=="a":
            href=attrs.get("href")
            if href and href.startswith("https://"):
                self.links.append(href)
    def handle_endtag(self, tag):
        if tag in ("p","div","li","tr","h1","h2","h3"):
            self.parts.append("\n")
    def handle_data(self, data):
        text=re.sub(r"\s+"," ",data).strip()
        if text: self.parts.append(text+" ")

def parse_html(content):
    parser=TextExtractor()
    try: parser.feed(content or "")
    except Exception: pass
    raw="".join(parser.parts).replace("\r","\n")
    lines=[]
    for line in raw.split("\n"):
        line=re.sub(r"[ \t]+"," ",line).strip()
        if line: lines.append(line)
    text="\n".join(lines)
    return text, list(dict.fromkeys(parser.images)), list(dict.fromkeys(parser.links))

def field(text, names):
    pattern=r"(?:^|\s)(?:"+"|".join(names)+r")\s*[:：]\s*([^\n]+)"
    m=re.search(pattern,text,re.I)
    return m.group(1).strip() if m else ""

def infer_category(title, typ, labels, text):
    sample=" ".join([title,typ," ".join(labels),text[:400]])
    if re.search(r"فيلا|فيلات|تاون ?هاوس|توين ?هاوس|فلل",sample): return "فلل"
    if re.search(r"أرض|ارض|أراضي|اراضي",sample): return "أراضي"
    if re.search(r"شقة|شقق|شقه|دوبلكس|استوديو",sample): return "شقق"
    if re.search(r"محل|محلات|تجاري",sample): return "محلات"
    return ""

ARABIC_MAP = str.maketrans({
    "ا":"a","أ":"a","إ":"e","آ":"aa","ب":"b","ت":"t","ث":"th","ج":"g","ح":"h","خ":"kh",
    "د":"d","ذ":"z","ر":"r","ز":"z","س":"s","ش":"sh","ص":"s","ض":"d","ط":"t","ظ":"z",
    "ع":"a","غ":"gh","ف":"f","ق":"q","ك":"k","ل":"l","م":"m","ن":"n","ه":"h","ة":"h",
    "و":"w","ؤ":"w","ي":"y","ى":"a","ئ":"y","ء":"","ـ":"","پ":"p","چ":"ch","گ":"g"
})
def slugify(title, ident):
    slug=title.translate(ARABIC_MAP).lower()
    slug=re.sub(r"[^a-z0-9]+","-",slug).strip("-")[:65].strip("-")
    if not slug: slug="property"
    return slug+"-"+re.sub(r"[^0-9]","",ident)[-7:] if re.search(r"\d",ident) else slug+"-"+hashlib.sha1(title.encode("utf-8")).hexdigest()[:7]

def load_posts():
    request=urllib.request.Request(FEED_URL,headers={"User-Agent":"MenzelySearchSite/1.0 (+https://ha0580389-create.github.io/my-house/)"})
    with urllib.request.urlopen(request,timeout=25) as response:
        data=json.loads(response.read().decode("utf-8"))
    posts=[]
    for entry in data.get("feed",{}).get("entry",[]):
        title=(entry.get("title") or {}).get("$t","").strip()
        content=(entry.get("content") or entry.get("summary") or {}).get("$t","")
        text,images,links=parse_html(content)
        labels=[(x or {}).get("term","") for x in entry.get("category",[])]
        typ=field(text,["النوع","نوع العقار"])
        category=infer_category(title,typ,labels,text)
        if not title or title.strip() in ("فلل","فيلات","أراضي","اراضي","أرض","ارض","شقق","محلات"):
            continue
        location=field(text,["الموقع","المنطقة","العنوان","المحافظة","مكان العقار"])
        price=field(text,["السعر","الثمن"])
        area=field(text,["المساحة"])
        rooms=field(text,["الغرف","عدد الغرف","غرف"])
        baths=field(text,["الحمامات","عدد الحمامات","حمامات"])
        status=field(text,["الحالة","الغرض"])
        contact=field(text,["رقم التواصل","رقم الهاتف","الهاتف","موبايل","واتساب","رقم واتساب"])
        maps=field(text,["رابط Google Maps","رابط الموقع","الموقع على خرائط جوجل"])
        desc=field(text,["الوصف","وصف العقار"]) or text[:420]
        # A category landing post without any property facts is not a listing.
        if not category and not any((location,price,area,rooms,baths,status)) and not images:
            continue
        ident=(entry.get("id") or {}).get("$t","")
        alternate=next((x.get("href") for x in entry.get("link",[]) if x.get("rel")=="alternate"),"")
        published=(entry.get("published") or entry.get("updated") or {}).get("$t","")
        thumbnail=(entry.get("media$thumbnail") or {}).get("url","")
        if thumbnail and thumbnail.startswith("https://"): images.insert(0,thumbnail)
        images=list(dict.fromkeys(images))[:8]
        if not maps:
            maps=next((u for u in links if "google.com/maps" in u or "maps.app.goo.gl" in u),"")
        posts.append({
            "title":title,"category":category or "عقارات","type":typ or category or "عقار",
            "location":location,"price":price,"area":area,"rooms":rooms,"baths":baths,
            "status":status,"contact":contact,"maps":maps,"description":desc,
            "images":images,"id":ident,"source":alternate,"published":published,
            "slug":slugify(title,ident)
        })
    # Do not generate duplicate detail pages for repeated feed entries.
    dedup={}
    for post in posts: dedup[post["slug"]]=post
    return list(dedup.values())

def property_card(post):
    href=BASE+"/properties/"+urllib.parse.quote(post["slug"])+".html"
    image=(f'<img loading="lazy" decoding="async" src="{esc(post["images"][0])}" alt="{esc(post["title"])} في {esc(post["location"])}">' if post["images"] else '<div class="property-placeholder">صورة العقار غير متاحة</div>')
    meta=" · ".join(x for x in [post["area"],post["rooms"],post["baths"]] if x)
    return f"""<article class="property-card">{image}<div class="property-body">
<span class="property-type">{esc(post["category"])} · {esc(post["status"] or "إعلان عقاري")}</span>
<h3><a href="{href}">{esc(post["title"])}</a></h3>
<div class="property-location">{esc(post["location"] or "الموقع يحدده المعلن")}</div>
<div class="property-price">{esc(post["price"] or "السعر عند التواصل")}</div>
<div class="property-meta">{esc(meta)}</div>
<a class="btn-outline" href="{href}">تفاصيل العقار</a>
</div></article>"""

def empty_state():
    return '<div class="empty"><strong>لا توجد إعلانات منشورة في هذا القسم حاليًا</strong><span>تابعنا لاحقًا لمشاهدة العقارات الجديدة، أو أرسل بيانات عقارك لنشره.</span><p><a class="btn-dark" href="'+BASE+'/add-property.html">اعرض عقارك</a></p></div>'

def breadcrumb(label):
    return f'<div class="wrap breadcrumbs"><a href="{BASE}/">الرئيسية</a> ← {esc(label)}</div>'

def category_page(filename, category, heading, desc, posts):
    selected=[p for p in posts if p["category"]==category]
    body=f"""<section class="page-hero"><div class="wrap"><h1>{esc(heading)}</h1><p>{esc(desc)}</p></div></section>
{breadcrumb(heading)}
<section class="section"><div class="wrap"><div class="section-head"><div><h2>{esc(heading)}</h2><p>الإعلانات المنشورة والمتاحة للتصفح على منزلي</p></div><span class="text-link">{len(selected)} إعلان</span></div>
<div class="listings">{''.join(property_card(p) for p in selected) if selected else empty_state()}</div></div></section>
<section class="wrap"><div class="content"><h2>كيف تختار العقار المناسب؟</h2><p>راجع موقع العقار ومساحته وسعره ووصفه والصور المتاحة. تواصل مع المعلن للتحقق من التفاصيل قبل اتخاذ قرار الشراء أو الإيجار، وتأكد من المستندات والملكية بنفسك.</p></div></section>"""
    return page(heading+" | منزلي",desc,filename,body,{"@context":"https://schema.org","@type":"CollectionPage","name":heading,"description":desc,"url":BASE+"/"+filename})

def listing_page(posts):
    body=f"""<section class="page-hero"><div class="wrap"><h1>كل العقارات على منزلي</h1><p>تصفح الإعلانات العقارية المنشورة للبيع والإيجار، وابحث حسب اسم المنطقة أو نوع العقار.</p></div></section>
{breadcrumb("كل العقارات")}
<section class="section"><div class="wrap"><div class="search" style="margin-bottom:22px;border:1px solid var(--line);box-shadow:none"><input id="listing-search" type="search" placeholder="ابحث بالمنطقة أو نوع العقار أو العنوان" aria-label="البحث في العقارات"><button type="button" onclick="filterListings()">بحث</button></div>
<p id="listing-count" class="property-location">{len(posts)} إعلان منشور</p>
<div class="listings" id="listing-grid">{''.join(property_card(p) for p in posts) if posts else empty_state()}</div></div></section>
<script>
function filterListings(){{var q=(document.getElementById('listing-search').value||'').trim().toLowerCase();var cards=[...document.querySelectorAll('#listing-grid article')];var shown=0;cards.forEach(function(c){{var ok=c.innerText.toLowerCase().includes(q);c.style.display=ok?'':'none';if(ok)shown++;}});document.getElementById('listing-count').textContent=shown+' إعلان';}}
var initialQuery=new URLSearchParams(location.search).get('q')||'';
document.getElementById('listing-search').value=initialQuery;
document.getElementById('listing-search').addEventListener('input',filterListings);
if(initialQuery)filterListings();
</script>"""
    return page("كل العقارات للبيع والإيجار في مصر | منزلي","تصفح إعلانات الشقق والفلل والأراضي والمحلات للبيع أو الإيجار على منصة منزلي العقارية.", "properties.html",body,{"@context":"https://schema.org","@type":"CollectionPage","name":"كل العقارات على منزلي","url":BASE+"/properties.html"})

def property_page(post):
    path="properties/"+post["slug"]+".html"
    canonical=BASE+"/"+path
    title=post["title"]+" | منزلي"
    description=" ".join(x for x in [post["title"],post["category"],post["location"],post["price"],post["area"]] if x)[:155]
    images="".join(f'<img loading="lazy" src="{esc(u)}" alt="{esc(post["title"])}">' for u in post["images"][:6])
    fields=[("نوع العقار",post["type"]),("الحالة",post["status"]),("الموقع",post["location"]),("السعر",post["price"]),("المساحة",post["area"]),("الغرف",post["rooms"]),("الحمامات",post["baths"])]
    fields_html="".join(f'<div class="field"><b>{esc(k)}</b>{esc(v)}</div>' for k,v in fields if v)
    map_html=f'<p><a class="btn-outline" href="{esc(post["maps"])}" target="_blank" rel="noopener">عرض موقع العقار على خرائط Google</a></p>' if post["maps"].startswith("https://") else ""
    phone_digits=re.sub(r"\D","",post["contact"])
    if phone_digits.startswith("0"): phone_digits="20"+phone_digits[1:]
    contact_html=f'<a class="btn-dark" href="https://wa.me/{esc(phone_digits)}" target="_blank" rel="noopener">تواصل عبر واتساب المعلن</a>' if phone_digits else f'<a class="btn-dark" href="{WHATSAPP}?text={urllib.parse.quote("أرغب في الاستفسار عن: "+post["title"])}" target="_blank" rel="noopener">استفسر عن هذا العقار</a>'
    body=f"""<section class="page-hero"><div class="wrap"><h1>{esc(post["title"])}</h1><p>{esc(post["category"])} {("في "+esc(post["location"])) if post["location"] else ""}</p></div></section>
{breadcrumb(post["title"])}
<section class="section"><div class="wrap detail-layout"><article class="detail-main">
<div class="detail-gallery">{images if images else '<div class="property-placeholder">صور العقار غير متاحة</div>'}</div>
<div class="field-grid">{fields_html or '<div class="field">تفاصيل إضافية: تواصل مع المعلن للاستفسار.</div>'}</div>
<h2>وصف العقار</h2><p>{esc(post["description"])}</p>{map_html}
<p class="property-location">تاريخ الإعلان: {esc(post["published"][:10] if post["published"] else "غير محدد")}</p>
</article><aside class="detail-side"><span class="property-type">{esc(post["category"])}</span><h2>{esc(post["title"])}</h2><p class="property-price">{esc(post["price"] or "السعر عند التواصل")}</p><p class="property-location">{esc(post["location"])}</p>{contact_html}
<p class="note" style="margin-top:18px">تحقق من بيانات العقار والمستندات والملكية بنفسك قبل إتمام أي اتفاق.</p>
</aside></div></section>"""
    schema={"@context":"https://schema.org","@type":"RealEstateListing","name":post["title"],"description":description,"url":canonical,"datePosted":post["published"]}
    if post["images"]: schema["image"]=post["images"]
    if post["location"]: schema["address"]={"@type":"PostalAddress","addressLocality":post["location"],"addressCountry":"EG"}
    return page(title,description,path,body,schema)

def build():
    posts=[]
    feed_error=""
    try:
        posts=load_posts()
        print("Loaded Blogger posts:",len(posts))
    except Exception as exc:
        feed_error=str(exc)
        print("WARNING: Blogger feed unavailable; building with empty listing cards:",feed_error)
    website_schema={"@context":"https://schema.org","@graph":[
        {"@type":"Organization","name":"منزلي","url":BASE+"/","description":"منصة عقارية لتصفح إعلانات العقارات والتواصل بشأنها"},
        {"@type":"WebSite","name":"منزلي","url":BASE+"/","inLanguage":"ar-EG"}
    ]}
    recent=sorted(posts,key=lambda p:p["published"],reverse=True)[:6]
    recent_html="".join(property_card(p) for p in recent) if recent else empty_state()
    request_text="السلام عليكم، أبحث عن عقار عبر منزلي. النوع: \\nالمنطقة: \\nالميزانية: \\nالغرض (شراء/إيجار):"
    request_link=WHATSAPP+"?text="+urllib.parse.quote(request_text)
    market_section=f"""<section class="section market-discovery"><div class="wrap">
<div class="section-head"><div><h2>استكشف العروض العقارية في السوق</h2><p>روابط مباشرة إلى نتائج بحث حية في منصات عقارية معروفة، حتى تصل إلى العروض المتاحة الآن.</p></div><span class="text-link">مصادر خارجية</span></div>
<div class="market-source-grid">
<a class="market-source-card" href="https://www.dubizzle.com.eg/properties/" target="_blank" rel="noopener noreferrer"><span class="market-source-brand">دوبيزل مصر · OLX</span><h3>عقارات للبيع والإيجار</h3><p>استكشف الشقق والفلل والأراضي والعقارات التجارية، واستخدم فلاتر المنطقة والسعر والمساحة داخل المصدر الأصلي.</p><strong>افتح إعلانات دوبيزل ←</strong></a>
<a class="market-source-card" href="https://www.propertyfinder.eg/en/buy/apartments-for-sale.html" target="_blank" rel="noopener noreferrer"><span class="market-source-brand">Property Finder Egypt</span><h3>شقق للبيع</h3><p>تصفح إعلانات الشقق المتاحة في المحافظات والمناطق المختلفة، مع تفاصيل كل إعلان لدى ناشره.</p><strong>افتح إعلانات الشقق ←</strong></a>
<a class="market-source-card" href="https://www.propertyfinder.eg/en/buy/villas-for-sale.html" target="_blank" rel="noopener noreferrer"><span class="market-source-brand">Property Finder Egypt</span><h3>فلل للبيع</h3><p>اكتشف الفلل والوحدات المستقلة والتفاصيل والصور وطرق التواصل على الموقع الأصلي.</p><strong>افتح إعلانات الفلل ←</strong></a>
</div>
<p class="note" style="margin-top:16px">ملاحظة مهمة: هذه روابط بحث خارجية وليست إعلانات منشورة على منزلي. بيانات العقارات وأرقام أصحابها تظل على المنصات الأصلية، ولا ننسبها إلى منزلي دون إذن أصحابها.</p>
<div class="market-request"><h3>تبحث عن عقار بمواصفات معينة؟</h3><p>أرسل نوع العقار والمنطقة والميزانية، وسجّل طلبك لدى منزلي لنتابع معك عندما تتوفر عروض مناسبة من معلنين متعاونين.</p><a class="btn" href="{request_link}" target="_blank" rel="noopener noreferrer">أرسل طلبك العقاري عبر واتساب</a></div>
</div></section>"""
    category_cards=[]
    svg_icons=[
      '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.8"><path d="M5 22 24 7l19 15M10 20v21h28V20M19 41V27h10v14"/><path d="M15 24h18"/></svg>',
      '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.8"><rect x="6" y="8" width="15" height="33" rx="2"/><rect x="27" y="17" width="15" height="24" rx="2"/><path d="M11 14h5m-5 7h5m-5 7h5m16-4h5m-5 7h5"/></svg>',
      '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.8"><path d="m5 19 19-13 19 13M9 18v24h30V18M19 42V28h10v14"/><path d="M4 44h40"/></svg>',
      '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.8"><path d="M5 19h38v23H5zM3 19l4-11h34l4 11"/><path d="M14 42V29h13v13M15 8v11m10-11v11m10-11v11"/></svg>'
    ]
    for (i,(file,category,heading,desc)) in enumerate(CATEGORIES):
        n=sum(1 for p in posts if p["category"]==category)
        category_cards.append(f'<a class="category-card" href="{BASE}/{file}"><span class="category-icon">{svg_icons[i]}</span><h3>{category}</h3><p>{n} إعلان متاح</p></a>')
    body=f"""<main>
<section class="hero"><div class="wrap"><div class="hero-content"><span class="eyebrow">منصة منزلي العقارية</span>
<h1>بيتك القادم يبدأ من هنا</h1>
<p>ابحث عن شقة أو فيلا أو أرض أو محل للبيع والإيجار. تصفح الإعلانات المنشورة، وشاهد التفاصيل والصور وموقع العقار قبل التواصل.</p>
<form class="search" action="{BASE}/properties.html" method="get"><input name="q" type="search" placeholder="اكتب المنطقة أو نوع العقار الذي تبحث عنه" aria-label="ابحث عن عقار"><button type="submit">ابحث عن عقار</button></form>
</div></div></section>
<section class="section"><div class="wrap"><div class="section-head"><div><h2>تصفح حسب نوع العقار</h2><p>اختر القسم المناسب وابدأ البحث</p></div></div><div class="categories">{''.join(category_cards)}</div></div></section>
{market_section}
<section class="section" style="background:#eef2f6"><div class="wrap"><div class="section-head"><div><h2>أحدث العقارات</h2><p>أحدث الإعلانات المنشورة على منزلي</p></div><a class="text-link" href="{BASE}/properties.html">عرض كل العقارات ←</a></div><div class="listings">{recent_html}</div></div></section>
<section class="section"><div class="wrap intro-grid"><div><span class="eyebrow" style="background:#f5e9ca;color:#74531a;border-color:#ead9ae">لماذا منزلي؟</span><h2 style="color:#071d3b;font-size:29px">تصفح أوضح، وقرار عقاري على معلومات</h2><p style="color:#69778b;line-height:2">نجمع إعلانات العقارات في أقسام واضحة، ونساعدك على الوصول إلى تفاصيل الإعلان ووسيلة التواصل المتاحة. راجع المعلومات وتأكد منها قبل إتمام أي اتفاق.</p><a class="btn-dark" href="{BASE}/properties.html">ابدأ تصفح العقارات</a></div><div class="info-panel"><h2>هل تريد عرض عقارك؟</h2><p>أرسل بيانات العقار وصوره ورابط موقعه من خرائط Google، وسيتم مراجعة البيانات قبل النشر.</p><a class="btn" href="{BASE}/add-property.html">اعرض عقارك على منزلي</a><p class="note" style="margin-top:15px">لا توجد مدفوعات داخل الموقع. توجد ملحوظة اتفاقية بعمولة 10% من قيمة الصفقة عند إتمام بيع ناجح فقط.</p></div></div></section>
</main>"""
    home=page("منزلي | عقارات للبيع والإيجار في مصر","منصة منزلي العقارية لتصفح الشقق والفلل والأراضي والمحلات للبيع والإيجار. ابحث عن عقارك وشاهد الصور والتفاصيل وموقع الإعلان.", "",body,website_schema)
    (OUT/"index.html").write_text(home,encoding="utf-8")
    (OUT/"properties.html").write_text(listing_page(posts),encoding="utf-8")
    for filename,category,heading,desc in CATEGORIES:
        (OUT/filename).write_text(category_page(filename,category,heading,desc,posts),encoding="utf-8")
    (OUT/"properties").mkdir(exist_ok=True)
    for post in posts:
        dest=OUT/"properties"/(post["slug"]+".html")
        dest.write_text(property_page(post),encoding="utf-8")
    about_body=f"""<section class="page-hero"><div class="wrap"><h1>عن منصة منزلي</h1><p>منزلي منصة لتصفح إعلانات العقارات والتواصل بشأنها.</p></div></section>{breadcrumb("عن منزلي")}<section class="wrap"><article class="content"><h2>ما هي منزلي؟</h2><p>منزلي مساحة إلكترونية لعرض إعلانات العقارات وتسهيل وصول الباحثين عن عقار إلى تفاصيل الإعلان وبيانات التواصل المتاحة.</p><h3>مهم قبل أي اتفاق</h3><p>المعلومات المنشورة مقدمة من المعلنين، وعلى المستخدم التحقق من صحة البيانات والملكية والمستندات والمعاينة على الطبيعة قبل دفع أي مبالغ أو توقيع اتفاق.</p><p>منزلي منصة مستقلة، ولا تمثل جهة حكومية أو هيئة رسمية.</p></article></section>"""
    (OUT/"about.html").write_text(page("عن منزلي | المنصة العقارية","تعرف على منصة منزلي العقارية وطريقة تصفح الإعلانات والتحقق من تفاصيل العقار قبل الاتفاق.","about.html",about_body),encoding="utf-8")
    contact_body=f"""<section class="page-hero"><div class="wrap"><h1>تواصل مع منزلي</h1><p>للاستفسار عن الموقع أو إرسال بيانات عقارك.</p></div></section>{breadcrumb("تواصل معنا")}<section class="wrap"><article class="content"><h2>التواصل عبر واتساب</h2><p>يمكنك مراسلتنا بخصوص الموقع أو إرسال إعلان عقاري مكتمل البيانات والصور ورابط الموقع.</p><a class="btn-dark" href="{WHATSAPP}" target="_blank" rel="noopener">ابدأ محادثة واتساب</a></article></section>"""
    (OUT/"contact.html").write_text(page("تواصل معنا | منزلي","تواصل مع فريق منزلي عبر واتساب للاستفسارات وإرسال بيانات العقارات.","contact.html",contact_body),encoding="utf-8")
    add_body=f"""<section class="page-hero"><div class="wrap"><h1>اعرض عقارك على منزلي</h1><p>جهّز صورة العقار والبيانات الأساسية ورابط موقعه على خرائط Google.</p></div></section>{breadcrumb("اعرض عقارك")}<section class="wrap"><article class="content"><h2>البيانات المطلوبة</h2><ul><li>نوع العقار: شقة أو فيلا أو أرض أو محل.</li><li>الحالة: للبيع أو للإيجار.</li><li>المحافظة والمنطقة والعنوان.</li><li>السعر والمساحة والتفاصيل الأساسية.</li><li>وصف مختصر وصورة واضحة أو أكثر للعقار.</li><li>رابط الموقع من Google Maps.</li><li>اسم المعلن ورقم التواصل.</li></ul><h2>إرسال الإعلان</h2><p>أرسل البيانات والصور ورابط الموقع عبر واتساب حتى تصلنا معلومات الإعلان كاملة.</p><a class="btn-dark" href="{WHATSAPP}?text={urllib.parse.quote('السلام عليكم، أريد عرض عقاري على منزلي. نوع العقار:\\nالحالة:\\nالمنطقة:\\nالسعر:\\nالمساحة:\\nرابط Google Maps:')}" target="_blank" rel="noopener">أرسل بيانات العقار والصور</a><p class="note" style="margin-top:18px">ملحوظة: العمولة المتفق عليها 10% من قيمة الصفقة عند إتمام عملية بيع ناجحة فقط. هذه ملحوظة اتفاقية وليست تحصيلًا إلكترونيًا؛ لا توجد مدفوعات داخل الموقع.</p></article></section>"""
    (OUT/"add-property.html").write_text(page("اعرض عقارك على منزلي","أرسل بيانات العقار وصوره ورابط موقعه على Google Maps لنشر إعلانك على منزلي.","add-property.html",add_body),encoding="utf-8")
    privacy_body=f"""<section class="page-hero"><div class="wrap"><h1>سياسة الخصوصية</h1><p>معلومات عن البيانات التي قد تقدمها عند استخدام خدمات منزلي.</p></div></section>{breadcrumb("سياسة الخصوصية")}<section class="wrap"><article class="content"><h2>البيانات والحسابات</h2><p>إذا أنشأت حسابًا، تتم معالجة بيانات تسجيل الدخول بواسطة Firebase Authentication، وقد تُحفظ بيانات الملف الشخصي وطلبات المعاينة في Firebase Firestore لتقديم وظائف الحساب.</p><h2>بيانات الإعلانات</h2><p>تعرض صفحات العقارات بيانات وصور الإعلانات المنشورة على مدونة منزلي. قد تنتقل إلى واتساب البيانات التي تختار إرسالها بنفسك عند التواصل.</p><h2>التواصل</h2><p>لا يتضمن الموقع حاليًا بوابة دفع أو تحصيل أموال إلكترونيًا.</p><h2>التحكم في الحساب</h2><p>يمكنك التواصل معنا لطلب المساعدة المتعلقة ببيانات حسابك أو طلباتك.</p><h2>التحديثات</h2><p>قد يتم تحديث هذه السياسة عند إضافة وظائف جديدة، ويظهر تاريخ التحديث في الصفحة المنشورة.</p><p>آخر تحديث: ديسمبر 2026.</p></article></section>"""
    (OUT/"privacy.html").write_text(page("سياسة الخصوصية | منزلي","سياسة الخصوصية لمنصة منزلي العقارية، وبيانات الحسابات والإعلانات وطلبات المعاينة.","privacy.html",privacy_body),encoding="utf-8")
    (OUT/"404.html").write_text(page("الصفحة غير موجودة | منزلي","الصفحة التي تبحث عنها غير متاحة. ارجع إلى الصفحة الرئيسية لمنزلي.","404.html",f'<section class="page-hero"><div class="wrap"><h1>الصفحة غير موجودة</h1><p>قد يكون الرابط تغيّر أو أُزيلت الصفحة.</p><p><a class="btn" href="{BASE}/">العودة للرئيسية</a></p></div></section>'),encoding="utf-8")
    sitemap_urls=[BASE+"/"]+[BASE+"/"+p for p in STATIC_PAGES]
    sitemap_urls += [BASE+"/properties/"+p["slug"]+".html" for p in posts]
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+ "".join(f"  <url><loc>{html.escape(u)}</loc></url>\n" for u in sitemap_urls) + "</urlset>\n"
    (OUT/"sitemap.xml").write_text(sitemap,encoding="utf-8")
    # Google also supports plain-text sitemaps: one absolute canonical URL per line.
    text_sitemap="\n".join(sitemap_urls)+"\n"
    (OUT/"sitemap.txt").write_text(text_sitemap,encoding="utf-8")
    (OUT/"robots.txt").write_text(
        "User-agent: *\nAllow: /\n"
        "Sitemap: "+BASE+"/sitemap.xml\n"
        "Sitemap: "+BASE+"/sitemap.txt\n",
        encoding="utf-8"
    )
    (OUT/"favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="#071d3b"/><path d="M8 31 32 9l24 22M14 28v28h36V28M26 56V38h12v18" fill="none" stroke="#e5b44b" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/></svg>',encoding="utf-8")
    (OUT/".nojekyll").write_text("",encoding="utf-8")
    print(f"Built website: {len(posts)} properties, {len(sitemap_urls)} URLs in sitemap.")
    if feed_error:
        print("Blogger feed warning (non-fatal):",feed_error)
    return 0

if __name__=="__main__":
    raise SystemExit(build())
