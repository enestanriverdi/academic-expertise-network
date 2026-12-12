"""Elle hazırlanan CSV'den akademisyen bilgisi içe aktarma (1. Üye).

Kullanım amacı: bölüm kadro sayfalarını ağ erişimi/crawler olmadan, elle (veya
yarı otomatik) derleyip unvan ve alan bilgisini hatta OpenAlex'te bulunmayan
kişileri veri setine eklemek.

CSV sütunları (başlık satırı zorunlu, UTF-8 / UTF-8-BOM, ayraç virgül veya noktalı virgül):

    university  : config'teki Türkçe veya İngilizce kurum adı (zorunlu)
    name        : "Prof. Dr. Ayşe Yılmaz" gibi unvanlı ya da unvansız ad (zorunlu)
    title       : unvan (opsiyonel; boşsa addan ayrıştırılır)
    fields      : araştırma alanları, ';' '|' veya ',' ile ayrılmış (opsiyonel;
                  OpenAlex'te bulunmayan yeni kişi için en az bir alan gerekir)

Gizlilik: e-posta, telefon, görsel bağlantısı içeren hücreler temizlenir; ad hücresi
bunları içeriyorsa satır reddedilir. Bilinmeyen sütunlar (email, phone, photo...)
okunmaz ve rapora yazılır.

Her kişi pipeline'a ``_source="manual_csv"`` etiketiyle girer; kaynak kökeni dosyasında
(record_provenance.json) OpenAlex / crawler ile ayırt edilebilir.
"""

from __future__ import annotations

import csv
import io
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from scraper.privacy import contains_pii, scrub_text
from scraper.uni_crawler import split_title
from scraper.universities_config import University

SOURCE_TAG = "manual_csv"
REQUIRED_COLUMNS = ("university", "name")
KNOWN_COLUMNS = {"university", "name", "title", "fields"}
TEMPLATE_HEADER = ("university", "name", "title", "fields")
TEMPLATE_ROWS = (
    ("Bursa Teknik Üniversitesi", "Örnek Kişi Bir", "Dr. Öğr. Üyesi", "Machine Learning; Computer Vision"),
    ("Orta Doğu Teknik Üniversitesi", "Örnek Kişi İki", "Prof. Dr.", ""),
)


@dataclass
class ImportResult:
    people_by_university: dict[str, list[dict]] = field(default_factory=dict)
    accepted: int = 0
    rejected: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def report(self) -> str:
        lines = [
            "ELLE İÇE AKTARMA RAPORU",
            f"Kabul edilen satır: {self.accepted} | Reddedilen: {len(self.rejected)} | Uyarı: {len(self.warnings)}",
            "",
            f"--- REDDEDİLENLER ({len(self.rejected)}) ---",
            *(self.rejected or ["Yok"]),
            "",
            f"--- UYARILAR ({len(self.warnings)}) ---",
            *(self.warnings or ["Yok"]),
        ]
        return "\n".join(lines) + "\n"


def _fold(text: str) -> str:
    text = str(text).replace("İ", "i").replace("ı", "i")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in text).split())


def _university_index(universities: list[University]) -> dict[str, University]:
    index: dict[str, University] = {}
    for uni in universities:
        index[_fold(uni.name)] = uni
        index[_fold(uni.openalex_name)] = uni
    return index


def _split_fields(raw: str) -> list[str]:
    for sep in ("|", ";"):
        raw = raw.replace(sep, ",")
    return [part.strip() for part in raw.split(",") if part.strip()]


def _open_rows(text: str) -> tuple[list[str], list[dict]]:
    text = text.lstrip("\ufeff")
    sample = text[:2048]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    header = [(h or "").strip().lower() for h in (reader.fieldnames or [])]
    reader.fieldnames = header
    return header, list(reader)


def read_manual_csv(path: str | Path, universities: list[University]) -> ImportResult:
    """CSV'yi doğrulayıp üniversite bazında web-kişisi sözlüklerine çevirir. Asla çökmez."""
    result = ImportResult()
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.rejected.append(f"Dosya okunamadı ({path}): {exc}")
        return result

    header, rows = _open_rows(text)
    missing = [col for col in REQUIRED_COLUMNS if col not in header]
    if missing:
        result.rejected.append(f"Zorunlu sütun(lar) eksik: {', '.join(missing)}. Bulunan başlıklar: {header}")
        return result
    ignored = sorted(set(header) - KNOWN_COLUMNS - {""})
    if ignored:
        result.warnings.append(f"Okunmayan sütunlar yok sayıldı (gizlilik/şema): {', '.join(ignored)}")

    index = _university_index(universities)
    seen: set[tuple[str, str]] = set()
    for line_no, row in enumerate(rows, start=2):
        uni_text = (row.get("university") or "").strip()
        raw_name = (row.get("name") or "").strip()
        if not uni_text and not raw_name:
            continue                                   # tamamen boş satır
        uni = index.get(_fold(uni_text))
        if uni is None:
            result.rejected.append(f"Satır {line_no}: bilinmeyen üniversite '{uni_text}'.")
            continue
        if not raw_name:
            result.rejected.append(f"Satır {line_no}: ad boş.")
            continue
        if contains_pii(raw_name):
            result.rejected.append(f"Satır {line_no}: ad hücresi kişisel iletişim verisi içeriyor; reddedildi.")
            continue
        parsed_title, clean_name = split_title(raw_name)
        raw_title = (row.get("title") or "").strip()
        if contains_pii(raw_title):
            result.warnings.append(f"Satır {line_no}: unvan hücresindeki kişisel veri temizlendi.")
        title = scrub_text(raw_title) or parsed_title
        fields = [scrub_text(f) for f in _split_fields(row.get("fields") or "")]
        dropped = [f for f in fields if not f or contains_pii(f)]
        if dropped:
            result.warnings.append(f"Satır {line_no}: alan hücresindeki kişisel veri içeren öğe atıldı.")
        fields = [f for f in fields if f and not contains_pii(f)]
        key = (uni.name, _fold(clean_name))
        if key in seen:
            result.warnings.append(f"Satır {line_no}: '{clean_name}' ({uni.name}) tekrar ediyor; yine de birleştirilecek.")
        seen.add(key)
        result.people_by_university.setdefault(uni.name, []).append(
            {"name": clean_name, "title": title, "fields": fields, "_source": SOURCE_TAG}
        )
        result.accepted += 1
    return result


def write_template(path: str | Path) -> Path:
    """Doldurulacak örnek CSV şablonunu yazar (Excel için BOM'lu)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(TEMPLATE_HEADER)
        writer.writerows(TEMPLATE_ROWS)
    return path
