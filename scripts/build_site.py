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





# MENZELY_APP_STYLE_OVERRIDES
APP_CSS = r"""
:root{--n:#071D3B;--g:#E5B44B;--blue:#2563EB;--paper:#F7F8FA;--muted:#718096;--line:#e7ebf0}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:#e9edf2;color:#172438;font-family:'Cairo',Tahoma,Arial,sans-serif;line-height:1.65}
a{color:inherit;text-decoration:none}button,input,select{font:inherit}img{max-width:100%;display:block}
.app-shell{position:relative;width:min(100%,560px);min-height:100vh;margin:0 auto;background:var(--paper);box-shadow:0 0 35px rgba(7,29,59,.12);padding-bottom:94px;overflow:hidden}
.app-header{position:sticky;top:0;z-index:60;background:var(--n);color:#fff;padding:12px 12px 10px;border-bottom:2px solid rgba(229,180,75,.75)}
.app-header-row{display:flex;align-items:center;justify-content:space-between;gap:6px}
.app-brand{display:flex;align-items:center;gap:5px;color:var(--g);font-size:24px;font-weight:900;white-space:nowrap}.app-brand svg{width:36px;height:26px}
.header-actions{display:flex;align-items:center;gap:4px;justify-content:flex-end;flex-wrap:wrap}
.header-actions select,.lang-toggle{height:32px;border-radius:9px;border:1px solid rgba(255,255,255,.2);background:#0d2b52;color:#fff;padding:0 5px;font-size:10px;font-weight:800;max-width:82px}
.lang-toggle{cursor:pointer;min-width:34px}.auth-btn{border:0;border-radius:9px;padding:7px 7px;font-size:9px;font-weight:900;cursor:pointer;white-space:nowrap}
.auth-login{background:var(--g);color:var(--n)}.auth-register{background:var(--blue);color:#fff}
.top-category-nav{display:flex;gap:7px;overflow:auto;white-space:nowrap;padding:9px 10px;background:#fff;border-bottom:1px solid var(--line);scrollbar-width:none}
.top-category-nav::-webkit-scrollbar{display:none}.top-category-nav a{padding:6px 10px;background:#f3f5f8;border-radius:999px;font-size:10px;font-weight:800;color:var(--n)}
.top-category-nav a.nav-highlight{background:#fff5dc;color:#8b6219}
.home-main{padding-bottom:20px}.app-hero{position:relative;height:315px;background:var(--n);overflow:visible}
.app-hero>img{width:100%;height:100%;object-fit:cover}.app-hero-shade{position:absolute;inset:0;background:linear-gradient(0deg,rgba(4,19,38,.94),rgba(4,19,38,.12) 75%)}
.hero-glass{position:absolute;right:16px;bottom:48px;background:rgba(7,29,59,.78);backdrop-filter:blur(9px);border:1px solid rgba(255,255,255,.22);border-radius:18px;padding:11px 14px;color:#fff;max-width:82%}
.hero-glass strong{display:block;color:var(--g);font-size:20px;line-height:1.25}.hero-glass span{font-size:12px;color:rgba(255,255,255,.94)}
.hero-search-wrap{position:absolute;left:13px;right:13px;bottom:-23px;z-index:5}
.hero-search{display:flex;align-items:center;gap:8px;background:#fff;border:1px solid #e6eaf0;border-radius:999px;padding:7px 8px 7px 15px;box-shadow:0 9px 25px rgba(7,29,59,.15)}
.hero-search input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--n);font-size:12px;padding:7px}
.hero-search button{width:38px;height:38px;flex:0 0 38px;border:0;border-radius:50%;background:var(--g);color:var(--n);font-weight:900;cursor:pointer}
.app-section{padding:34px 14px 6px}.app-section.compact{padding-top:19px}
.app-section-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.app-section-head h2{margin:0;font-size:17px;font-weight:900;color:var(--n)}.app-section-head p{margin:2px 0 0;color:var(--muted);font-size:10px}
.app-text-link{font-size:11px;font-weight:900;color:#2563eb}
.category-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;text-align:center}
.category-tile{display:flex;flex-direction:column;align-items:center;gap:6px;border:0;background:transparent;padding:2px 0 4px;cursor:pointer;min-width:0}
.category-circle{width:63px;height:63px;border-radius:50%;background:#fff;border:1px solid #e7ebf0;box-shadow:0 4px 15px rgba(7,29,59,.07);display:grid;place-items:center;color:var(--n);transition:.2s}
.category-tile.active .category-circle{border:2px solid var(--n);background:#fff8e5}.category-circle svg{width:27px;height:27px}
.category-tile span{font-size:11px;font-weight:800;color:#526174}.category-tile.active span{color:var(--n)}
.property-list,.listings{display:grid;grid-template-columns:1fr;gap:13px}
.property-card{position:relative;background:#fff;border:1px solid #edf0f4;border-radius:22px;overflow:hidden;box-shadow:0 7px 22px rgba(7,29,59,.09);display:flex;flex-direction:column;min-width:0}
.property-image{height:185px;position:relative;background:#e7ebf0;overflow:hidden}.property-image img,.property-card>img{width:100%;height:100%;object-fit:cover}
.property-image:after{content:"";position:absolute;inset:auto 0 0;height:72px;background:linear-gradient(0deg,rgba(0,0,0,.76),transparent)}
.property-status{position:absolute;top:11px;right:11px;z-index:2;padding:5px 9px;border-radius:999px;background:rgba(7,29,59,.84);color:#fff;font-size:9px;font-weight:900}
.property-demo-label{position:absolute;top:11px;left:11px;z-index:2;padding:5px 9px;border-radius:999px;background:#fff2ce;color:#765316;font-size:9px;font-weight:900}
.property-price-overlay{position:absolute;bottom:9px;left:13px;z-index:2;color:var(--g);font-size:16px;font-weight:900;text-shadow:0 2px 5px #000}
.property-body{padding:12px 14px 14px;text-align:start}.property-body h3{margin:0;color:var(--n);font-size:15px;font-weight:900;line-height:1.5}
.property-place{margin-top:4px;color:#718096;font-size:10px;font-weight:700}
.property-meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:9px;color:#607086;font-size:10px;font-weight:800}
.property-actions{display:flex;gap:8px;margin-top:12px}.property-actions a{flex:1;text-align:center;padding:9px 8px;border-radius:12px;font-size:10px;font-weight:900}
.property-open{background:#eef2f7;color:var(--n)}.property-contact{background:var(--g);color:var(--n)}.property-card[hidden]{display:none!important}
.data-note{margin:11px 0 0;padding:9px 11px;background:#fff7e5;border:1px solid #f1dfb6;border-radius:12px;color:#75551c;font-size:10px;line-height:1.8}
.request-banner{margin:18px 14px 8px;border-radius:22px;padding:18px;background:linear-gradient(135deg,#071d3b,#0d3d66);color:#fff}
.request-banner h2{margin:0 0 5px;color:var(--g);font-size:16px}.request-banner p{margin:0 0 12px;color:#e5edf6;font-size:11px}
.request-banner a{display:inline-flex;background:var(--g);color:var(--n);font-size:11px;font-weight:900;border-radius:12px;padding:10px 14px}
.app-bottom-nav{position:fixed;bottom:0;left:50%;transform:translateX(-50%);z-index:80;width:min(100%,560px);height:75px;background:rgba(255,255,255,.98);backdrop-filter:blur(12px);border-top:1px solid #e8ecf1;box-shadow:0 -5px 19px rgba(7,29,59,.07);display:flex;align-items:flex-end;justify-content:space-around;padding:8px 6px max(8px,env(safe-area-inset-bottom))}
.app-bottom-nav a{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:end;gap:4px;color:#8793a3;font-size:9px;font-weight:800}.app-bottom-nav a.current{color:var(--n)}
.app-bottom-nav svg{width:21px;height:21px}.app-bottom-nav .plus-link{flex:1.15;margin-top:-25px;color:var(--n)}
.app-bottom-nav .plus-link i{width:55px;height:55px;border-radius:50%;border:4px solid #fff;background:var(--g);box-shadow:0 5px 18px rgba(7,29,59,.2);display:grid;place-items:center;font-style:normal;font-size:29px;font-weight:500}
.app-footer{padding:18px 16px 12px;text-align:center;color:#8b97a6;font-size:10px}
.page-hero{background:linear-gradient(120deg,#071d3b,#123e68);color:white;padding:23px 18px;border-radius:0 0 24px 24px}
.page-hero h1{font-size:21px;margin:0 0 5px}.page-hero p{margin:0;color:#dce6f1;font-size:11px}
.section{padding:20px 15px}.section-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:14px}
.section-head h2{font-size:17px;margin:0;color:var(--n)}.section-head p{font-size:10px;color:var(--muted);margin:3px 0 0}
.detail-layout{display:grid;grid-template-columns:1fr;gap:13px;padding:12px 15px}.detail-main,.detail-side{background:#fff;border:1px solid var(--line);border-radius:18px;padding:15px}
.detail-gallery{display:grid;grid-template-columns:repeat(2,1fr);gap:7px}.detail-gallery img{width:100%;height:145px;object-fit:cover;border-radius:12px}
.field-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:7px;margin:15px 0}.field{background:#f5f7fa;padding:10px;border-radius:11px;font-size:10px;color:var(--muted)}.field b{display:block;color:var(--n);font-size:11px}
.content{background:#fff;border:1px solid var(--line);border-radius:17px;padding:16px;margin:12px 15px}
.content h2,.content h3{color:var(--n);font-size:15px}.content p,.content li{color:#526174;font-size:11px;line-height:2}
.info-panel{background:#fff;border:1px solid var(--line);border-radius:17px;padding:15px}.info-panel h2{color:var(--n);font-size:15px}.info-panel p{color:var(--muted);font-size:11px}
.note{background:#fff8e7;border:1px solid #f2dfb6;border-radius:12px;padding:10px;color:#76551c;font-size:10px;line-height:1.9}
.search{display:flex;max-width:none;background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px;gap:6px}.search input{flex:1;min-width:0;border:0;outline:0;padding:9px 11px;font-size:11px}
.btn,.btn-dark,.btn-outline{display:inline-flex;align-items:center;justify-content:center;border-radius:12px;padding:9px 13px;font-size:11px;font-weight:900}
.btn{background:var(--g);color:var(--n)}.btn-dark{background:var(--n);color:#fff}.btn-outline{background:#f0f3f7;color:var(--n);border:1px solid #e1e7ee}
.intro-grid{display:grid;grid-template-columns:1fr;gap:12px}.footer{display:none}
.auth-overlay{display:none;position:fixed;inset:0;z-index:200;background:rgba(0,0,0,.64);backdrop-filter:blur(5px);align-items:flex-end;justify-content:center}
.auth-overlay.is-open{display:flex}.auth-sheet{width:min(100%,560px);max-height:92vh;overflow:auto;background:#fff;color:var(--n);border-radius:26px 26px 0 0;padding:20px 19px calc(22px + env(safe-area-inset-bottom));box-shadow:0 -10px 40px rgba(0,0,0,.18)}
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;gap:7px;padding:5px;background:#f1f4f8;border-radius:14px;margin:15px 0}
.auth-tabs button{padding:10px;border:0;border-radius:11px;font-size:11px;font-weight:900;cursor:pointer;color:#64748b;background:transparent}
.auth-tabs button.active-login{background:var(--g);color:var(--n)}.auth-tabs button.active-register{background:var(--blue);color:#fff}
.auth-form{display:grid;gap:10px}.auth-form label{font-size:10px;font-weight:900;color:#536176;display:block;margin:0 0 4px}
.auth-form input,.auth-form select{width:100%;padding:11px 12px;border:1px solid #e1e7ee;border-radius:11px;background:#fbfcfd;color:var(--n);font-size:12px}
.auth-submit{border:0;padding:12px;border-radius:12px;font-size:12px;font-weight:900;cursor:pointer;margin-top:4px}
.auth-submit.login{background:var(--g);color:var(--n)}.auth-submit.register{background:var(--blue);color:#fff}
.auth-message{display:none;margin:8px 0 0;padding:10px;border-radius:11px;font-size:10px;line-height:1.8;background:#f1f5f9;color:#334155}
.auth-message.show{display:block}.auth-message.error{background:#fff1f2;color:#9f1239}.auth-message.success{background:#ecfdf5;color:#166534}
@media(min-width:700px){body{padding:18px 0}.app-shell{border-radius:26px;min-height:calc(100vh - 36px);overflow:visible}.app-header{border-radius:26px 26px 0 0}.app-hero{height:360px}.auth-overlay{align-items:center;padding:18px}.auth-sheet{border-radius:24px;max-height:88vh}}
@media(max-width:370px){.header-actions{gap:3px}.header-actions select{max-width:72px}.auth-btn{padding:7px 5px;font-size:8px}.app-brand{font-size:20px}.category-circle{width:56px;height:56px}}
"""
APP_JS = r"""
(function(){
'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>Array.from(r.querySelectorAll(s));
let lang='ar';try{lang=localStorage.getItem('menzely_lang')||'ar';}catch(_){}
function applyLang(next){lang=next==='en'?'en':'ar';document.documentElement.lang=lang;document.documentElement.dir=lang==='en'?'ltr':'rtl';try{localStorage.setItem('menzely_lang',lang);}catch(_){};$$('[data-ar][data-en]').forEach(el=>el.textContent=el.getAttribute(lang==='en'?'data-en':'data-ar'));$$('[data-ar-placeholder][data-en-placeholder]').forEach(el=>el.placeholder=el.getAttribute(lang==='en'?'data-en-placeholder':'data-ar-placeholder'));const b=$('#language-toggle');if(b)b.textContent=lang==='ar'?'EN':'عربي';filterListings();}
function filterListings(){const q=(($('#property-search')?.value)||($('#listing-search')?.value)||'').trim().toLowerCase(),country=$('#country-select')?.value||'all',cat=$('#active-category')?.value||'all';let count=0;$$('.property-card').forEach(c=>{const show=(!q||(c.dataset.search||c.innerText).toLowerCase().includes(q))&&(country==='all'||c.dataset.country===country)&&(cat==='all'||c.dataset.category===cat);c.hidden=!show;if(show)count++;});const el=$('#listing-count');if(el)el.textContent=lang==='en'?count+' property cards':count+' بطاقة عقارية معروضة';$$('[data-category-filter]').forEach(b=>b.classList.toggle('active',cat===b.dataset.categoryFilter));}
function openAuth(mode){const o=$('#auth-overlay');if(!o)return;o.classList.add('is-open');o.setAttribute('aria-hidden','false');switchAuth(mode||'login');}
function closeAuth(){const o=$('#auth-overlay');if(o){o.classList.remove('is-open');o.setAttribute('aria-hidden','true');}}
function switchAuth(mode){const login=mode!=='register';$('#login-form').hidden=!login;$('#register-form').hidden=login;$('#auth-login-tab').classList.toggle('active-login',login);$('#auth-register-tab').classList.toggle('active-register',!login);$('#auth-message').className='auth-message';}
function showMessage(t,k){const e=$('#auth-message');e.textContent=t;e.className='auth-message show '+(k||'');}
async function authApi(){if(window.MENZELY_FIREBASE_READY)return await window.MENZELY_FIREBASE_READY;await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(new Error('Firebase not ready')),12000);window.addEventListener('menzely-firebase-ready',()=>{clearTimeout(t);resolve();},{once:true});});return await window.MENZELY_FIREBASE_READY;}
function errorText(e){const map={'auth/email-already-in-use':'هذا البريد مسجل بالفعل.','auth/invalid-email':'البريد الإلكتروني غير صحيح.','auth/weak-password':'كلمة المرور يجب ألا تقل عن 6 أحرف.','auth/user-not-found':'لا يوجد حساب بهذا البريد.','auth/wrong-password':'كلمة المرور غير صحيحة.','auth/invalid-credential':'البريد أو كلمة المرور غير صحيحين.','auth/operation-not-allowed':'يجب تفعيل تسجيل الدخول بالبريد وكلمة المرور في Firebase.','auth/network-request-failed':'تعذر الاتصال بالإنترنت.'};return map[e?.code]||'تعذر إكمال العملية. راجع إعدادات Firebase وحاول مرة أخرى.';}
function updateAuth(user){const l=$('#header-login'),r=$('#header-register');if(user){l.textContent=lang==='en'?'My account':'حسابي';l.onclick=()=>location.href='account.html';r.hidden=true;}else{l.textContent=lang==='en'?'Log in':'تسجيل الدخول';l.onclick=()=>openAuth('login');r.hidden=false;r.textContent=lang==='en'?'Sign up':'إنشاء حساب';r.onclick=()=>openAuth('register');}}
async function submit(e,mode){e.preventDefault();const b=$('button[type=submit]',e.currentTarget),old=b.textContent;b.disabled=true;b.textContent='جارٍ التنفيذ…';try{const api=await authApi();if(mode==='login'){const u=await api.signIn($('#login-email').value.trim(),$('#login-password').value);updateAuth(u);showMessage('تم تسجيل الدخول بنجاح.','success');setTimeout(closeAuth,900);}else{const displayName=$('#register-name').value.trim(),phone=$('#register-phone').value.trim(),email=$('#register-email').value.trim(),password=$('#register-password').value,accountType=$('#register-type').value;if(!displayName||!phone||!email||password.length<6)throw new Error('أكمل البيانات المطلوبة. كلمة المرور 6 أحرف على الأقل.');const u=await api.register({displayName,phone,email,password,accountType});updateAuth(u);showMessage('تم إنشاء الحساب بنجاح.','success');setTimeout(closeAuth,1000);}}catch(e){showMessage(e.message&&e.code==null?e.message:errorText(e),'error');}finally{b.disabled=false;b.textContent=old;}}
$('#language-toggle')?.addEventListener('click',()=>applyLang(lang==='ar'?'en':'ar'));
try{const c=localStorage.getItem('menzely_country');if(c&&$('#country-select'))$('#country-select').value=c;}catch(_){}
$('#country-select')?.addEventListener('change',e=>{try{localStorage.setItem('menzely_country',e.target.value);}catch(_){}filterListings();});
$('#property-search')?.addEventListener('input',filterListings);$('#listing-search')?.addEventListener('input',filterListings);
$$('[data-category-filter]').forEach(b=>b.addEventListener('click',()=>{$('#active-category').value=b.dataset.categoryFilter;filterListings();}));
$$('[data-auth]').forEach(b=>b.addEventListener('click',()=>openAuth(b.dataset.auth)));
$('#auth-close')?.addEventListener('click',closeAuth);$('#auth-overlay')?.addEventListener('click',e=>{if(e.target.id==='auth-overlay')closeAuth();});
$('#auth-login-tab')?.addEventListener('click',()=>switchAuth('login'));$('#auth-register-tab')?.addEventListener('click',()=>switchAuth('register'));
$('#login-form')?.addEventListener('submit',e=>submit(e,'login'));$('#register-form')?.addEventListener('submit',e=>submit(e,'register'));
$('#reset-password')?.addEventListener('click',async()=>{try{const em=$('#login-email').value.trim();if(!em)throw new Error('اكتب البريد الإلكتروني أولًا.');const api=await authApi();await api.resetPassword(em);showMessage('تم إرسال رابط استعادة كلمة المرور.','success');}catch(e){showMessage(e.message&&e.code==null?e.message:errorText(e),'error');}});
if(window.MENZELY_FIREBASE_READY)window.MENZELY_FIREBASE_READY.then(api=>api.onAuthStateChanged(updateAuth)).catch(()=>{});
applyLang(lang);filterListings();window.Menzely={openAuth,filterListings};
})();
"""
_original_load_posts = load_posts
_original_build = build
def _page_app_shell(title, description, path, body, jsonld=None, robots="index,follow"):
    canonical=BASE+("/"+path if path else "/")
    schema='<script type="application/ld+json">'+json.dumps(jsonld,ensure_ascii=False).replace("</","<\\/")+'</script>' if jsonld else ""
    return f"""<!doctype html><html lang="ar-EG" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}"><meta name="robots" content="{robots}">
<link rel="canonical" href="{esc(canonical)}"><meta name="theme-color" content="{NAVY}"><link rel="icon" href="{BASE}/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap" rel="stylesheet"><style>{CSS}{APP_CSS}</style>{schema}</head><body><div class="app-shell">
<header class="app-header"><div class="app-header-row"><a class="app-brand" href="{BASE}/"><svg viewBox="0 0 100 36" fill="none"><path d="M12 30 50 6 88 30" stroke="#E5B44B" stroke-width="4.5" stroke-linecap="round"/><path d="M26 27 50 12 74 27" stroke="#fff" stroke-width="2.5"/><rect x="65" y="9" width="5" height="9" rx="1" fill="#E5B44B"/></svg><span>منزلي</span></a>
<div class="header-actions"><select id="country-select" aria-label="Choose country"><option value="all" data-ar="كل الدول" data-en="All countries">كل الدول</option><option value="EG" data-ar="مصر" data-en="Egypt">مصر</option><option value="AE" data-ar="الإمارات" data-en="UAE">الإمارات</option><option value="SA" data-ar="السعودية" data-en="Saudi Arabia">السعودية</option><option value="QA" data-ar="قطر" data-en="Qatar">قطر</option></select><button id="language-toggle" class="lang-toggle" type="button">EN</button><button id="header-login" class="auth-btn auth-login" data-auth="login" type="button">تسجيل الدخول</button><button id="header-register" class="auth-btn auth-register" data-auth="register" type="button">إنشاء حساب</button></div></div></header>
<nav class="top-category-nav"><a href="{BASE}/" data-ar="الرئيسية" data-en="Home">الرئيسية</a><a href="{BASE}/properties.html" data-ar="كل العقارات" data-en="Properties">كل العقارات</a><a href="{BASE}/apartments.html" data-ar="شقق" data-en="Apartments">شقق</a><a href="{BASE}/villas.html" data-ar="فلل" data-en="Villas">فلل</a><a href="{BASE}/lands.html" data-ar="أراضي" data-en="Land">أراضي</a><a href="{BASE}/shops.html" data-ar="محلات" data-en="Shops">محلات</a><a class="nav-highlight" href="{BASE}/add-property.html" data-ar="اعرض عقارك" data-en="List property">اعرض عقارك</a></nav>
{body}<div class="app-footer">© {datetime.now().year} منزلي · <a href="{BASE}/privacy.html" data-ar="الخصوصية" data-en="Privacy">الخصوصية</a> · <a href="{BASE}/contact.html" data-ar="تواصل معنا" data-en="Contact">تواصل معنا</a></div>
<nav class="app-bottom-nav"><a class="current" href="{BASE}/"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 10.8 12 3l9 7.8V21h-6v-6H9v6H3z"/></svg><span data-ar="الرئيسية" data-en="Home">الرئيسية</span></a><a href="{BASE}/properties.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg><span data-ar="العقارات" data-en="Explore">العقارات</span></a><a class="plus-link" href="{BASE}/add-property.html"><i>＋</i><span data-ar="اعرض عقارك" data-en="List">اعرض عقارك</span></a><a href="{BASE}/properties.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 5h16v14H4z"/><path d="M8 9h8"/></svg><span data-ar="الطلبات" data-en="Requests">الطلبات</span></a><a href="#" data-auth="login"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg><span data-ar="حسابي" data-en="Account">حسابي</span></a></nav></div>
<div class="auth-overlay" id="auth-overlay" aria-hidden="true"><section class="auth-sheet" role="dialog" aria-modal="true"><div style="display:flex;justify-content:space-between;align-items:center"><strong data-ar="مرحبًا بك في منزلي" data-en="Welcome to Menzely">مرحبًا بك في منزلي</strong><button id="auth-close" type="button">×</button></div>
<div class="auth-tabs"><button id="auth-login-tab" class="active-login" type="button" data-ar="تسجيل الدخول" data-en="Log in">تسجيل الدخول</button><button id="auth-register-tab" type="button" data-ar="إنشاء حساب" data-en="Sign up">إنشاء حساب</button></div>
<form id="login-form" class="auth-form"><div><label for="login-email" data-ar="البريد الإلكتروني" data-en="Email">البريد الإلكتروني</label><input id="login-email" type="email" required autocomplete="email"></div><div><label for="login-password" data-ar="كلمة المرور" data-en="Password">كلمة المرور</label><input id="login-password" type="password" required minlength="6" autocomplete="current-password"></div><button class="auth-submit login" type="submit" data-ar="تسجيل الدخول" data-en="Log in">تسجيل الدخول</button><button id="reset-password" type="button" data-ar="نسيت كلمة المرور؟" data-en="Forgot password?">نسيت كلمة المرور؟</button></form>
<form id="register-form" class="auth-form" hidden><div><label for="register-name" data-ar="الاسم بالكامل" data-en="Full name">الاسم بالكامل</label><input id="register-name" required></div><div><label for="register-phone" data-ar="رقم الهاتف" data-en="Phone number">رقم الهاتف</label><input id="register-phone" required inputmode="tel"></div><div><label for="register-email" data-ar="البريد الإلكتروني" data-en="Email">البريد الإلكتروني</label><input id="register-email" type="email" required></div><div><label for="register-type" data-ar="نوع الحساب" data-en="Account type">نوع الحساب</label><select id="register-type"><option value="buyer" data-ar="باحث عن عقار" data-en="Property seeker">باحث عن عقار</option><option value="owner" data-ar="مالك عقار" data-en="Owner">مالك عقار</option><option value="broker" data-ar="وسيط عقاري" data-en="Broker">وسيط عقاري</option></select></div><div><label for="register-password" data-ar="كلمة المرور (6 أحرف على الأقل)" data-en="Password (6+ characters)">كلمة المرور (6 أحرف على الأقل)</label><input id="register-password" type="password" minlength="6" required autocomplete="new-password"></div><button class="auth-submit register" type="submit" data-ar="إنشاء حساب جديد" data-en="Create account">إنشاء حساب جديد</button></form><div id="auth-message" class="auth-message" role="status"></div></section></div>
<script type="module" src="{BASE}/firebase-client.js"></script><script>{APP_JS}</script></body></html>"""
def page(title, description, path, body, jsonld=None, robots="index,follow"):
    return _page_app_shell(title,description,path,body,jsonld,robots)
