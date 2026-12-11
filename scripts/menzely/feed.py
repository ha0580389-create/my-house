"""Blogger feed retrieval and normalization for Menzely."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser


BLOG = "https://my-h0u2e.blogspot.com"
LABEL = "عقار-منزلي"
FEED_URL = BLOG + "/feeds/posts/default/-/" + urllib.parse.quote(LABEL, safe="") + "?alt=json&max-results=150"

COUNTRY_CODES = {
    "مصر": "EG", "egypt": "EG",
    "الإمارات": "AE", "الإمارات العربية المتحدة": "AE", "uae": "AE",
    "السعودية": "SA", "المملكة العربية السعودية": "SA", "saudi arabia": "SA",
    "قطر": "QA", "qatar": "QA",
}


class BloggerHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.images: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"br", "p", "div", "li", "tr", "h1", "h2", "h3"}:
            self.parts.append("\n")
        if tag == "img":
            src = attributes.get("src") or attributes.get("data-src")
            if src and src.startswith("https://"):
                self.images.append(src)
        if tag == "a":
            href = attributes.get("href")
            if href and href.startswith("https://"):
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag in {"p", "div", "li", "tr", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data):
        value = re.sub(r"\s+", " ", data).strip()
        if value:
            self.parts.append(value + " ")


def parse_html(content: str):
    parser = BloggerHTMLParser()
    try:
        parser.feed(content or "")
    except Exception:
        pass
    raw = "".join(parser.parts).replace("\r", "\n")
    lines = []
    for line in raw.split("\n"):
        clean = re.sub(r"[ \t]+", " ", line).strip()
        if clean:
            lines.append(clean)
    return "\n".join(lines), list(dict.fromkeys(parser.images)), list(dict.fromkeys(parser.links))


def extract_field(text: str, names: list[str]) -> str:
    names_pattern = "|".join(re.escape(name) for name in names)
    pattern = rf"(?im)^\s*(?:{names_pattern})\s*(?:[:：\-])\s*(.*?)\s*$"
    match = re.search(pattern, text or "")
    if match:
        return match.group(1).strip()

    # Some Blogger layouts render label and value on the same text line without a colon.
    pattern = rf"(?im)^\s*(?:{names_pattern})\s+(.+?)\s*$"
    match = re.search(pattern, text or "")
    return match.group(1).strip() if match else ""


def infer_category(title: str, property_type: str, labels: list[str], text: str) -> str:
    sample = " ".join([title, property_type, " ".join(labels), (text or "")[:500]])
    if re.search(r"فيلا|فيلات|تاون\s?هاوس|توين\s?هاوس|فلل", sample):
        return "فلل"
    if re.search(r"أرض|ارض|أراضي|اراضي", sample):
        return "أراضي"
    if re.search(r"شقة|شقق|شقه|دوبلكس|استوديو", sample):
        return "شقق"
    if re.search(r"محل|محلات|تجاري", sample):
        return "محلات"
    return ""


ARABIC_MAP = str.maketrans({
    "ا": "a", "أ": "a", "إ": "e", "آ": "aa", "ب": "b", "ت": "t", "ث": "th", "ج": "g",
    "ح": "h", "خ": "kh", "د": "d", "ذ": "z", "ر": "r", "ز": "z", "س": "s", "ش": "sh",
    "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f", "ق": "q",
    "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "h", "و": "w", "ؤ": "w",
    "ي": "y", "ى": "a", "ئ": "y", "ء": "", "ـ": "", "پ": "p", "چ": "ch", "گ": "g",
})


def slugify(title: str, ident: str) -> str:
    slug = title.translate(ARABIC_MAP).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")[:65].strip("-") or "property"
    digits = re.sub(r"[^0-9]", "", ident or "")
    suffix = digits[-7:] if digits else hashlib.sha1(title.encode("utf-8")).hexdigest()[:7]
    return f"{slug}-{suffix}"


def property_code(identifier: str, title: str = "") -> str:
    """Stable, readable public reference for a property across rebuilds."""
    seed = str(identifier or title).strip()
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8].upper()
    return "MZ-" + digest


def normalize_price(text: str) -> str:
    """Extract only a price explicitly associated with a price label."""
    lines = [re.sub(r"\\s+", " ", line).strip() for line in (text or "").splitlines()]
    labels = ("السعر", "الثمن", "السعر المطلوب", "القيمة المطلوبة", "Price", "Asking price")
    label_pattern = "|".join(re.escape(label) for label in labels)

    for index, line in enumerate(lines):
        match = re.match(rf"(?i)^\\s*(?:{label_pattern})\\s*(?:[:：\\-])?\\s*(.*?)\\s*$", line)
        if not match:
            continue
        value = match.group(1).strip()
        if value:
            return value
        if index + 1 < len(lines):
            next_line = lines[index + 1]
            if next_line and not re.match(rf"(?i)^\\s*(?:{label_pattern}|المساحة|النوع|المنطقة|الموقع)\\b", next_line):
                return next_line

    # HTML feeds sometimes concatenate labels with their value.
    match = re.search(
        rf"(?i)(?:{label_pattern})\\s*(?:[:：\\-])?\\s*([0-9٠-٩][0-9٠-٩,،٬.\\s]*(?:جنيه(?:\\s*مصري)?|ريال|درهم|دولار|EGP|SAR|AED|USD)?)",
        text or "",
    )
    return match.group(1).strip() if match else ""
(text: str) -> str:
    value = extract_field(text, ["السعر", "الثمن", "Price", "Asking price"])
    if value:
        return value
    # Recognize currency amounts only when they are explicitly attached to a price label.
    match = re.search(
        r"(?i)(?:السعر|الثمن|price)\s*[:：\-]?\s*([0-9٠-٩][0-9٠-٩,،٬.\s]*(?:جنيه|جنيه مصري|ريال|درهم|دولار|EGP|SAR|AED|USD)?)",
        text or "",
    )
    return match.group(1).strip() if match else ""


def fetch_posts(timeout: int = 25) -> list[dict]:
    request = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "MenzelySiteBuilder/2.0 (+https://ha0580389-create.github.io/my-house/)"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))

    posts: list[dict] = []
    for entry in data.get("feed", {}).get("entry", []):
        title = (entry.get("title") or {}).get("$t", "").strip()
        content = (entry.get("content") or entry.get("summary") or {}).get("$t", "")
        plain_text, images, links = parse_html(content)
        labels = [(item or {}).get("term", "") for item in entry.get("category", [])]

        property_type = extract_field(plain_text, ["النوع", "نوع العقار", "Type"])
        category = infer_category(title, property_type, labels, plain_text)
        if not title or title in {"فلل", "فيلات", "أراضي", "اراضي", "أرض", "ارض", "شقق", "محلات"}:
            continue

        location = extract_field(plain_text, ["الموقع", "المنطقة", "العنوان", "المحافظة", "مكان العقار", "Location", "Area"])
        price = normalize_price(plain_text)
        area = extract_field(plain_text, ["المساحة", "Area size", "Built-up area"])
        rooms = extract_field(plain_text, ["الغرف", "عدد الغرف", "غرف", "Bedrooms"])
        bathrooms = extract_field(plain_text, ["الحمامات", "عدد الحمامات", "حمامات", "Bathrooms"])
        status = extract_field(plain_text, ["الحالة", "الغرض", "Status"])
        country = extract_field(plain_text, ["الدولة", "البلد", "Country"]) or "مصر"
        contact = extract_field(plain_text, ["رقم التواصل", "رقم الهاتف", "الهاتف", "موبايل", "واتساب", "رقم واتساب", "Phone", "WhatsApp"])
        maps = extract_field(plain_text, ["رابط Google Maps", "رابط الموقع", "الموقع على خرائط جوجل", "Google Maps"])
        description = extract_field(plain_text, ["الوصف", "وصف العقار", "Description"]) or plain_text[:600]

        if not category and not any((location, price, area, rooms, bathrooms, status)) and not images:
            continue

        ident = (entry.get("id") or {}).get("$t", "")
        alternate = next((item.get("href") for item in entry.get("link", []) if item.get("rel") == "alternate"), "")
        published = (entry.get("published") or entry.get("updated") or {}).get("$t", "")
        thumbnail = (entry.get("media$thumbnail") or {}).get("url", "")
        if thumbnail and thumbnail.startswith("https://"):
            images.insert(0, thumbnail)
        images = list(dict.fromkeys(images))[:8]

        if not maps:
            maps = next((url for url in links if "google.com/maps" in url or "maps.app.goo.gl" in url), "")

        country_code = COUNTRY_CODES.get(country.strip().lower(), COUNTRY_CODES.get(country.strip(), "EG"))
        posts.append({
            "id": ident or slugify(title, ""),
            "property_code": property_code(ident or slugify(title, ""), title),
            "slug": slugify(title, ident),
            "title": title,
            "title_en": title,
            "category": category or "عقارات",
            "type": property_type or category or "عقار",
            "location": location,
            "price": price,
            "area": area,
            "rooms": rooms,
            "baths": bathrooms,
            "status": status,
            "contact": contact,
            "maps": maps,
            "description": description,
            "images": images,
            "country": country,
            "country_code": country_code,
            "published": published,
            "source": alternate,
            "starter_card": False,
        })

    unique: dict[str, dict] = {}
    for post in posts:
        unique[post["slug"]] = post
    return sorted(unique.values(), key=lambda item: item.get("published", ""), reverse=True)
