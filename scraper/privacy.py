"""Gizlilik filtresi (1. Üye).

Yalnızca akademik profil için gerekli kamuya açık alanlar saklanır.
E-posta, telefon ve fotoğraf bilgisi hiçbir koşulda çıktı şemasına alınmaz.
"""

from __future__ import annotations

import re

# Beyaz liste: yeni bir alan eklemek ekip veri sözleşmesinde ayrıca kararlaştırılmalıdır.
ALLOWED_KEYS = ("id", "name", "title", "university", "department", "fields")

EMAIL_RE = re.compile(
    r"[\w.+-]+\s*(?:@|\[at\]|\(at\))\s*[\w-]+(?:\.[\w-]+)+",
    re.IGNORECASE,
)
# 10-15 rakam içeren telefon benzeri diziler. IEEE 802.11, IPv4/IPv6 ve 3D
# gibi kısa teknik sayısal ifadeler bu kurala takılmaz.
PHONE_RE = re.compile(r"(?<!\w)\+?(?:\d[\s().-]*){9,14}\d(?!\w)")
IMAGE_EXT = r"(?:jpe?g|png|gif|webp|bmp|svg)"
URL_IMG_RE = re.compile(rf"\.{IMAGE_EXT}(?:\?[^\s]*)?(?:$|\s)", re.IGNORECASE)
IMAGE_URL_RE = re.compile(rf"https?://[^\s]+\.{IMAGE_EXT}(?:\?[^\s]*)?", re.IGNORECASE)
IMAGE_FILE_RE = re.compile(rf"\b[\w.-]+\.{IMAGE_EXT}\b", re.IGNORECASE)


def contains_pii(text: str) -> bool:
    """Metin e-posta, telefon numarası veya görsel bağlantısı/ismi içeriyor mu?"""
    if not isinstance(text, str):
        text = str(text)
    return bool(
        EMAIL_RE.search(text)
        or PHONE_RE.search(text)
        or URL_IMG_RE.search(text)
        or IMAGE_URL_RE.search(text)
        or IMAGE_FILE_RE.search(text)
    )


def scrub_text(text: str) -> str:
    """Metindeki e-posta, telefon ve görsel URL/dosya adlarını temizler."""
    if not isinstance(text, str):
        text = str(text)
    text = EMAIL_RE.sub("", text)
    text = PHONE_RE.sub("", text)
    text = IMAGE_URL_RE.sub("", text)
    text = IMAGE_FILE_RE.sub("", text)
    return re.sub(r"\s{2,}", " ", text).strip(" ,;-\t\n")


def _field_items(value) -> list[str]:
    """JSON listesi veya CSV'nin pipe-ayraçlı alan değerini normalize eder."""
    if isinstance(value, str):
        values = value.split("|")
    elif isinstance(value, set):
        values = sorted(value)
    elif isinstance(value, (list, tuple)):
        values = list(value)
    else:
        return []
    return [str(item).strip() for item in values if isinstance(item, str) and item.strip()]


def scrub_record(record: dict) -> dict:
    """Kaydı beyaz listeye indirger; PII içeren alan etiketlerini tamamen atar."""
    if not isinstance(record, dict):
        return {}
    clean: dict = {}
    for key in ALLOWED_KEYS:
        if key not in record:
            continue
        value = record[key]
        if key == "fields":
            clean[key] = [item for item in _field_items(value) if not contains_pii(item)]
        else:
            clean[key] = scrub_text(str(value)) if value is not None else ""
    return clean