def demo_properties():
    rows=[
    ("villa-zayed-demo","فيلا فاخرة في الشيخ زايد","Luxury villa in Sheikh Zayed","فلل","فيلا","مصر","EG","الشيخ زايد - الجيزة","12,500,000 جنيه مصري","400 م²","5","3","https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1000&q=85"),
    ("apt-cairo-demo","شقة عصرية في القاهرة الجديدة","Modern apartment in New Cairo","شقق","شقة","مصر","EG","القاهرة الجديدة - القاهرة","4,200,000 جنيه مصري","175 م²","3","2","https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=1000&q=85"),
    ("land-oct-demo","قطعة أرض سكنية في 6 أكتوبر","Residential land in 6th of October","أراضي","أرض سكنية","مصر","EG","مدينة 6 أكتوبر - الجيزة","8,400,000 جنيه مصري","600 م²","","","https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1000&q=85"),
    ("shop-nasr-demo","محل تجاري في مدينة نصر","Retail shop in Nasr City","محلات","محل تجاري","مصر","EG","مدينة نصر - القاهرة","2,700,000 جنيه مصري","95 م²","","1","https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1000&q=85"),
    ("chalet-north-demo","شاليه على الساحل الشمالي","North Coast chalet","شقق","شاليه","مصر","EG","الساحل الشمالي - مطروح","6,500,000 جنيه مصري","120 م²","2","2","https://images.unsplash.com/photo-1600607687920-4e2a09cf159d?auto=format&fit=crop&w=1000&q=85"),
    ("apt-dubai-demo","شقة بإطلالة في دبي مارينا","Dubai Marina apartment","شقق","شقة","الإمارات","AE","دبي مارينا - دبي","1,850,000 درهم إماراتي","115 م²","2","2","https://images.unsplash.com/photo-1600607687644-c7171b42498f?auto=format&fit=crop&w=1000&q=85"),
    ("villa-riyadh-demo","فيلا عائلية في الرياض","Family villa in Riyadh","فلل","فيلا","السعودية","SA","حي النرجس - الرياض","1,250,000 ريال سعودي","300 م²","4","4","https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1000&q=85"),
    ("land-doha-demo","أرض سكنية في الدوحة","Residential land in Doha","أراضي","أرض سكنية","قطر","QA","الوكرة - قطر","950,000 ريال قطري","500 م²","","","https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1000&q=85"),
    ("apt-alex-demo","شقة مطلة على البحر في الإسكندرية","Sea-view apartment in Alexandria","شقق","شقة","مصر","EG","سموحة - الإسكندرية","3,100,000 جنيه مصري","145 م²","3","2","https://images.unsplash.com/photo-1600566753086-00f18fb6b3ea?auto=format&fit=crop&w=1000&q=85"),
    ("villa-doha-demo","فيلا حديثة في الدوحة","Modern villa in Doha","فلل","فيلا","قطر","QA","اللؤلؤة - الدوحة","3,200,000 ريال قطري","340 م²","5","4","https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1000&q=85")]
    result=[]
    for r in rows:
        ident,title,title_en,cat,typ,country,cc,loc,price,area,rooms,baths,image=r
        result.append({"id":ident,"slug":ident,"title":title,"title_en":title_en,"category":cat,"type":typ,"country":country,"country_code":cc,"location":loc,"price":price,"area":area,"rooms":rooms,"baths":baths,"status":"نموذج توضيحي","status_en":"Demo example","description":"بطاقة توضيحية لتصميم الموقع فقط. البيانات والسعر غير معتمدين ولا يمثلان إعلانًا حقيقيًا متاحًا.","images":[image],"contact":"","maps":"","source":"","published":"","demo":True})
    return result
def load_posts():
    try: live=_original_load_posts()
    except Exception as exc: print("Blogger unavailable; labelled sample cards will be shown:",exc); live=[]
    for p in live: p.setdefault("country","مصر");p.setdefault("country_code","EG");p.setdefault("demo",False)
    if len(live)<12:
        seen={p.get("title","").strip().lower() for p in live}
        live.extend([p for p in demo_properties() if p["title"].strip().lower() not in seen][:12-len(live)])
    return live
