"""
unegui.mn зарын холбоос болон зарын текстээс машины мэдээллийг задлах.

Сайт автомат хүсэлтийг хаадаг тул хуудсыг татахгүй. Оронд нь:
  1. Холбоосны slug-аас (жишээ: 10912838_toyota-prius-41-2013-2026) марк, загвар, үйлдвэрлэсэн он,
     орж ирсэн оныг гаргана.
  2. Зар манай өгөгдөлд байгаа бол бүх талбарыг тэндээс авна.
  3. Хэрэглэгч зарын хуудаснаас хуулж буулгасан текстээс «Шошго: утга» мөрүүдийг уншина.
"""
import re

import numpy as np

URL_RE = re.compile(r"unegui\.mn/adv/(\d+)_([a-z0-9\-]+)", re.I)


def slugify(s: str) -> str:
    if str(s) == "Бусад":  # unegui slug-д "busad" гэж бичигддэг
        return "busad"
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def parse_url(url: str, brand_models: dict) -> dict:
    """Холбоосноос ad_id, марк, загвар, он задлах. Танигдаагүй бол хоосон dict."""
    m = URL_RE.search(url or "")
    if not m:
        return {}
    ad_id, slug = int(m.group(1)), m.group(2).lower().strip("-")
    out = {"ad_id": ad_id}
    years = re.search(r"-((?:19|20)\d{2})-((?:19|20)\d{2})$", slug)
    if years:
        out["year"], out["import_year"] = int(years.group(1)), int(years.group(2))
        slug = slug[: years.start()]
    # Хамгийн урт таарсан "марк-загвар"-ыг сонгоно (жишээ: "land-cruiser-prado-150" > "land-cruiser")
    best = None
    for brand, models in brand_models.items():
        bs = slugify(brand)
        if not (slug == bs or slug.startswith(bs + "-")):
            continue
        if best is None or len(bs) > len(slugify(best[0])):
            best = (brand, None)
        rest = slug[len(bs) + 1:]
        for model in models:
            ms = slugify(model)
            if ms and rest == ms and (best[1] is None or len(ms) > len(slugify(best[1]))):
                best = (brand, model)
    if best:
        out["brand"] = best[0]
        if best[1]:
            out["model"] = best[1]
    return out


def lookup_listing(ad_id, listings):
    """Зар өгөгдөлд байгаа бол түүний мөрийг dict-ээр буцаана."""
    if ad_id is None or "url" not in listings:
        return None
    hit = listings[listings.url.str.contains(rf"/adv/{int(ad_id)}_", regex=True, na=False)]
    if hit.empty:
        return None
    row = hit.iloc[0].to_dict()
    return {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in row.items()}


# Зарын хуудсан дээрх шошго -> манай талбар
TEXT_LABELS = {
    "үйлдвэрлэсэн он": "year", "орж ирсэн он": "import_year",
    "явсан": "mileage", "гүйлт": "mileage",
    "мотор багтаамж": "engine", "хөдөлгүүр": "fuel", "түлш": "fuel",
    "хурдны хайрцаг": "gearbox", "хүрд": "steering", "хүрдний байрлал": "steering",
    "хөтлөгч": "drive", "төрөл": "body", "хаалга": "doors",
    "өнгө": "color", "гадна өнгө": "color", "дотор өнгө": "interior",
    "нөхцөл": "condition", "лизинг": "leasing", "үнэ": "price",
}
NUMERIC = {"year", "import_year", "mileage", "engine", "doors", "price"}


def _number(s: str):
    s = s.lower().replace(" ", " ")
    m = re.search(r"\d[\d\s,.']*", s)
    if not m:
        return None
    raw = m.group(0).strip()
    # "2.5" / "2,5" → бутархай; "150 000" / "150,000" → бүхэл
    if re.fullmatch(r"\d+[.,]\d{1,2}", raw):
        val = float(raw.replace(",", "."))
    else:
        val = float(re.sub(r"[^\d]", "", raw))
    if "сая" in s:
        val *= 1e6
    elif "тэрбум" in s:
        val *= 1e9
    return val


def _match_option(value: str, options):
    """Текстийн утгыг аппын сонголтуудын аль нэгтэй (том/жижиг үсэг үл харгалзан) тааруулна."""
    v = value.strip().lower()
    for o in options:
        if str(o).lower() == v:
            return o
    for o in options:
        if v and (v in str(o).lower() or str(o).lower() in v):
            return o
    return None


def parse_text(text: str, options: dict) -> dict:
    """Зарын хуудаснаас хуулсан текстээс «Шошго: утга» хосуудыг уншина.
    Шошго, утга нэг мөрөнд (":"-аар) эсвэл дараалсан хоёр мөрөнд байж болно."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    out = {}
    i = 0
    while i < len(lines):
        ln = lines[i]
        low = ln.lower().rstrip(":")
        key = value = None
        if ":" in ln:
            lab, val = ln.split(":", 1)
            lab = lab.strip().lower()
            if lab in TEXT_LABELS:
                key, value = TEXT_LABELS[lab], val.strip()
        elif low in TEXT_LABELS and i + 1 < len(lines):
            key, value = TEXT_LABELS[low], lines[i + 1]
            i += 1
        if key is None and "₮" in ln and "price" not in out:
            key, value = "price", ln
        i += 1
        if key is None or not value or key in out:
            continue
        if key in NUMERIC:
            num = _number(value)
            if num is not None:
                out[key] = int(num) if key in {"year", "import_year", "mileage", "doors"} else num
        else:
            match = _match_option(value, options.get(key, []))
            if match is not None:
                out[key] = match
    return out


def parse_ad(url: str, text: str, bundle) -> tuple[dict, str]:
    """Холбоос + текстийг нэгтгэж машины dict үүсгэнэ.
    Буцаах: (car dict, эх сурвалжийн тайлбар)."""
    opt = bundle["options"]
    car, src = {}, []
    u = parse_url(url, opt["brand_models"]) if url else {}
    if u:
        known = lookup_listing(u.get("ad_id"), bundle["listings"])
        if known:
            car.update({k: v for k, v in known.items() if k not in {"pred", "low", "high", "url"} and v is not None})
            src.append("өгөгдөлд байгаа зар")
        else:
            car.update({k: v for k, v in u.items() if k != "ad_id"})
            src.append("холбоос")
    if text:
        t = parse_text(text, opt)
        if t:
            car.update(t)
            src.append("зарын текст")
    return car, " + ".join(src)
