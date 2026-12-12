"""
Gizlilik filtresi (1. Üye).

Yalnızca kamuya açık: ad, unvan, üniversite, birim, çalışma alanları saklanır.
E-posta, telefon ve fotoğraf bilgisi hiçbir koşulda kayda girmez.
"""

from __future__ import annotations

import re

# Beyaz liste: şemada olmayan hiçbir anahtar (email, phone, photo, image_url...) geçemez.
ALLOWED_KEYS = ("id", "name", "title", "university", "department", "fields")

EMAIL_RE = re.compile(r"[\w.+-]+\s*(?:@|\[at\]|\(at\))\s*[\w-]+(?:\.[\w-]+)+", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{8,}\d)")
URL_IMG_RE = re.compile(r"\.(?:jpe?g|png|gif|webp|bmp|svg)(?:\?|$)", re.IGNORECASE)


def contains_pii(text: str) -> bool:
    """Metin e-posta, telefon numarası veya görsel bağlantısı içeriyor mu?"""
    return bool(EMAIL_RE.search(text) or PHONE_RE.search(text) or URL_IMG_RE.search(text))


def scrub_text(text: str) -> str:
    """Metindeki e-posta, telefon ve görsel bağlantılarını temizler."""
    text = EMAIL_RE.sub("", text)
    text = PHONE_RE.sub("", text)
    # Fotoğraf URL'leri/isimleri veri setine hiçbir metin alanından sızmamalı.
    text = re.sub(r"https?://\S+\.(?:jpe?g|png|gif|webp|bmp|svg)(?:\?\S*)?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b[\w.-]+\.(?:jpe?g|png|gif|webp|bmp|svg)\b", "", text, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", text).strip(" ,;-")


def scrub_record(record: dict) -> dict:
    """
    Kaydı beyaz listeye indirger ve metin alanlarını temizler.
    'fields' içindeki PII içeren öğeler tamamen atılır.
    """
    clean: dict = {}
    for key in ALLOWED_KEYS:
        if key not in record:
            continue
        value = record[key]
        if key == "fields":
            items = value if isinstance(value, (list, set, tuple)) else []
            clean[key] = [str(f) for f in items if not contains_pii(str(f))]
        else:
            clean[key] = scrub_text(str(value)) if value is not None else ""
    return clean