def property_card(post):
    href=BASE+"/properties/"+urllib.parse.quote(post["slug"])+".html"
    image=f'<img loading="lazy" src="{esc(post["images"][0])}" alt="{esc(post["title"])}">' if post.get("images") else '<div class="property-placeholder">صورة غير متاحة</div>'
    demo='<span class="property-demo-label" data-ar="نموذج توضيحي" data-en="Demo">نموذج توضيحي</span>' if post.get("demo") else ''
    cat_en={"فلل":"Villas","أراضي":"Land","شقق":"Apartments","محلات":"Shops"}.get(post.get("category",""),"Property")
    title_en=post.get("title_en",post.get("title",""))
    country_en={"مصر":"Egypt","الإمارات":"UAE","السعودية":"Saudi Arabia","قطر":"Qatar"}.get(post.get("country","مصر"),"Egypt")
    contact_text=("أبحث عن عقار حقيقي مشابه للنموذج: "+post["title"]) if post.get("demo") else ("استفسار عن: "+post["title"])
    contact=WHATSAPP+"?text="+urllib.parse.quote(contact_text)
    price=("مثال: " if post.get("demo") else "")+(post.get("price") or "السعر عند التواصل")
    return f"""<article class="property-card" data-country="{esc(post.get('country_code','EG'))}" data-category="{esc(post.get('category',''))}" data-search="{esc(' '.join([post.get('title',''),title_en,post.get('location',''),post.get('country','')]))}">
<div class="property-image">{image}<span class="property-status">{esc(post.get('status','إعلان عقاري'))}</span>{demo}<span class="property-price-overlay">{esc(price)}</span></div>
<div class="property-body"><h3><a href="{href}"><span data-ar="{esc(post['title'])}" data-en="{esc(title_en)}">{esc(post['title'])}</span></a></h3>
<div class="property-place">{esc(post.get('location',''))} · <span data-ar="{esc(post.get('country','مصر'))}" data-en="{esc(country_en)}">{esc(post.get('country','مصر'))}</span></div>
<div class="property-meta"><span>{esc(post.get('area',''))}</span>{('<span>'+esc(post.get('rooms',''))+' غرف</span>') if post.get('rooms') else ''}{('<span>'+esc(post.get('baths',''))+' حمامات</span>') if post.get('baths') else ''}<span data-ar="{esc(post.get('category',''))}" data-en="{esc(cat_en)}">{esc(post.get('category',''))}</span></div>
<div class="property-actions"><a class="property-open" href="{href}" data-ar="تفاصيل العقار" data-en="View details">تفاصيل العقار</a><a class="property-contact" href="{contact}" target="_blank" rel="noopener" data-ar="تواصل / استفسر" data-en="Enquire">تواصل / استفسر</a></div></div></article>"""
def property_page(post):
    path="properties/"+post["slug"]+".html";canonical=BASE+"/"+path
    desc=" ".join(x for x in [post["title"],post.get("category",""),post.get("location",""),post.get("price","")] if x)[:155]
    imgs="".join(f'<img loading="lazy" src="{esc(u)}" alt="{esc(post["title"])}">' for u in post.get("images",[])[:6])
    fields=[("نوع العقار",post.get("type","")),("الدولة",post.get("country","مصر")),("الموقع",post.get("location","")),("السعر",("مثال توضيحي: " if post.get("demo") else "")+post.get("price","")),("المساحة",post.get("area","")),("الغرف",post.get("rooms","")),("الحمامات",post.get("baths",""))]
    field_html="".join(f'<div class="field"><b>{esc(k)}</b>{esc(v)}</div>' for k,v in fields if v)
    note='<div class="note">هذا نموذج توضيحي فقط، وليس عقارًا حقيقيًا معروضًا للبيع أو الإيجار. لا توجد بيانات مالك أو رقم تواصل لهذا النموذج.</div>' if post.get("demo") else '<div class="note">تحقق من بيانات العقار والملكية والمستندات قبل أي اتفاق.</div>'
    text="أبحث عن عقار حقيقي مشابه لهذا النموذج: "+post["title"] if post.get("demo") else "استفسار عن: "+post["title"]
    contact=f'<a class="btn" href="{WHATSAPP}?text={urllib.parse.quote(text)}" target="_blank" rel="noopener">اطلب عقارًا مشابهًا / استفسر</a>'
    body=f"""<section class="page-hero"><h1>{esc(post["title"])}</h1><p>{esc(post.get("category",""))} · {esc(post.get("country","مصر"))} · {esc(post.get("location",""))}</p></section>
<div class="detail-layout"><article class="detail-main"><div class="detail-gallery">{imgs}</div><div class="field-grid">{field_html}</div><h2 data-ar="تفاصيل العقار" data-en="Property details">تفاصيل العقار</h2><p>{esc(post.get("description",""))}</p>{note}</article><aside class="detail-side"><h2>{esc(post["title"])}</h2><p class="property-price">{esc(post.get("price",""))}</p>{contact}</aside></div>"""
    return page(post["title"]+" | منزلي",desc,path,body,{"@context":"https://schema.org","@type":"WebPage","name":post["title"]},"noindex,follow" if post.get("demo") else "index,follow")
def build():
    result=_original_build()
    posts=load_posts()
    cats=[("فلل","Villas"),("أراضي","Land"),("شقق","Apartments"),("محلات","Shops")]
    icons=['<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3 2 12h3v9h6v-6h2v6h6v-9z"/></svg>','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 10l9-7 9 7M5 10v9h14v-9"/></svg>','<svg viewBox="0 0 24 24" fill="currentColor"><path d="M4 21V5a2 2 0 0 1 2-2h7v18z"/></svg>','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9l2-5h14l2 5M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0"/></svg>']
    tiles="".join(f'<button class="category-tile" data-category-filter="{c}" type="button"><span class="category-circle">{icons[i]}</span><span data-ar="{c}" data-en="{e}">{c}</span></button>' for i,(c,e) in enumerate(cats))
    cards="".join(property_card(p) for p in posts[:12])
    wa=WHATSAPP+"?text="+urllib.parse.quote("السلام عليكم، أبحث عن عقار. النوع:\\nالبلد:\\nالمنطقة:\\nالميزانية:\\nشراء أم إيجار؟")
    photo="https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=88"
    body=f"""<main class="home-main"><section class="app-hero"><img src="{photo}" alt="منزل نموذجي" onerror="this.style.display='none'"><div class="app-hero-shade"></div><div class="hero-glass"><strong data-ar="منزلي" data-en="Menzely">منزلي</strong><span data-ar="بيتك القادم يبدأ من هنا" data-en="Your next home starts here">بيتك القادم يبدأ من هنا</span></div><div class="hero-search-wrap"><div class="hero-search"><input id="property-search" type="search" placeholder="ابحث عن شقة أو فيلا أو أرض..." data-ar-placeholder="ابحث عن شقة أو فيلا أو أرض..." data-en-placeholder="Search apartments, villas or land..."><button type="button" onclick="document.getElementById('property-search').focus()">⌕</button></div></div></section>
<section class="app-section"><div class="app-section-head"><div><h2 data-ar="تصفح الأقسام" data-en="Browse categories">تصفح الأقسام</h2><p data-ar="اختر نوع العقار الذي تبحث عنه" data-en="Choose a property type">اختر نوع العقار الذي تبحث عنه</p></div></div><div class="category-row">{tiles}</div><input id="active-category" type="hidden" value="all"></section>
<section class="app-section compact"><div class="app-section-head"><div><h2 data-ar="عقارات ونماذج مختارة" data-en="Featured properties and examples">عقارات ونماذج مختارة</h2><p data-ar="الإعلانات الحقيقية من مدونة منزلي ونماذج العرض" data-en="Real blog listings and labelled sample cards">الإعلانات الحقيقية من مدونة منزلي ونماذج العرض</p></div><a class="app-text-link" href="{BASE}/properties.html" data-ar="عرض الكل ←" data-en="View all →">عرض الكل ←</a></div><p id="listing-count" class="property-place">{len(posts)} بطاقة عقارية معروضة</p><div class="property-list">{cards}</div><div class="data-note" data-ar="أي بطاقة تحمل «نموذج توضيحي» هي مثال تصميمي فقط وليست إعلانًا حقيقيًا أو عرضًا متاحًا. الإعلانات الحقيقية تأتي من مدونة منزلي." data-en="Cards marked Demo are visual examples only, not real or available offers. Real listings come from Menzely Blogger posts.">أي بطاقة تحمل «نموذج توضيحي» هي مثال تصميمي فقط وليست إعلانًا حقيقيًا أو عرضًا متاحًا. الإعلانات الحقيقية تأتي من مدونة منزلي.</div></section>
<section class="request-banner"><h2 data-ar="لم تجد العقار المناسب؟" data-en="Didn't find the right property?">لم تجد العقار المناسب؟</h2><p data-ar="أرسل نوع العقار والبلد والمنطقة والميزانية وسجل طلبك." data-en="Send the property type, country, area and budget to submit a request.">أرسل نوع العقار والبلد والمنطقة والميزانية وسجل طلبك.</p><a href="{wa}" target="_blank" rel="noopener" data-ar="أرسل طلبك عبر واتساب" data-en="Send your request on WhatsApp">أرسل طلبك عبر واتساب</a></section>
<section class="app-section compact"><div class="app-section-head"><div><h2 data-ar="اعرض عقارك" data-en="List your property">اعرض عقارك</h2><p data-ar="أرسل بيانات وصور عقارك لمراجعتها قبل النشر" data-en="Submit your property photos and details for review">أرسل بيانات وصور عقارك لمراجعتها قبل النشر</p></div></div><a class="btn-dark" href="{BASE}/add-property.html" data-ar="ابدأ إضافة عقارك" data-en="Submit property">ابدأ إضافة عقارك</a></section></main>"""
    home=page("منزلي | عقارات للبيع والإيجار في مصر وخارجها","منصة منزلي بتصميم التطبيق الأصلي، مع تصفح العقارات حسب النوع والبلد وتسجيل الدخول وإنشاء الحساب.","",body,{"@context":"https://schema.org","@type":"WebSite","name":"منزلي","url":BASE+"/","inLanguage":"ar-EG"})
    (OUT/"index.html").write_text(home,encoding="utf-8")
    urls=[BASE+"/"]+[BASE+"/"+p for p in STATIC_PAGES]+[BASE+"/properties/"+p["slug"]+".html" for p in posts if not p.get("demo")]
    xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls)+"</urlset>\n"
    (OUT/"sitemap.xml").write_text(xml,encoding="utf-8")
    (OUT/"sitemap.txt").write_text("\n".join(urls)+"\n",encoding="utf-8")
    (OUT/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+BASE+"/sitemap.xml\n",encoding="utf-8")
    print("Redesigned app-style website with",len(posts),"property cards.")
    return result


# MENZELY_SIMPLE_ACCOUNT_REFINEMENT
# Live listings only: no illustrative/sample properties are inserted into the catalogue.
def load_posts():
    try:
        live = _original_load_posts()
    except Exception as exc:
        print("Blogger feed unavailable; no live property cards can be built:", exc)
        live = []
    country_codes={"مصر":"EG","Egypt":"EG","الإمارات":"AE","الإمارات العربية المتحدة":"AE","UAE":"AE","السعودية":"SA","المملكة العربية السعودية":"SA","Saudi Arabia":"SA","قطر":"QA","Qatar":"QA"}
    for p in live:
        country=p.get("country") or "مصر"
        p["country"]=country
        p["country_code"]=country_codes.get(country,"EG")
        p["demo"]=False
    return live

def demo_properties():
    return []

APP_CSS = r"""
:root{--n:#071d3b;--g:#e5b44b;--blue:#2563eb;--paper:#f7f8fa;--muted:#718096;--line:#e7ebf0}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:#edf0f4;color:#172438;font-family:'Cairo',Tahoma,Arial,sans-serif;line-height:1.65}
a{color:inherit;text-decoration:none}button,input,select{font:inherit}img{max-width:100%;display:block}
.app-shell{position:relative;width:min(100%,560px);min-height:100vh;margin:0 auto;background:var(--paper);box-shadow:0 0 30px rgba(7,29,59,.1);padding-bottom:82px;overflow:hidden}
.app-header{position:sticky;top:0;z-index:60;background:var(--n);color:#fff;padding:11px 15px;border-bottom:2px solid var(--g)}
.app-header-row{display:flex;align-items:center;justify-content:space-between;gap:12px}
.app-brand{display:flex;align-items:center;gap:7px;color:var(--g);font-size:23px;font-weight:900;white-space:nowrap}.app-brand svg{width:38px;height:28px}
.header-tools{display:flex;align-items:center;gap:9px}
.lang-toggle{height:34px;min-width:38px;padding:0 8px;border:1px solid #ffffff40;border-radius:10px;background:#102e52;color:#fff;font-size:11px;font-weight:900;cursor:pointer}
.account-icon{width:39px;height:39px;display:grid;place-items:center;border-radius:50%;background:#fff;color:var(--n);border:2px solid var(--g)}
.account-icon svg{width:22px;height:22px}
.top-category-nav{display:flex;align-items:center;justify-content:center;gap:18px;padding:9px 12px;background:#fff;border-bottom:1px solid var(--line);white-space:nowrap;overflow:auto}
.top-category-nav a{font-size:11px;font-weight:800;color:#526174}
.top-category-nav a:hover{color:var(--n)}
.home-main{padding-bottom:16px}
.app-hero{position:relative;height:310px;background:var(--n);overflow:visible}
.app-hero>img{width:100%;height:100%;object-fit:cover}
.app-hero-shade{position:absolute;inset:0;background:linear-gradient(0deg,rgba(4,19,38,.92),rgba(4,19,38,.08) 72%)}
.hero-glass{position:absolute;right:16px;bottom:72px;background:rgba(7,29,59,.76);backdrop-filter:blur(8px);border:1px solid rgba(255,255,255,.2);border-radius:15px;padding:10px 13px;color:#fff}
.hero-glass strong{display:block;color:var(--g);font-size:19px}.hero-glass span{font-size:11px;color:#f1f5f9}
.hero-search-wrap{position:absolute;left:13px;right:13px;bottom:-29px;z-index:5}
.hero-search{display:grid;grid-template-columns:minmax(0,1fr) 88px 42px;align-items:center;gap:6px;background:#fff;border:1px solid #e6eaf0;border-radius:18px;padding:7px;box-shadow:0 8px 22px rgba(7,29,59,.15)}
.hero-search input{width:100%;min-width:0;border:0;outline:0;background:transparent;color:var(--n);font-size:12px;padding:8px}
.hero-search select{width:100%;min-width:0;height:38px;border:1px solid #e6eaf0;border-radius:11px;background:#f8fafc;color:#46566c;font-size:10px;padding:0 5px}
.hero-search button{width:40px;height:40px;border:0;border-radius:12px;background:var(--g);color:var(--n);font-size:21px;font-weight:900;cursor:pointer}
.app-section{padding:43px 14px 7px}.app-section.compact{padding-top:19px}
.app-section-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.app-section-head h2{margin:0;font-size:17px;font-weight:900;color:var(--n)}
.app-section-head p{margin:2px 0 0;color:var(--muted);font-size:10px}
.app-text-link{font-size:11px;font-weight:900;color:#2563eb}
.category-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;text-align:center}
.category-tile{display:flex;flex-direction:column;align-items:center;gap:6px;border:0;background:transparent;padding:2px 0 4px;cursor:pointer;min-width:0}
.category-circle{width:61px;height:61px;border-radius:50%;background:#fff;border:1px solid var(--line);box-shadow:0 3px 12px rgba(7,29,59,.06);display:grid;place-items:center;color:var(--n)}
.category-tile.active .category-circle{border:2px solid var(--g);background:#fffaf0}
.category-circle svg{width:27px;height:27px}.category-tile span{font-size:11px;font-weight:800;color:#526174}
.property-list,.listings{display:grid;grid-template-columns:1fr;gap:13px}
.property-card{position:relative;background:#fff;border:1px solid #edf0f4;border-radius:19px;overflow:hidden;box-shadow:0 5px 18px rgba(7,29,59,.07);display:flex;flex-direction:column;min-width:0}
.property-image{height:190px;position:relative;background:#e7ebf0;overflow:hidden}.property-image img{width:100%;height:100%;object-fit:cover}
.property-image:after{content:"";position:absolute;inset:auto 0 0;height:65px;background:linear-gradient(0deg,rgba(0,0,0,.65),transparent)}
.property-status{position:absolute;top:10px;right:10px;z-index:2;padding:5px 9px;border-radius:999px;background:rgba(7,29,59,.85);color:#fff;font-size:9px;font-weight:900}
.property-price-overlay{position:absolute;bottom:9px;left:12px;z-index:2;color:var(--g);font-size:16px;font-weight:900;text-shadow:0 2px 5px #000}
.property-body{padding:12px 14px 14px;text-align:start}.property-body h3{margin:0;color:var(--n);font-size:15px;font-weight:900;line-height:1.5}
.property-place{margin-top:4px;color:var(--muted);font-size:10px;font-weight:700}
.property-meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:9px;color:#607086;font-size:10px;font-weight:800}
.property-actions{display:flex;gap:8px;margin-top:12px}.property-actions a{flex:1;text-align:center;padding:9px 8px;border-radius:11px;font-size:10px;font-weight:900}
.property-open{background:#eef2f7;color:var(--n)}.property-contact{background:var(--g);color:var(--n)}
.property-card[hidden]{display:none!important}
.request-banner{margin:17px 14px 8px;border-radius:19px;padding:17px;background:linear-gradient(135deg,#071d3b,#0d3d66);color:#fff}
.request-banner h2{margin:0 0 5px;color:var(--g);font-size:16px}.request-banner p{margin:0 0 11px;color:#e5edf6;font-size:11px}
.request-banner a{display:inline-flex;background:var(--g);color:var(--n);font-size:11px;font-weight:900;border-radius:11px;padding:9px 13px}
.app-bottom-nav{position:fixed;bottom:0;left:50%;transform:translateX(-50%);z-index:80;width:min(100%,560px);height:70px;background:rgba(255,255,255,.98);border-top:1px solid #e8ecf1;box-shadow:0 -4px 15px rgba(7,29,59,.06);display:flex;align-items:center;justify-content:space-around;padding:6px 6px max(6px,env(safe-area-inset-bottom))}
.app-bottom-nav a{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;color:#8793a3;font-size:9px;font-weight:800}.app-bottom-nav a.current{color:var(--n)}
.app-bottom-nav svg{width:21px;height:21px}.app-bottom-nav .plus-link{flex:1.1;margin-top:-16px;color:var(--n)}
.app-bottom-nav .plus-link i{width:47px;height:47px;border-radius:50%;border:3px solid #fff;background:var(--g);box-shadow:0 4px 14px rgba(7,29,59,.17);display:grid;place-items:center;font-style:normal;font-size:25px;font-weight:500}
.app-footer{padding:14px 12px 10px;text-align:center;color:#8b97a6;font-size:10px}
.page-hero{background:linear-gradient(120deg,#071d3b,#123e68);color:white;padding:22px 17px;border-radius:0 0 20px 20px}
.page-hero h1{font-size:20px;margin:0 0 5px}.page-hero p{margin:0;color:#dce6f1;font-size:11px}
.section{padding:18px 14px}.section-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.section-head h2{font-size:17px;margin:0;color:var(--n)}.section-head p{font-size:10px;color:var(--muted);margin:3px 0 0}
.detail-layout{display:grid;grid-template-columns:1fr;gap:12px;padding:12px 14px}
.detail-main,.detail-side{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px}
.detail-gallery{display:grid;grid-template-columns:repeat(2,1fr);gap:7px}.detail-gallery img{width:100%;height:140px;object-fit:cover;border-radius:10px}
.field-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:7px;margin:13px 0}
.field{background:#f5f7fa;padding:9px;border-radius:10px;font-size:10px;color:var(--muted)}.field b{display:block;color:var(--n);font-size:11px}
.content{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px;margin:11px 14px}
.content h2,.content h3{color:var(--n);font-size:15px}.content p,.content li{color:#526174;font-size:11px;line-height:2}
.note{background:#fff8e7;border:1px solid #f2dfb6;border-radius:11px;padding:9px;color:#76551c;font-size:10px;line-height:1.8}
.search{display:grid;grid-template-columns:minmax(0,1fr) 90px 42px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:14px;padding:6px;gap:6px}
.search input{width:100%;min-width:0;border:0;outline:0;padding:8px;font-size:11px}.search select{height:36px;border:1px solid var(--line);border-radius:9px;background:#f8fafc;font-size:10px;padding:0 4px}
.search button{height:36px;border:0;border-radius:9px;background:var(--g);color:var(--n);font-size:11px;font-weight:900}
.btn,.btn-dark,.btn-outline{display:inline-flex;align-items:center;justify-content:center;border-radius:11px;padding:9px 13px;font-size:11px;font-weight:900}
.btn{background:var(--g);color:var(--n)}.btn-dark{background:var(--n);color:#fff}.btn-outline{background:#f0f3f7;color:var(--n);border:1px solid #e1e7ee}
.account-page{padding:22px 16px 35px}
.account-card{background:#fff;border:1px solid var(--line);border-radius:19px;padding:18px;box-shadow:0 6px 22px rgba(7,29,59,.06)}
.account-card h1{margin:0;color:var(--n);font-size:21px}.account-card>p{margin:5px 0 17px;color:var(--muted);font-size:11px}
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;gap:7px;padding:5px;background:#f1f4f8;border-radius:12px;margin:14px 0}
.auth-tabs button{padding:10px;border:0;border-radius:9px;font-size:11px;font-weight:900;cursor:pointer;color:#64748b;background:transparent}
.auth-tabs button.active-login{background:var(--g);color:var(--n)}.auth-tabs button.active-register{background:var(--blue);color:#fff}
.auth-form{display:grid;gap:10px}.auth-form[hidden]{display:none}
.auth-form label{font-size:10px;font-weight:900;color:#536176;display:block;margin:0 0 4px}
.auth-form input,.auth-form select{width:100%;padding:11px 12px;border:1px solid #e1e7ee;border-radius:10px;background:#fbfcfd;color:var(--n);font-size:12px;outline:none}
.auth-form input:focus,.auth-form select:focus{border-color:var(--n)}
.auth-submit{border:0;padding:12px;border-radius:10px;font-size:12px;font-weight:900;cursor:pointer;margin-top:4px}
.auth-submit.login{background:var(--g);color:var(--n)}.auth-submit.register{background:var(--blue);color:#fff}
.auth-message{display:none;margin:10px 0 0;padding:10px;border-radius:10px;font-size:10px;line-height:1.8;background:#f1f5f9;color:#334155}
.auth-message.show{display:block}.auth-message.error{background:#fff1f2;color:#9f1239}.auth-message.success{background:#ecfdf5;color:#166534}
@media(min-width:700px){body{padding:16px 0}.app-shell{border-radius:24px;min-height:calc(100vh - 32px)}.app-header{border-radius:24px 24px 0 0}.app-hero{height:350px}.app-bottom-nav{border-radius:0 0 24px 24px}}
@media(max-width:360px){.hero-search{grid-template-columns:minmax(0,1fr) 78px 38px}.hero-search button{width:36px;height:36px}.category-circle{width:55px;height:55px}.top-category-nav{gap:12px}}
"""
APP_JS = r"""
(function(){
'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
let lang='ar';try{lang=localStorage.getItem('menzely_lang')||'ar';}catch(_){}
function applyLang(next){
 lang=next==='en'?'en':'ar';
 document.documentElement.lang=lang;document.documentElement.dir=lang==='en'?'ltr':'rtl';
 try{localStorage.setItem('menzely_lang',lang);}catch(_){}
 $('[data-ar][data-en]').forEach(el=>el.textContent=el.getAttribute(lang==='en'?'data-en':'data-ar'));
 $('[data-ar-placeholder][data-en-placeholder]').forEach(el=>el.placeholder=el.getAttribute(lang==='en'?'data-en-placeholder':'data-ar-placeholder'));
 const b=$('#language-toggle');if(b)b.textContent=lang==='ar'?'EN':'عربي';
 filterListings();
}
function filterListings(){
 const q=(($('#property-search')?.value)||($('#listing-search')?.value)||'').trim().toLowerCase();
 const country=$('.country-filter')?.value||'all',cat=$('#active-category')?.value||'all';
 let count=0;
 $('.property-card').forEach(card=>{
  const text=(card.dataset.search||card.innerText).toLowerCase();
  const show=(!q||text.includes(q))&&(country==='all'||card.dataset.country===country)&&(cat==='all'||card.dataset.category===cat);
  card.hidden=!show;if(show)count++;
 });
 const result=$('#listing-count');if(result)result.textContent=lang==='en'?count+' properties':count+' عقارات';
 $('[data-category-filter]').forEach(b=>b.classList.toggle('active',cat===b.dataset.categoryFilter));
}
function showAuthMessage(message,type){
 const el=$('#auth-message');if(!el)return;
 el.textContent=message;el.className='auth-message show '+(type||'');
}
async function authApi(){
 if(window.MENZELY_FIREBASE_READY)return await window.MENZELY_FIREBASE_READY;
 await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(new Error('Firebase لم يصبح جاهزًا.')),12000);
  window.addEventListener('menzely-firebase-ready',()=>{clearTimeout(timer);resolve();},{once:true});
 });
 return await window.MENZELY_FIREBASE_READY;
}
function authError(error){
 const errors={
  'auth/email-already-in-use':'هذا البريد مسجل بالفعل.',
  'auth/invalid-email':'البريد الإلكتروني غير صحيح.',
  'auth/weak-password':'كلمة المرور يجب ألا تقل عن 6 أحرف.',
  'auth/user-not-found':'لا يوجد حساب بهذا البريد.',
  'auth/wrong-password':'كلمة المرور غير صحيحة.',
  'auth/invalid-credential':'البريد أو كلمة المرور غير صحيحين.',
  'auth/operation-not-allowed':'يجب تفعيل تسجيل الدخول بالبريد وكلمة المرور في Firebase.',
  'auth/network-request-failed':'تعذر الاتصال بالإنترنت.'
 };
 return errors[error?.code]||'تعذر إكمال العملية. حاول مرة أخرى.';
}
function switchAccountTab(mode){
 const login=mode!=='register';
 const loginForm=$('#login-form'),registerForm=$('#register-form');
 if(loginForm)loginForm.hidden=!login;if(registerForm)registerForm.hidden=login;
 $('#auth-login-tab')?.classList.toggle('active-login',login);
 $('#auth-register-tab')?.classList.toggle('active-register',!login);
 const msg=$('#auth-message');if(msg){msg.className='auth-message';msg.textContent='';}
}
async function submitAccount(event,mode){
 event.preventDefault();
 const form=event.currentTarget,button=$('button[type="submit"]',form),old=button.textContent;
 button.disabled=true;button.textContent=lang==='en'?'Please wait…':'جارٍ التنفيذ…';
 try{
  const api=await authApi();
  if(mode==='login'){
   const email=$('#login-email').value.trim(),password=$('#login-password').value;
   const user=await api.signIn(email,password);
   showAuthMessage(lang==='en'?'Signed in successfully.':'تم تسجيل الدخول بنجاح.','success');
   const name=user.displayName||user.email||'';
   const welcome=$('#account-welcome');
   if(welcome){welcome.hidden=false;welcome.textContent=(lang==='en'?'Welcome, ':'مرحبًا، ')+name;}
  }else{
   const displayName=$('#register-name').value.trim(),phone=$('#register-phone').value.trim(),email=$('#register-email').value.trim(),password=$('#register-password').value,accountType=$('#register-type').value;
   if(!displayName||!phone||!email||password.length<6)throw new Error('أكمل البيانات المطلوبة واستخدم كلمة مرور من 6 أحرف على الأقل.');
   await api.register({displayName,phone,email,password,accountType});
   showAuthMessage(lang==='en'?'Account created successfully.':'تم إنشاء الحساب بنجاح.','success');
   $('#account-welcome')?.removeAttribute('hidden');
   const welcome=$('#account-welcome');if(welcome)welcome.textContent=lang==='en'?'Your account is ready.':'تم إنشاء حسابك بنجاح.';
  }
 }catch(error){showAuthMessage(error.message&&error.code==null?error.message:authError(error),'error');}
 finally{button.disabled=false;button.textContent=old;}
}
$('#language-toggle')?.addEventListener('click',()=>applyLang(lang==='ar'?'en':'ar'));
$('.country-filter').forEach(select=>{
 try{const saved=localStorage.getItem('menzely_country');if(saved)select.value=saved;}catch(_){}
 select.addEventListener('change',()=>{
  try{localStorage.setItem('menzely_country',select.value);}catch(_){}
  $('.country-filter').forEach(other=>{other.value=select.value;});
  filterListings();
 });
});
$('#property-search')?.addEventListener('input',filterListings);
$('#listing-search')?.addEventListener('input',filterListings);
$('[data-category-filter]').forEach(button=>button.addEventListener('click',()=>{
 const target=$('#active-category');if(target)target.value=button.dataset.categoryFilter;
 filterListings();
}));
$('#auth-login-tab')?.addEventListener('click',()=>switchAccountTab('login'));
$('#auth-register-tab')?.addEventListener('click',()=>switchAccountTab('register'));
$('#login-form')?.addEventListener('submit',event=>submitAccount(event,'login'));
$('#register-form')?.addEventListener('submit',event=>submitAccount(event,'register'));
$('#reset-password')?.addEventListener('click',async()=>{
 try{
  const email=$('#login-email').value.trim();if(!email)throw new Error('اكتب البريد الإلكتروني أولًا.');
  const api=await authApi();await api.resetPassword(email);
  showAuthMessage(lang==='en'?'Password reset email sent.':'تم إرسال رابط استعادة كلمة المرور.','success');
 }catch(error){showAuthMessage(error.message&&error.code==null?error.message:authError(error),'error');}
});
if(window.MENZELY_FIREBASE_READY){
 window.MENZELY_FIREBASE_READY.then(api=>api.onAuthStateChanged(user=>{
  const welcome=$('#account-welcome');
  if(user&&welcome){welcome.hidden=false;welcome.textContent=(lang==='en'?'Signed in as ':'تم تسجيل الدخول باسم ')+(user.displayName||user.email||'');}
 })).catch(()=>{});
}
applyLang(lang);filterListings();
})();
"""

def _page_app_shell(title,description,path,body,jsonld=None,robots="index,follow"):
    canonical=BASE+("/"+path if path else "/")
    schema='<script type="application/ld+json">'+json.dumps(jsonld,ensure_ascii=False).replace("</","<\\/")+'</script>' if jsonld else ""
    return f"""<!doctype html><html lang="ar-EG" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}"><meta name="robots" content="{robots}">
<link rel="canonical" href="{esc(canonical)}"><meta name="theme-color" content="{NAVY}"><link rel="icon" href="{BASE}/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<style>{CSS}{APP_CSS}</style>{schema}</head><body><div class="app-shell">
<header class="app-header"><div class="app-header-row">
<a class="app-brand" href="{BASE}/"><svg viewBox="0 0 100 36" fill="none" aria-hidden="true"><path d="M12 30 50 6 88 30" stroke="#E5B44B" stroke-width="4.5" stroke-linecap="round"/><path d="M26 27 50 12 74 27" stroke="#fff" stroke-width="2.5"/><rect x="65" y="9" width="5" height="9" rx="1" fill="#E5B44B"/></svg><span>منزلي</span></a>
<div class="header-tools"><button id="language-toggle" class="lang-toggle" type="button" aria-label="Change language">EN</button><a class="account-icon" href="{BASE}/account.html" aria-label="حسابي"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></a></div>
</div></header>
<nav class="top-category-nav"><a href="{BASE}/" data-ar="الرئيسية" data-en="Home">الرئيسية</a><a href="{BASE}/properties.html" data-ar="العقارات" data-en="Properties">العقارات</a><a href="{BASE}/add-property.html" data-ar="اعرض عقارك" data-en="List property">اعرض عقارك</a></nav>
{body}
<div class="app-footer">© {datetime.now().year} منزلي · <a href="{BASE}/privacy.html" data-ar="الخصوصية" data-en="Privacy">الخصوصية</a> · <a href="{BASE}/contact.html" data-ar="تواصل معنا" data-en="Contact">تواصل معنا</a></div>
<nav class="app-bottom-nav"><a class="current" href="{BASE}/"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 10.8 12 3l9 7.8V21h-6v-6H9v6H3z"/></svg><span data-ar="الرئيسية" data-en="Home">الرئيسية</span></a>
<a href="{BASE}/properties.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg><span data-ar="العقارات" data-en="Properties">العقارات</span></a>
<a class="plus-link" href="{BASE}/add-property.html"><i>＋</i><span data-ar="اعرض عقارك" data-en="List property">اعرض عقارك</span></a>
<a href="{BASE}/account.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg><span data-ar="حسابي" data-en="Account">حسابي</span></a></nav>
</div>
<script type="module" src="{BASE}/firebase-client.js"></script><script>{APP_JS}</script></body></html>"""

def page(title,description,path,body,jsonld=None,robots="index,follow"):
    return _page_app_shell(title,description,path,body,jsonld,robots)

def property_card(post):
    href=BASE+"/properties/"+urllib.parse.quote(post["slug"])+".html"
    image=f'<img loading="lazy" decoding="async" src="{esc(post["images"][0])}" alt="{esc(post["title"])}">' if post.get("images") else '<div class="property-placeholder">صورة العقار غير متاحة</div>'
    category_en={"فلل":"Villas","أراضي":"Land","شقق":"Apartments","محلات":"Shops"}.get(post.get("category",""),"Property")
    contact=post.get("contact","")
    phone=re.sub(r"\D","",contact)
    if phone.startswith("0"):phone="20"+phone[1:]
    contact_url="https://wa.me/"+phone if phone else WHATSAPP+"?text="+urllib.parse.quote("أرغب في الاستفسار عن: "+post["title"])
    price=post.get("price") or "السعر عند التواصل"
    return f"""<article class="property-card" data-country="{esc(post.get('country_code','EG'))}" data-category="{esc(post.get('category',''))}" data-search="{esc(' '.join([post.get('title',''),post.get('location',''),post.get('country','مصر'),post.get('category','')]))}">
<div class="property-image">{image}<span class="property-status" data-ar="إعلان عقاري" data-en="Property listing">إعلان عقاري</span><span class="property-price-overlay">{esc(price)}</span></div>
<div class="property-body"><h3><a href="{href}">{esc(post["title"])}</a></h3><div class="property-place">{esc(post.get("location",""))}</div>
<div class="property-meta"><span>{esc(post.get("area",""))}</span>{('<span>'+esc(post.get('rooms',''))+' غرف</span>') if post.get('rooms') else ''}{('<span>'+esc(post.get('baths',''))+' حمامات</span>') if post.get('baths') else ''}<span data-ar="{esc(post.get('category',''))}" data-en="{esc(category_en)}">{esc(post.get('category',''))}</span></div>
<div class="property-actions"><a class="property-open" href="{href}" data-ar="التفاصيل" data-en="Details">التفاصيل</a><a class="property-contact" href="{contact_url}" target="_blank" rel="noopener" data-ar="تواصل" data-en="Contact">تواصل</a></div></div></article>"""

def listing_page(posts):
    country_options='<option value="all" data-ar="كل الدول" data-en="All countries">كل الدول</option><option value="EG" data-ar="مصر" data-en="Egypt">مصر</option><option value="AE" data-ar="الإمارات" data-en="UAE">الإمارات</option><option value="SA" data-ar="السعودية" data-en="Saudi Arabia">السعودية</option><option value="QA" data-ar="قطر" data-en="Qatar">قطر</option>'
    body=f"""<section class="page-hero"><h1 data-ar="العقارات" data-en="Properties">العقارات</h1><p data-ar="اعثر على العقار المناسب حسب الموقع والنوع." data-en="Find a property by location and type.">اعثر على العقار المناسب حسب الموقع والنوع.</p></section>
<section class="section"><div class="search" style="margin-bottom:15px"><input id="listing-search" type="search" placeholder="ابحث بالمنطقة أو نوع العقار" data-ar-placeholder="ابحث بالمنطقة أو نوع العقار" data-en-placeholder="Search location or property type"><select class="country-filter" aria-label="Choose country">{country_options}</select><button type="button" onclick="filterListings()">⌕</button></div>
<p id="listing-count" class="property-place">{len(posts)} عقارات</p><div class="listings" id="listing-grid">{''.join(property_card(p) for p in posts) if posts else '<div class="site-empty">لا توجد إعلانات منشورة حاليًا.</div>'}</div></section>"""
    return page("العقارات | منزلي","تصفح إعلانات العقارات المنشورة على منزلي.","properties.html",body,{"@context":"https://schema.org","@type":"CollectionPage","name":"العقارات على منزلي","url":BASE+"/properties.html"})

def property_page(post):
    path="properties/"+post["slug"]+".html"
    description=" ".join(x for x in [post.get("title",""),post.get("category",""),post.get("location",""),post.get("price",""),post.get("area","")] if x)[:155]
    images="".join(f'<img loading="lazy" src="{esc(u)}" alt="{esc(post["title"])}">' for u in post.get("images",[])[:6])
    fields=[("نوع العقار",post.get("type","")),("الموقع",post.get("location","")),("السعر",post.get("price","")),("المساحة",post.get("area","")),("الغرف",post.get("rooms","")),("الحمامات",post.get("baths",""))]
    field_html="".join(f'<div class="field"><b>{esc(k)}</b>{esc(v)}</div>' for k,v in fields if v)
    phone=re.sub(r"\D","",post.get("contact",""))
    if phone.startswith("0"):phone="20"+phone[1:]
    contact_url="https://wa.me/"+phone if phone else WHATSAPP+"?text="+urllib.parse.quote("أرغب في الاستفسار عن: "+post["title"])
    map_html=f'<p><a class="btn-outline" href="{esc(post["maps"])}" target="_blank" rel="noopener">عرض الموقع على الخريطة</a></p>' if post.get("maps","").startswith("https://") else ""
    body=f"""<section class="page-hero"><h1>{esc(post["title"])}</h1><p>{esc(post.get("category",""))} · {esc(post.get("location",""))}</p></section>
<section class="detail-layout"><article class="detail-main"><div class="detail-gallery">{images}</div><div class="field-grid">{field_html}</div><h2>تفاصيل العقار</h2><p>{esc(post.get("description",""))}</p>{map_html}</article>
<aside class="detail-side"><h2>{esc(post["title"])}</h2><p class="property-price">{esc(post.get("price","السعر عند التواصل"))}</p><a class="btn" href="{contact_url}" target="_blank" rel="noopener">تواصل للاستفسار عن العقار</a></aside></section>"""
    return page(post["title"]+" | منزلي",description,path,body,{"@context":"https://schema.org","@type":"WebPage","name":post["title"]})

def build():
    result=_original_build()
    posts=load_posts()
    country_options='<option value="all" data-ar="كل الدول" data-en="All countries">كل الدول</option><option value="EG" data-ar="مصر" data-en="Egypt">مصر</option><option value="AE" data-ar="الإمارات" data-en="UAE">الإمارات</option><option value="SA" data-ar="السعودية" data-en="Saudi Arabia">السعودية</option><option value="QA" data-ar="قطر" data-en="Qatar">قطر</option>'
    icons=['<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3 2 12h3v9h6v-6h2v6h6v-9z"/></svg>','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 9 9-6 9 6v12H3zM8 21v-8h8v8"/></svg>','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h3M8 11h3M8 15h3"/></svg>','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9 5 4h14l2 5M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M5 12v8h14v-8"/></svg>']
    cats=[("فلل","Villas"),("أراضي","Land"),("شقق","Apartments"),("محلات","Shops")]
    tiles="".join(f'<button class="category-tile" type="button" data-category-filter="{c}"><span class="category-circle">{icons[i]}</span><span data-ar="{c}" data-en="{e}">{c}</span></button>' for i,(c,e) in enumerate(cats))
    cards="".join(property_card(p) for p in posts)
    hero="https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=88"
    request_url=WHATSAPP+"?text="+urllib.parse.quote("السلام عليكم، أبحث عن عقار. النوع:\\nالدولة:\\nالمنطقة:\\nالميزانية:\\nشراء أم إيجار؟")
    body=f"""<main class="home-main">
<section class="app-hero"><img src="{hero}" alt="عقار سكني" onerror="this.style.display='none'"><div class="app-hero-shade"></div>
<div class="hero-glass"><strong data-ar="منزلي" data-en="Menzely">منزلي</strong><span data-ar="بيتك القادم يبدأ من هنا" data-en="Your next home starts here">بيتك القادم يبدأ من هنا</span></div>
<div class="hero-search-wrap"><div class="hero-search"><input id="property-search" type="search" placeholder="ابحث عن منطقة أو نوع عقار" data-ar-placeholder="ابحث عن منطقة أو نوع عقار" data-en-placeholder="Search area or property type"><select class="country-filter" aria-label="اختر الدولة">{country_options}</select><button type="button" onclick="filterListings()" aria-label="بحث">⌕</button></div></div></section>
<section class="app-section"><div class="app-section-head"><div><h2 data-ar="تصفح الأقسام" data-en="Browse categories">تصفح الأقسام</h2><p data-ar="اختر نوع العقار الذي تبحث عنه" data-en="Choose the property type you need">اختر نوع العقار الذي تبحث عنه</p></div></div><div class="category-row">{tiles}</div><input id="active-category" type="hidden" value="all"></section>
<section class="app-section compact"><div class="app-section-head"><div><h2 data-ar="أحدث العقارات" data-en="Latest properties">أحدث العقارات</h2><p data-ar="الإعلانات المنشورة على منزلي" data-en="Listings published on Menzely">الإعلانات المنشورة على منزلي</p></div><a class="app-text-link" href="{BASE}/properties.html" data-ar="عرض الكل ←" data-en="View all →">عرض الكل ←</a></div>
<p id="listing-count" class="property-place">{len(posts)} عقارات</p><div class="property-list">{cards if cards else '<div class="site-empty">لا توجد إعلانات منشورة حاليًا. يمكنك إضافة عقارك ليظهر هنا.</div>'}</div></section>
<section class="request-banner"><h2 data-ar="تبحث عن عقار بمواصفات معينة؟" data-en="Looking for a specific property?">تبحث عن عقار بمواصفات معينة؟</h2><p data-ar="أرسل طلبك وسنساعدك في البحث عن العقار المناسب." data-en="Send your request and we will help you look for a suitable property.">أرسل طلبك وسنساعدك في البحث عن العقار المناسب.</p><a href="{request_url}" target="_blank" rel="noopener" data-ar="أرسل طلبك عبر واتساب" data-en="Send request on WhatsApp">أرسل طلبك عبر واتساب</a></section></main>"""
    home=page("منزلي | عقارات للبيع والإيجار","تصفح إعلانات العقارات المنشورة على منزلي وابحث حسب الموقع والنوع.","",body,{"@context":"https://schema.org","@type":"WebSite","name":"منزلي","url":BASE+"/","inLanguage":"ar-EG"})
    (OUT/"index.html").write_text(home,encoding="utf-8")
    (OUT/"properties.html").write_text(listing_page(posts),encoding="utf-8")
    account_body=f"""<main class="account-page"><section class="account-card"><h1 data-ar="حسابك في منزلي" data-en="Your Menzely account">حسابك في منزلي</h1><p data-ar="سجّل الدخول أو أنشئ حسابًا جديدًا للمتابعة." data-en="Log in or create an account to continue.">سجّل الدخول أو أنشئ حسابًا جديدًا للمتابعة.</p>
<div id="account-welcome" class="auth-message success" hidden></div>
<div class="auth-tabs"><button id="auth-login-tab" class="active-login" type="button" data-ar="تسجيل الدخول" data-en="Log in">تسجيل الدخول</button><button id="auth-register-tab" type="button" data-ar="إنشاء حساب" data-en="Create account">إنشاء حساب</button></div>
<form id="login-form" class="auth-form"><div><label for="login-email" data-ar="البريد الإلكتروني" data-en="Email">البريد الإلكتروني</label><input id="login-email" type="email" required autocomplete="email"></div><div><label for="login-password" data-ar="كلمة المرور" data-en="Password">كلمة المرور</label><input id="login-password" type="password" required minlength="6" autocomplete="current-password"></div><button class="auth-submit login" type="submit" data-ar="تسجيل الدخول" data-en="Log in">تسجيل الدخول</button><button id="reset-password" type="button" style="border:0;background:transparent;color:#2563eb;font-size:10px;font-weight:800" data-ar="نسيت كلمة المرور؟" data-en="Forgot password?">نسيت كلمة المرور؟</button></form>
<form id="register-form" class="auth-form" hidden><div><label for="register-name" data-ar="الاسم بالكامل" data-en="Full name">الاسم بالكامل</label><input id="register-name" required autocomplete="name"></div><div><label for="register-phone" data-ar="رقم الهاتف" data-en="Phone number">رقم الهاتف</label><input id="register-phone" required autocomplete="tel" inputmode="tel"></div><div><label for="register-email" data-ar="البريد الإلكتروني" data-en="Email">البريد الإلكتروني</label><input id="register-email" type="email" required autocomplete="email"></div><div><label for="register-type" data-ar="نوع الحساب" data-en="Account type">نوع الحساب</label><select id="register-type"><option value="buyer" data-ar="باحث عن عقار" data-en="Property seeker">باحث عن عقار</option><option value="owner" data-ar="مالك عقار" data-en="Property owner">مالك عقار</option><option value="broker" data-ar="وسيط عقاري" data-en="Real estate broker">وسيط عقاري</option></select></div><div><label for="register-password" data-ar="كلمة المرور (6 أحرف على الأقل)" data-en="Password (6+ characters)">كلمة المرور (6 أحرف على الأقل)</label><input id="register-password" type="password" required minlength="6" autocomplete="new-password"></div><button class="auth-submit register" type="submit" data-ar="إنشاء حساب جديد" data-en="Create account">إنشاء حساب جديد</button></form><div id="auth-message" class="auth-message" role="status" aria-live="polite"></div></section></main>"""
    account_page=page("حسابي | تسجيل الدخول وإنشاء حساب - منزلي","سجّل الدخول أو أنشئ حسابًا على منصة منزلي العقارية.","account.html",account_body,{"@context":"https://schema.org","@type":"WebPage","name":"حسابي في منزلي"},"noindex,follow")
    (OUT/"account.html").write_text(account_page,encoding="utf-8")
    urls=[BASE+"/"]+[BASE+"/"+p for p in STATIC_PAGES]+[BASE+"/account.html"]+[BASE+"/properties/"+p["slug"]+".html" for p in posts]
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls)+"</urlset>\n"
    (OUT/"sitemap.xml").write_text(sitemap,encoding="utf-8")
    (OUT/"sitemap.txt").write_text("\n".join(urls)+"\n",encoding="utf-8")
    (OUT/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+BASE+"/sitemap.xml\n",encoding="utf-8")
    print("Built simplified Menzely site with live Blogger listings only:",len(posts))
    return result


# MENZELY_REPAIR_2026_12_11_R2
# Keep the existing app's navigation model and restore the property gallery.
_previous_app_build = build

def _starter_properties():
    rows = [
      ("villa-zayed-card","فيلا في الشيخ زايد","Villa in Sheikh Zayed","فلل","فيلا","مصر","EG","الشيخ زايد - الجيزة","400 م²","5 غرف","3 حمامات","https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1000&q=85"),
      ("apt-new-cairo-card","شقة في القاهرة الجديدة","Apartment in New Cairo","شقق","شقة","مصر","EG","القاهرة الجديدة - القاهرة","175 م²","3 غرف","2 حمام","https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=1000&q=85"),
      ("land-october-card","أرض سكنية في 6 أكتوبر","Residential land in 6th of October","أراضي","أرض سكنية","مصر","EG","مدينة 6 أكتوبر - الجيزة","600 م²","","","https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1000&q=85"),
      ("shop-nasr-card","محل تجاري في مدينة نصر","Retail shop in Nasr City","محلات","محل تجاري","مصر","EG","مدينة نصر - القاهرة","95 م²","","1 حمام","https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1000&q=85"),
      ("chalet-north-card","شاليه على الساحل الشمالي","North Coast chalet","شقق","شاليه","مصر","EG","الساحل الشمالي - مطروح","120 م²","2 غرف","2 حمام","https://images.unsplash.com/photo-1600607687920-4e2a09cf159d?auto=format&fit=crop&w=1000&q=85"),
      ("apt-dubai-card","شقة في دبي مارينا","Dubai Marina apartment","شقق","شقة","الإمارات","AE","دبي مارينا - دبي","115 م²","2 غرف","2 حمام","https://images.unsplash.com/photo-1600607687644-c7171b42498f?auto=format&fit=crop&w=1000&q=85"),
      ("villa-riyadh-card","فيلا في الرياض","Villa in Riyadh","فلل","فيلا","السعودية","SA","حي النرجس - الرياض","300 م²","4 غرف","4 حمامات","https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1000&q=85"),
      ("land-doha-card","أرض في الدوحة","Land in Doha","أراضي","أرض","قطر","QA","الوكرة - قطر","500 م²","","","https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1000&q=85"),
      ("apt-alex-card","شقة في الإسكندرية","Apartment in Alexandria","شقق","شقة","مصر","EG","سموحة - الإسكندرية","145 م²","3 غرف","2 حمام","https://images.unsplash.com/photo-1600566753086-00f18fb6b3ea?auto=format&fit=crop&w=1000&q=85"),
      ("villa-doha-card","فيلا في الدوحة","Villa in Doha","فلل","فيلا","قطر","QA","اللؤلؤة - الدوحة","340 م²","5 غرف","4 حمامات","https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1000&q=85")
    ]
    result=[]
    for ident,title,title_en,category,typ,country,country_code,location,area,rooms,baths,image in rows:
        result.append({
          "id":ident,"slug":ident,"title":title,"title_en":title_en,
          "category":category,"type":typ,"country":country,"country_code":country_code,
          "location":location,"price":"السعر عند التواصل","area":area,
          "rooms":rooms,"baths":baths,"status":"استفسر عن التوفر",
          "status_en":"Check availability",
          "description":"للحصول على السعر والتفاصيل الحالية، تواصل مع فريق منزلي للتأكد من بيانات العقار وتوفره.",
          "images":[image],"contact":"","maps":"","source":"","published":"",
          "starter_card":True
        })
    return result

def load_posts():
    try:
        live=_original_load_posts()
    except Exception as exc:
        print("Blogger feed unavailable:",exc)
        live=[]
    for p in live:
        p.setdefault("country","مصر")
        p.setdefault("country_code","EG")
        p["starter_card"]=False
    existing={str(p.get("title","")).strip().lower() for p in live}
    extras=[p for p in _starter_properties() if p["title"].strip().lower() not in existing]
    # Restore the 10 cards requested, without marking them as verified live offers.
    return live+extras

APP_CSS = r"""
:root{--n:#071d3b;--g:#e5b44b;--blue:#2563eb;--paper:#f7f8fa;--muted:#718096;--line:#e7ebf0}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:#edf0f4;color:#172438;font-family:'Cairo',Tahoma,Arial,sans-serif;line-height:1.65}
a{color:inherit;text-decoration:none}button,input,select{font:inherit}img{max-width:100%;display:block}
.app-shell{position:relative;width:min(100%,560px);min-height:100vh;margin:0 auto;background:var(--paper);box-shadow:0 0 30px rgba(7,29,59,.1);padding-bottom:84px;overflow:hidden}
.app-header{position:sticky;top:0;z-index:60;background:var(--n);color:#fff;padding:11px 15px;border-bottom:2px solid var(--g)}
.app-header-row{display:flex;align-items:center;justify-content:space-between;gap:12px}
.app-brand{display:flex;align-items:center;gap:7px;color:var(--g);font-size:23px;font-weight:900;white-space:nowrap}.app-brand svg{width:38px;height:28px}
.header-tools{display:flex;align-items:center;gap:9px}
.lang-toggle{height:34px;min-width:38px;padding:0 8px;border:1px solid #ffffff40;border-radius:10px;background:#102e52;color:#fff;font-size:11px;font-weight:900;cursor:pointer}
.account-icon{width:39px;height:39px;display:grid;place-items:center;border-radius:50%;background:#fff;color:var(--n);border:2px solid var(--g)}
.account-icon svg{width:22px;height:22px}
.top-category-nav{display:flex;align-items:center;justify-content:center;gap:18px;padding:9px 12px;background:#fff;border-bottom:1px solid var(--line);white-space:nowrap;overflow:auto}
.top-category-nav a{font-size:11px;font-weight:800;color:#526174}.top-category-nav a:hover{color:var(--n)}
.home-main{padding-bottom:16px}.app-hero{position:relative;height:315px;background:var(--n);overflow:visible}
.app-hero>img{width:100%;height:100%;object-fit:cover}.app-hero-shade{position:absolute;inset:0;background:linear-gradient(0deg,rgba(4,19,38,.92),rgba(4,19,38,.08) 72%)}
.hero-glass{position:absolute;right:16px;bottom:72px;background:rgba(7,29,59,.76);backdrop-filter:blur(8px);border:1px solid rgba(255,255,255,.2);border-radius:15px;padding:10px 13px;color:#fff}
.hero-glass strong{display:block;color:var(--g);font-size:19px}.hero-glass span{font-size:11px;color:#f1f5f9}
.hero-search-wrap{position:absolute;left:13px;right:13px;bottom:-29px;z-index:5}
.hero-search{display:grid;grid-template-columns:minmax(0,1fr) 88px 42px;align-items:center;gap:6px;background:#fff;border:1px solid #e6eaf0;border-radius:18px;padding:7px;box-shadow:0 8px 22px rgba(7,29,59,.15)}
.hero-search input{width:100%;min-width:0;border:0;outline:0;background:transparent;color:var(--n);font-size:12px;padding:8px}
.hero-search select{width:100%;min-width:0;height:38px;border:1px solid #e6eaf0;border-radius:11px;background:#f8fafc;color:#46566c;font-size:10px;padding:0 5px}
.hero-search button{width:40px;height:40px;border:0;border-radius:12px;background:var(--g);color:var(--n);font-size:21px;font-weight:900;cursor:pointer}
.app-section{padding:43px 14px 7px}.app-section.compact{padding-top:19px}
.app-section-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.app-section-head h2{margin:0;font-size:17px;font-weight:900;color:var(--n)}.app-section-head p{margin:2px 0 0;color:var(--muted);font-size:10px}
.app-text-link{font-size:11px;font-weight:900;color:#2563eb}
.category-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;text-align:center}
.category-tile{display:flex;flex-direction:column;align-items:center;gap:6px;border:0;background:transparent;padding:2px 0 4px;cursor:pointer;min-width:0}
.category-circle{width:61px;height:61px;border-radius:50%;background:#fff;border:1px solid var(--line);box-shadow:0 3px 12px rgba(7,29,59,.06);display:grid;place-items:center;color:var(--n)}
.category-tile.active .category-circle{border:2px solid var(--g);background:#fffaf0}.category-circle svg{width:27px;height:27px}
.category-tile span{font-size:11px;font-weight:800;color:#526174}
.property-list,.listings{display:grid;grid-template-columns:1fr;gap:13px}
.property-card{position:relative;background:#fff;border:1px solid #edf0f4;border-radius:19px;overflow:hidden;box-shadow:0 5px 18px rgba(7,29,59,.07);display:flex;flex-direction:column;min-width:0}
.property-image{height:190px;position:relative;background:#e7ebf0;overflow:hidden}.property-image img{width:100%;height:100%;object-fit:cover}
.property-image:after{content:"";position:absolute;inset:auto 0 0;height:65px;background:linear-gradient(0deg,rgba(0,0,0,.65),transparent)}
.property-status{position:absolute;top:10px;right:10px;z-index:2;padding:5px 9px;border-radius:999px;background:rgba(7,29,59,.85);color:#fff;font-size:9px;font-weight:900}
.property-price-overlay{position:absolute;bottom:9px;left:12px;z-index:2;color:var(--g);font-size:16px;font-weight:900;text-shadow:0 2px 5px #000}
.property-favorite{position:absolute;top:10px;left:10px;z-index:3;width:36px;height:36px;border:0;border-radius:50%;background:rgba(0,0,0,.42);color:#fff;display:grid;place-items:center;cursor:pointer;backdrop-filter:blur(4px)}
.property-favorite svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2}
.property-favorite.is-favorite{color:#e63946;background:#fff}.property-favorite.is-favorite svg{fill:currentColor}
.property-body{padding:12px 14px 14px;text-align:start}.property-body h3{margin:0;color:var(--n);font-size:15px;font-weight:900;line-height:1.5}
.property-place{margin-top:4px;color:var(--muted);font-size:10px;font-weight:700}
.property-meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:9px;color:#607086;font-size:10px;font-weight:800}
.property-actions{display:flex;gap:8px;margin-top:12px}.property-actions a{flex:1;text-align:center;padding:9px 8px;border-radius:11px;font-size:10px;font-weight:900}
.property-open{background:#eef2f7;color:var(--n)}.property-contact{background:var(--g);color:var(--n)}
.property-card[hidden]{display:none!important}
.request-banner{margin:17px 14px 8px;border-radius:19px;padding:17px;background:linear-gradient(135deg,#071d3b,#0d3d66);color:#fff}
.request-banner h2{margin:0 0 5px;color:var(--g);font-size:16px}.request-banner p{margin:0 0 11px;color:#e5edf6;font-size:11px}
.request-banner a{display:inline-flex;background:var(--g);color:var(--n);font-size:11px;font-weight:900;border-radius:11px;padding:9px 13px}
.app-bottom-nav{position:fixed;bottom:0;left:50%;transform:translateX(-50%);z-index:80;width:min(100%,560px);height:76px;background:rgba(255,255,255,.98);border-top:1px solid #e8ecf1;box-shadow:0 -4px 15px rgba(7,29,59,.06);display:flex;align-items:flex-end;justify-content:space-around;padding:6px 5px max(6px,env(safe-area-inset-bottom))}
.app-bottom-nav a{width:19%;display:flex;flex-direction:column;align-items:center;justify-content:end;gap:3px;padding:4px 0;color:#8793a3;font-size:9px;font-weight:800;white-space:nowrap}
.app-bottom-nav a.current{color:var(--n)}.app-bottom-nav svg{width:22px;height:22px}
.app-bottom-nav .plus-link{width:22%;margin-top:-26px;color:var(--n)}
.app-bottom-nav .plus-link i{width:55px;height:55px;border-radius:50%;border:4px solid #fff;background:var(--g);box-shadow:0 4px 14px rgba(7,29,59,.17);display:grid;place-items:center;font-style:normal;font-size:27px;font-weight:500}
.app-footer{padding:14px 12px 10px;text-align:center;color:#8b97a6;font-size:10px}
.page-hero{background:linear-gradient(120deg,#071d3b,#123e68);color:white;padding:22px 17px;border-radius:0 0 20px 20px}
.page-hero h1{font-size:20px;margin:0 0 5px}.page-hero p{margin:0;color:#dce6f1;font-size:11px}
.section{padding:18px 14px}.section-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.section-head h2{font-size:17px;margin:0;color:var(--n)}.section-head p{font-size:10px;color:var(--muted);margin:3px 0 0}
.detail-layout{display:grid;grid-template-columns:1fr;gap:12px;padding:12px 14px}
.detail-main,.detail-side{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px}
.detail-gallery{display:grid;grid-template-columns:repeat(2,1fr);gap:7px}.detail-gallery img{width:100%;height:140px;object-fit:cover;border-radius:10px}
.field-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:7px;margin:13px 0}
.field{background:#f5f7fa;padding:9px;border-radius:10px;font-size:10px;color:var(--muted)}.field b{display:block;color:var(--n);font-size:11px}
.content{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px;margin:11px 14px}
.content h2,.content h3{color:var(--n);font-size:15px}.content p,.content li{color:#526174;font-size:11px;line-height:2}
.note{background:#fff8e7;border:1px solid #f2dfb6;border-radius:11px;padding:9px;color:#76551c;font-size:10px;line-height:1.8}
.search{display:grid;grid-template-columns:minmax(0,1fr) 90px 42px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:14px;padding:6px;gap:6px}
.search input{width:100%;min-width:0;border:0;outline:0;padding:8px;font-size:11px}.search select{height:36px;border:1px solid var(--line);border-radius:9px;background:#f8fafc;font-size:10px;padding:0 4px}
.search button{height:36px;border:0;border-radius:9px;background:var(--g);color:var(--n);font-size:11px;font-weight:900}
.btn,.btn-dark,.btn-outline{display:inline-flex;align-items:center;justify-content:center;border-radius:11px;padding:9px 13px;font-size:11px;font-weight:900}
.btn{background:var(--g);color:var(--n)}.btn-dark{background:var(--n);color:#fff}.btn-outline{background:#f0f3f7;color:var(--n);border:1px solid #e1e7ee}
.account-page{padding:22px 16px 35px}.account-card{background:#fff;border:1px solid var(--line);border-radius:19px;padding:18px;box-shadow:0 6px 22px rgba(7,29,59,.06)}
.account-card h1{margin:0;color:var(--n);font-size:21px}.account-card>p{margin:5px 0 17px;color:var(--muted);font-size:11px}
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;gap:7px;padding:5px;background:#f1f4f8;border-radius:12px;margin:14px 0}
.auth-tabs button{padding:10px;border:0;border-radius:9px;font-size:11px;font-weight:900;cursor:pointer;color:#64748b;background:transparent}
.auth-tabs button.active-login{background:var(--g);color:var(--n)}.auth-tabs button.active-register{background:var(--blue);color:#fff}
.auth-form{display:grid;gap:10px}.auth-form[hidden]{display:none!important}
.auth-form label{font-size:10px;font-weight:900;color:#536176;display:block;margin:0 0 4px}
.auth-form input,.auth-form select{width:100%;padding:11px 12px;border:1px solid #e1e7ee;border-radius:10px;background:#fbfcfd;color:var(--n);font-size:12px;outline:none}
.auth-submit{border:0;padding:12px;border-radius:10px;font-size:12px;font-weight:900;cursor:pointer;margin-top:4px}
.auth-submit.login{background:var(--g);color:var(--n)}.auth-submit.register{background:var(--blue);color:#fff}
.auth-message{display:none;margin:10px 0 0;padding:10px;border-radius:10px;font-size:10px;line-height:1.8;background:#f1f5f9;color:#334155}
.auth-message.show{display:block}.auth-message.error{background:#fff1f2;color:#9f1239}.auth-message.success{background:#ecfdf5;color:#166534}
.site-empty{background:#fff;border:1px dashed #cbd5e1;border-radius:15px;padding:24px;text-align:center;color:#66758a;font-size:12px}
@media(min-width:700px){body{padding:16px 0}.app-shell{border-radius:24px;min-height:calc(100vh - 32px)}.app-header{border-radius:24px 24px 0 0}.app-hero{height:350px}.app-bottom-nav{border-radius:0 0 24px 24px}}
@media(max-width:360px){.hero-search{grid-template-columns:minmax(0,1fr) 78px 38px}.hero-search button{width:36px;height:36px}.category-circle{width:55px;height:55px}.top-category-nav{gap:12px}}
"""
APP_JS = r"""
(function(){
'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
const FAV_KEY='menzely_web_favorites_v1';
let lang='ar';try{lang=localStorage.getItem('menzely_lang')||'ar';}catch(_){}
function readFavorites(){try{const data=JSON.parse(localStorage.getItem(FAV_KEY)||'[]');return Array.isArray(data)?data.map(String):[];}catch(_){return[];}}
function writeFavorites(ids){try{localStorage.setItem(FAV_KEY,JSON.stringify(ids));}catch(_){}}
function syncFavoriteButtons(){
 const ids=readFavorites();
 $('[data-favorite]').forEach(button=>{
  const card=button.closest('[data-property-id]');
  const active=!!card&&ids.includes(card.dataset.propertyId);
  button.classList.toggle('is-favorite',active);
  button.setAttribute('aria-pressed',active?'true':'false');
  button.setAttribute('aria-label',active?(lang==='en'?'Remove from favorites':'إزالة من المفضلة'):(lang==='en'?'Add to favorites':'أضف إلى المفضلة'));
 });
 const badge=$('#favorite-count');if(badge)badge.textContent=String(ids.length);
}
function applyLang(next){
 lang=next==='en'?'en':'ar';
 document.documentElement.lang=lang;document.documentElement.dir=lang==='en'?'ltr':'rtl';
 try{localStorage.setItem('menzely_lang',lang);}catch(_){}
 $('[data-ar][data-en]').forEach(el=>el.textContent=el.getAttribute(lang==='en'?'data-en':'data-ar'));
 $('[data-ar-placeholder][data-en-placeholder]').forEach(el=>el.placeholder=el.getAttribute(lang==='en'?'data-en-placeholder':'data-ar-placeholder'));
 const btn=$('#language-toggle');if(btn)btn.textContent=lang==='ar'?'EN':'عربي';
 filterListings();syncFavoriteButtons();
}
function filterListings(){
 const q=(($('#property-search')?.value)||($('#listing-search')?.value)||'').trim().toLowerCase();
 const country=$('.country-filter')?.value||'all',cat=$('#active-category')?.value||'all';
 const favoriteOnly=document.body.dataset.page==='favorites',favorites=readFavorites();
 let count=0;
 $('.property-card').forEach(card=>{
  const txt=(card.dataset.search||card.innerText).toLowerCase();
  const match=(!q||txt.includes(q))&&(country==='all'||card.dataset.country===country)&&(cat==='all'||card.dataset.category===cat)&&(!favoriteOnly||favorites.includes(card.dataset.propertyId));
  card.hidden=!match;if(match)count++;
 });
 const countEl=$('#listing-count');if(countEl)countEl.textContent=lang==='en'?count+' properties':count+' عقارات';
 const empty=$('#favorites-empty');if(empty)empty.hidden=count!==0;
 $('[data-category-filter]').forEach(button=>button.classList.toggle('active',cat===button.dataset.categoryFilter));
 syncFavoriteButtons();
}
function toggleFavorite(button,event){
 if(event){event.preventDefault();event.stopPropagation();}
 const card=button.closest('[data-property-id]');if(!card)return;
 const id=card.dataset.propertyId,ids=readFavorites(),index=ids.indexOf(id);
 if(index<0)ids.push(id);else ids.splice(index,1);
 writeFavorites(ids);syncFavoriteButtons();
 if(document.body.dataset.page==='favorites')filterListings();
}
async function getFirebaseApi(){
 for(let i=0;i<80;i++){
  if(window.MENZELY_FIREBASE_READY)return await window.MENZELY_FIREBASE_READY;
  if(window.MENZELY_FIREBASE_ERROR)throw new Error('تعذر تحميل خدمة الحسابات. تحقق من الاتصال.');
  await new Promise(resolve=>setTimeout(resolve,250));
 }
 throw new Error(lang==='en'?'Account service did not load.':'خدمة الحساب لم تكتمل. تحقق من الاتصال ثم أعد المحاولة.');
}
function switchAuthTab(mode){
 const login=mode!=='register';
 const lf=$('#login-form'),rf=$('#register-form');
 if(lf)lf.hidden=!login;if(rf)rf.hidden=login;
 $('#auth-login-tab')?.classList.toggle('active-login',login);
 $('#auth-register-tab')?.classList.toggle('active-register',!login);
 const msg=$('#auth-message');if(msg){msg.className='auth-message';msg.textContent='';}
}
function showAuthMessage(value,type){
 const el=$('#auth-message');if(!el)return;
 el.textContent=value;el.className='auth-message show '+(type||'');
}
function authError(error){
 const map={
 'auth/email-already-in-use':'هذا البريد مسجل بالفعل.','auth/invalid-email':'البريد الإلكتروني غير صحيح.',
 'auth/weak-password':'كلمة المرور يجب ألا تقل عن 6 أحرف.','auth/user-not-found':'لا يوجد حساب بهذا البريد.',
 'auth/wrong-password':'كلمة المرور غير صحيحة.','auth/invalid-credential':'البريد أو كلمة المرور غير صحيحين.',
 'auth/too-many-requests':'محاولات كثيرة. حاول لاحقًا.','auth/operation-not-allowed':'يجب تفعيل Email/Password في Firebase.',
 'auth/network-request-failed':'تعذر الاتصال بالإنترنت.','permission-denied':'تم إنشاء الحساب لكن تعذر حفظ بياناته. راجع قواعد Firestore.'
 };
 if(error&&error.menzelyAccountCreated)return 'تم إنشاء حسابك، لكن تعذر حفظ بعض بيانات الملف الشخصي. يمكنك تسجيل الدخول الآن.';
 return map[error?.code]||error?.message||'تعذر إكمال العملية. حاول مرة أخرى.';
}
async function handleAccountSubmit(event,mode){
 event.preventDefault();
 const form=event.currentTarget,button=$('button[type="submit"]',form),old=button.textContent;
 button.disabled=true;button.textContent=lang==='en'?'Please wait…':'جارٍ التنفيذ…';
 try{
  const api=await getFirebaseApi();
  if(mode==='login'){
   const user=await api.signIn($('#login-email').value.trim(),$('#login-password').value);
   showAuthMessage(lang==='en'?'Signed in successfully.':'تم تسجيل الدخول بنجاح.','success');
   const welcome=$('#account-welcome');
   if(welcome){welcome.hidden=false;welcome.textContent=(lang==='en'?'Signed in as ':'تم تسجيل الدخول باسم ')+(user.displayName||user.email||'');}
  }else{
   const data={
    displayName:$('#register-name').value.trim(),phone:$('#register-phone').value.trim(),
    email:$('#register-email').value.trim(),password:$('#register-password').value,
    accountType:$('#register-type').value
   };
   if(!data.displayName||!data.phone||!data.email||data.password.length<6)throw new Error('أكمل البيانات المطلوبة واستخدم كلمة مرور من 6 أحرف على الأقل.');
   await api.register(data);
   showAuthMessage(lang==='en'?'Your account has been created.':'تم إنشاء حسابك بنجاح.','success');
   const welcome=$('#account-welcome');if(welcome){welcome.hidden=false;welcome.textContent=lang==='en'?'Your account is ready.':'حسابك أصبح جاهزًا.';}
  }
 }catch(error){showAuthMessage(authError(error),'error');}
 finally{button.disabled=false;button.textContent=old;}
}
async function resetAccountPassword(){
 const email=$('#login-email')?.value.trim()||'';
 if(!email){showAuthMessage(lang==='en'?'Enter your email first.':'اكتب بريدك الإلكتروني أولًا ثم اضغط نسيت كلمة المرور.','error');return;}
 const button=$('#reset-password');if(button){button.disabled=true;}
 try{
  const api=await getFirebaseApi();await api.resetPassword(email);
  showAuthMessage(lang==='en'?'A password reset link has been sent to your email.':'تم إرسال رابط إعادة تعيين كلمة المرور إلى بريدك.','success');
 }catch(error){showAuthMessage(authError(error),'error');}
 finally{if(button)button.disabled=false;}
}
function updateAccountState(user){
 const welcome=$('#account-welcome');
 if(welcome&&user){welcome.hidden=false;welcome.textContent=(lang==='en'?'Signed in as ':'تم تسجيل الدخول باسم ')+(user.displayName||user.email||'');}
}
$('#language-toggle')?.addEventListener('click',()=>applyLang(lang==='ar'?'en':'ar'));
$('.country-filter').forEach(select=>{
 try{const saved=localStorage.getItem('menzely_country');if(saved)select.value=saved;}catch(_){}
 select.addEventListener('change',()=>{
  try{localStorage.setItem('menzely_country',select.value);}catch(_){}
  $('.country-filter').forEach(other=>{other.value=select.value;});
  filterListings();
 });
});
$('#property-search')?.addEventListener('input',filterListings);
$('#listing-search')?.addEventListener('input',filterListings);
$('[data-category-filter]').forEach(button=>button.addEventListener('click',()=>{
 const target=$('#active-category');if(target)target.value=button.dataset.categoryFilter;
 filterListings();
}));
document.addEventListener('click',event=>{
 const favorite=event.target.closest&&event.target.closest('[data-favorite]');
 if(favorite)toggleFavorite(favorite,event);
});
$('#auth-login-tab')?.addEventListener('click',()=>switchAuthTab('login'));
$('#auth-register-tab')?.addEventListener('click',()=>switchAuthTab('register'));
$('#login-form')?.addEventListener('submit',event=>handleAccountSubmit(event,'login'));
$('#register-form')?.addEventListener('submit',event=>handleAccountSubmit(event,'register'));
$('#reset-password')?.addEventListener('click',resetAccountPassword);
window.filterListings=filterListings;
window.toggleMenzelyFavorite=toggleFavorite;
if(window.MENZELY_FIREBASE_READY){
 window.MENZELY_FIREBASE_READY.then(api=>{
  if(api&&typeof api.onAuthStateChanged==='function')api.onAuthStateChanged(updateAccountState);
 }).catch(error=>console.warn('Menzely Firebase:',error));
}
applyLang(lang);filterListings();syncFavoriteButtons();
})();
"""

def _page_app_shell(title,description,path,body,jsonld=None,robots="index,follow",page_id=""):
    canonical=BASE+("/"+path if path else "/")
    schema='<script type="application/ld+json">'+json.dumps(jsonld,ensure_ascii=False).replace("</","<\\/")+'</script>' if jsonld else ""
    return f"""<!doctype html><html lang="ar-EG" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}"><meta name="robots" content="{robots}">
<link rel="canonical" href="{esc(canonical)}"><meta name="theme-color" content="{NAVY}"><link rel="icon" href="{BASE}/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<style>{CSS}{APP_CSS}</style>{schema}</head><body data-page="{page_id}">
<div class="app-shell">
<header class="app-header"><div class="app-header-row">
<a class="app-brand" href="{BASE}/"><svg viewBox="0 0 100 36" fill="none" aria-hidden="true"><path d="M12 30 50 6 88 30" stroke="#E5B44B" stroke-width="4.5" stroke-linecap="round"/><path d="M26 27 50 12 74 27" stroke="#fff" stroke-width="2.5"/><rect x="65" y="9" width="5" height="9" rx="1" fill="#E5B44B"/></svg><span>منزلي</span></a>
<div class="header-tools"><button id="language-toggle" class="lang-toggle" type="button" aria-label="Change language">EN</button><a class="account-icon" href="{BASE}/account.html" aria-label="حسابي"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></a></div></div></header>
<nav class="top-category-nav"><a href="{BASE}/" data-ar="الرئيسية" data-en="Home">الرئيسية</a><a href="{BASE}/properties.html" data-ar="كل العقارات" data-en="Properties">كل العقارات</a><a href="{BASE}/add-property.html" data-ar="اعرض عقارك" data-en="List property">اعرض عقارك</a></nav>
{body}
<div class="app-footer">© {datetime.now().year} منزلي · <a href="{BASE}/privacy.html" data-ar="الخصوصية" data-en="Privacy">الخصوصية</a> · <a href="{BASE}/contact.html" data-ar="تواصل معنا" data-en="Contact">تواصل معنا</a></div>
<nav class="app-bottom-nav" aria-label="التنقل السفلي">
<a class="current" href="{BASE}/"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 10 9-7 9 7v11h-6v-7H9v7H3z"/></svg><span data-ar="الرئيسية" data-en="Home">الرئيسية</span></a>
<a href="{BASE}/favorites.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"/></svg><span data-ar="المفضلة" data-en="Favorites">المفضلة</span></a>
<a class="plus-link" href="{BASE}/add-property.html"><i>＋</i><span data-ar="اعرض عقارك" data-en="List">اعرض عقارك</span></a>
<a href="{BASE}/notifications.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/></svg><span data-ar="إشعارات" data-en="Alerts">إشعارات</span></a>
<a href="{BASE}/account.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg><span data-ar="حسابي" data-en="Account">حسابي</span></a>
</nav></div><script type="module" src="{BASE}/firebase-client.js"></script><script>{APP_JS}</script></body></html>"""

def page(title,description,path,body,jsonld=None,robots="index,follow"):
    page_id="favorites" if path=="favorites.html" else ("account" if path=="account.html" else ("notifications" if path=="notifications.html" else ""))
    return _page_app_shell(title,description,path,body,jsonld,robots,page_id)

def property_card(post):
    href=BASE+"/properties/"+urllib.parse.quote(post["slug"])+".html"
    image=f'<img loading="lazy" decoding="async" src="{esc(post["images"][0])}" alt="{esc(post["title"])}">' if post.get("images") else '<div class="property-placeholder">صورة العقار غير متاحة</div>'
    category_en={"فلل":"Villas","أراضي":"Land","شقق":"Apartments","محلات":"Shops"}.get(post.get("category",""),"Property")
    title_en=post.get("title_en") or post.get("title","")
    country_en={"مصر":"Egypt","الإمارات":"UAE","السعودية":"Saudi Arabia","قطر":"Qatar"}.get(post.get("country","مصر"),"Egypt")
    phone=re.sub(r"\D","",post.get("contact",""))
    if phone.startswith("0"):phone="20"+phone[1:]
    contact_url="https://wa.me/"+phone if phone else WHATSAPP+"?text="+urllib.parse.quote("أرغب في الاستفسار عن: "+post["title"])
    price=post.get("price") or "السعر عند التواصل"
    status=post.get("status") or "استفسر عن التفاصيل"
    return f"""<article class="property-card" data-property-id="{esc(post['id'])}" data-country="{esc(post.get('country_code','EG'))}" data-category="{esc(post.get('category',''))}" data-search="{esc(' '.join([post.get('title',''),title_en,post.get('location',''),post.get('country',''),post.get('category','')]))}">
<div class="property-image">{image}<span class="property-status" data-ar="{esc(status)}" data-en="{esc(post.get('status_en','Check details'))}">{esc(status)}</span>
<button type="button" class="property-favorite" data-favorite aria-label="أضف إلى المفضلة" aria-pressed="false"><svg viewBox="0 0 24 24"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg></button>
<div class="property-price-overlay">{esc(price)}</div></div>
<div class="property-body"><h3><a href="{href}"><span data-ar="{esc(post['title'])}" data-en="{esc(title_en)}">{esc(post['title'])}</span></a></h3>
<div class="property-place"><span>{esc(post.get('location',''))}</span> · <span data-ar="{esc(post.get('country','مصر'))}" data-en="{esc(country_en)}">{esc(post.get('country','مصر'))}</span></div>
<div class="property-meta"><span>{esc(post.get('area',''))}</span>{('<span>'+esc(post.get('rooms',''))+'</span>') if post.get('rooms') else ''}{('<span>'+esc(post.get('baths',''))+'</span>') if post.get('baths') else ''}<span data-ar="{esc(post.get('category',''))}" data-en="{esc(category_en)}">{esc(post.get('category',''))}</span></div>
<div class="property-actions"><a class="property-open" href="{href}" data-ar="التفاصيل" data-en="Details">التفاصيل</a><a class="property-contact" href="{contact_url}" target="_blank" rel="noopener" data-ar="تواصل" data-en="Contact">تواصل</a></div></div></article>"""

def listing_page(posts):
    country_options='<option value="all" data-ar="كل الدول" data-en="All countries">كل الدول</option><option value="EG" data-ar="مصر" data-en="Egypt">مصر</option><option value="AE" data-ar="الإمارات" data-en="UAE">الإمارات</option><option value="SA" data-ar="السعودية" data-en="Saudi Arabia">السعودية</option><option value="QA" data-ar="قطر" data-en="Qatar">قطر</option>'
    body=f"""<section class="page-hero"><h1 data-ar="كل العقارات" data-en="All properties">كل العقارات</h1><p data-ar="ابحث عن عقارك حسب المنطقة والنوع والدولة." data-en="Find a property by area, type and country.">ابحث عن عقارك حسب المنطقة والنوع والدولة.</p></section>
<section class="section"><div class="search" style="margin-bottom:15px"><input id="listing-search" type="search" placeholder="ابحث بالمنطقة أو نوع العقار" data-ar-placeholder="ابحث بالمنطقة أو نوع العقار" data-en-placeholder="Search location or property type"><select class="country-filter" aria-label="اختر الدولة">{country_options}</select><button type="button" onclick="window.filterListings()">⌕</button></div>
<p id="listing-count" class="property-place">{len(posts)} عقارات</p><div class="listings" id="listing-grid">{''.join(property_card(p) for p in posts) if posts else '<div class="site-empty">لا توجد عقارات للعرض حاليًا.</div>'}</div></section>"""
    return page("كل العقارات | منزلي","تصفح العقارات المنشورة على منزلي حسب الموقع والنوع والدولة.","properties.html",body,{"@context":"https://schema.org","@type":"CollectionPage","name":"كل العقارات على منزلي","url":BASE+"/properties.html"})

def property_page(post):
    path="properties/"+post["slug"]+".html"
    description=" ".join(x for x in [post.get("title",""),post.get("category",""),post.get("location",""),post.get("price",""),post.get("area","")] if x)[:155]
    images="".join(f'<img loading="lazy" src="{esc(u)}" alt="{esc(post["title"])}">' for u in post.get("images",[])[:6])
    fields=[("نوع العقار",post.get("type","")),("الموقع",post.get("location","")),("السعر",post.get("price","السعر عند التواصل")),("المساحة",post.get("area","")),("الغرف",post.get("rooms","")),("الحمامات",post.get("baths",""))]
    field_html="".join(f'<div class="field"><b>{esc(k)}</b>{esc(v)}</div>' for k,v in fields if v)
    phone=re.sub(r"\D","",post.get("contact",""))
    if phone.startswith("0"):phone="20"+phone[1:]
    contact_url="https://wa.me/"+phone if phone else WHATSAPP+"?text="+urllib.parse.quote("أرغب في الاستفسار عن: "+post["title"])
    note='<p class="note">يرجى التأكد من السعر وتوفر العقار وصحة بياناته مع المعلن قبل أي اتفاق.</p>' if post.get("starter_card") else ''
    body=f"""<section class="page-hero"><h1>{esc(post["title"])}</h1><p>{esc(post.get("category",""))} · {esc(post.get("country","مصر"))} · {esc(post.get("location",""))}</p></section>
<section class="detail-layout"><article class="detail-main"><div class="detail-gallery">{images}</div><div class="field-grid">{field_html}</div><h2 data-ar="تفاصيل العقار" data-en="Property details">تفاصيل العقار</h2><p>{esc(post.get("description",""))}</p>{note}</article>
<aside class="detail-side"><h2>{esc(post["title"])}</h2><p class="property-price">{esc(post.get("price","السعر عند التواصل"))}</p><a class="btn" href="{contact_url}" target="_blank" rel="noopener" data-ar="تواصل للاستفسار" data-en="Contact to enquire">تواصل للاستفسار</a></aside></section>"""
    robots="noindex,follow" if post.get("starter_card") else "index,follow"
    schema={"@context":"https://schema.org","@type":"WebPage","name":post["title"],"description":description}
    return page(post["title"]+" | منزلي",description,path,body,schema,robots)

def build():
    result=_previous_app_build()
    posts=load_posts()
    cats=[("فلل","Villas"),("أراضي","Land"),("شقق","Apartments"),("محلات","Shops")]
    icons=[
      '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3 2 12h3v9h6v-6h2v6h6v-9z"/></svg>',
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m3 9 9-6 9 6v12H3zM8 21v-8h8v8"/></svg>',
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h3M8 11h3M8 15h3"/></svg>',
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9 5 4h14l2 5M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M5 12v8h14v-8"/></svg>'
    ]
    tiles="".join(f'<button class="category-tile" type="button" data-category-filter="{c}"><span class="category-circle">{icons[i]}</span><span data-ar="{c}" data-en="{e}">{c}</span></button>' for i,(c,e) in enumerate(cats))
    cards="".join(property_card(p) for p in posts)
    country_options='<option value="all" data-ar="كل الدول" data-en="All countries">كل الدول</option><option value="EG" data-ar="مصر" data-en="Egypt">مصر</option><option value="AE" data-ar="الإمارات" data-en="UAE">الإمارات</option><option value="SA" data-ar="السعودية" data-en="Saudi Arabia">السعودية</option><option value="QA" data-ar="قطر" data-en="Qatar">قطر</option>'
    hero="https://images.unsplash.com/photo-1613490493576-7fde63acd811?auto=format&fit=crop&w=1200&q=88"
    request_url=WHATSAPP+"?text="+urllib.parse.quote("السلام عليكم، أبحث عن عقار. النوع:\\nالدولة:\\nالمنطقة:\\nالميزانية:\\nشراء أم إيجار؟")
    home_body=f"""<main class="home-main"><section class="app-hero"><img src="{hero}" alt="منزل سكني" onerror="this.style.display='none'"><div class="app-hero-shade"></div><div class="hero-glass"><strong data-ar="منزلي" data-en="Menzely">منزلي</strong><span data-ar="بيتك القادم يبدأ من هنا" data-en="Your next home starts here">بيتك القادم يبدأ من هنا</span></div>
<div class="hero-search-wrap"><div class="hero-search"><input id="property-search" type="search" placeholder="ابحث عن منطقة أو نوع عقار" data-ar-placeholder="ابحث عن منطقة أو نوع عقار" data-en-placeholder="Search area or property type"><select class="country-filter" aria-label="اختر الدولة">{country_options}</select><button type="button" onclick="window.filterListings()" aria-label="بحث">⌕</button></div></div></section>
<section class="app-section"><div class="app-section-head"><div><h2 data-ar="تصفح الأقسام" data-en="Browse categories">تصفح الأقسام</h2><p data-ar="اختر نوع العقار الذي تبحث عنه" data-en="Choose the property type you need">اختر نوع العقار الذي تبحث عنه</p></div></div><div class="category-row">{tiles}</div><input id="active-category" type="hidden" value="all"></section>
<section class="app-section compact"><div class="app-section-head"><div><h2 data-ar="أحدث العقارات" data-en="Latest properties">أحدث العقارات</h2><p data-ar="تصفح العقارات في مصر وخارجها" data-en="Browse properties in Egypt and abroad">تصفح العقارات في مصر وخارجها</p></div><a class="app-text-link" href="{BASE}/properties.html" data-ar="عرض الكل ←" data-en="View all →">عرض الكل ←</a></div>
<p id="listing-count" class="property-place">{len(posts)} عقارات</p><div class="property-list">{cards}</div></section>
<section class="request-banner"><h2 data-ar="تبحث عن عقار بمواصفات معينة؟" data-en="Looking for a specific property?">تبحث عن عقار بمواصفات معينة؟</h2><p data-ar="أرسل طلبك وسنساعدك في الوصول للعقار المناسب." data-en="Send your request and we will help you find a suitable property.">أرسل طلبك وسنساعدك في الوصول للعقار المناسب.</p><a href="{request_url}" target="_blank" rel="noopener" data-ar="أرسل طلبك عبر واتساب" data-en="Send request on WhatsApp">أرسل طلبك عبر واتساب</a></section></main>"""
    home=page("منزلي | عقارات للبيع والإيجار","تصفح إعلانات العقارات وابحث حسب المنطقة والنوع والدولة.","",home_body,{"@context":"https://schema.org","@type":"WebSite","name":"منزلي","url":BASE+"/","inLanguage":"ar-EG"})
    (OUT/"index.html").write_text(home,encoding="utf-8")
    (OUT/"properties.html").write_text(listing_page(posts),encoding="utf-8")
    fav_body=f"""<main class="account-page"><section class="account-card"><h1 data-ar="عقاراتك المفضلة" data-en="Your favorite properties">عقاراتك المفضلة</h1><p data-ar="العقارات التي تحفظها ستظهر هنا." data-en="Properties you save will appear here.">العقارات التي تحفظها ستظهر هنا.</p>
<p id="listing-count" class="property-place">{len(posts)} عقارات</p><div class="listings">{cards}</div><div id="favorites-empty" class="site-empty" hidden><strong data-ar="لم تضف عقارات إلى المفضلة بعد" data-en="No favorites yet">لم تضف عقارات إلى المفضلة بعد</strong><a class="btn" href="{BASE}/properties.html" data-ar="تصفح العقارات" data-en="Browse properties">تصفح العقارات</a></div>
</section></main>"""
    (OUT/"favorites.html").write_text(page("المفضلة | منزلي","العقارات التي أضفتها إلى قائمتك المفضلة.","favorites.html",fav_body,None,"noindex,follow"),encoding="utf-8")
    notif_body='<main class="account-page"><section class="account-card"><h1 data-ar="الإشعارات" data-en="Notifications">الإشعارات</h1><p data-ar="ستظهر هنا تنبيهات طلباتك والعقارات المحفوظة." data-en="Updates about your requests and saved properties will appear here.">ستظهر هنا تنبيهات طلباتك والعقارات المحفوظة.</p><div class="site-empty" data-ar="لا توجد إشعارات جديدة حاليًا." data-en="No new notifications right now.">لا توجد إشعارات جديدة حاليًا.</div></section></main>'
    (OUT/"notifications.html").write_text(page("الإشعارات | منزلي","تنبيهات وإشعارات حسابك في منزلي.","notifications.html",notif_body,None,"noindex,follow"),encoding="utf-8")
    # Exclude unverified starter cards from search results while keeping them visible in the catalogue.
    urls=[BASE+"/"]+[BASE+"/"+p for p in STATIC_PAGES]+[BASE+"/properties.html"]
    urls += [BASE+"/properties/"+p["slug"]+".html" for p in posts if not p.get("starter_card")]
    urls += [BASE+"/account.html",BASE+"/favorites.html",BASE+"/notifications.html"]
    xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"<url><loc>{html.escape(u)}</loc></url>\n" for u in urls)+"</urlset>\n"
    (OUT/"sitemap.xml").write_text(xml,encoding="utf-8")
    (OUT/"sitemap.txt").write_text("\n".join(urls)+"\n",encoding="utf-8")
    (OUT/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+BASE+"/sitemap.xml\n",encoding="utf-8")
    print("Menzely rebuilt: ",len(posts),"cards (",sum(1 for p in posts if p.get("starter_card")),"starter cards), favorites, notifications and account forms.")
    return result

if __name__ == "__main__":
    raise SystemExit(build())
