"""Rapor için 1. Üye istatistik özeti üretir (Rapor Sorumluluğu).

Üniversite listesi, kullanılan veri toplama araçları ve temizleme istatistiklerini
data/academics.json + data/cleaning_stats.json dosyalarından okuyup
outputs/rapor_1_uye.md olarak yazar. Ağ isteği yapmaz.

Çalıştırma (proje kök dizininden): python -m scraper.report_stats
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

DATA_DIR = Path("data")
OUT_PATH = Path("outputs") / "rapor_1_uye.md"


def build_report(academics: list[dict], stats: dict) -> str:
    per_uni = Counter(a["university"] for a in academics)
    field_counts = Counter(f for a in academics for f in a["fields"])
    sources = stats.get("kaynak_turune_gore_kisi", {})
    removed = stats.get("eleme_istatistikleri", {})
    field_total = sum(len(a["fields"]) for a in academics)
    rows = "\n".join(
        f"| {i} | {uni} | {count} |"
        for i, (uni, count) in enumerate(sorted(per_uni.items()), start=1)
    )
    top_fields = "\n".join(f"| {name} | {n} |" for name, n in field_counts.most_common(10))
    single = sum(1 for n in field_counts.values() if n == 1)
    return f"""# 1. Üye Rapor Bölümü: Veri Toplama ve Temizleme

## 1. Özet

| Ölçüt | Değer |
|---|---|
| Toplam akademisyen | {len(academics)} |
| Üniversite sayısı (alt sınır: 30) | {len(per_uni)} |
| Benzersiz araştırma alanı | {len(field_counts)} |
| Akademisyen başına ortalama alan | {field_total / max(len(academics), 1):.2f} |
| Yalnızca 1 kişide görülen alan | {single} |

## 2. Kullanılan Araçlar

- **OpenAlex API** (`requests`): kurum bazlı yazar ve araştırma konusu (topic) çekme; sayfalama, tekrar deneme ve önbellek.
- **BeautifulSoup**: statik bölüm sayfalarını kazıma (robots.txt ve Crawl-delay denetimli).
- **Selenium**: dinamik (JavaScript ile yüklenen) sayfalar için yedek yöntem.
- **Normalizasyon** (`scraper/normalizer.py`): eş anlamlı yazımların tek etikete indirilmesi, yazım hatası düzeltme, genel etiket eleme.
- **Gizlilik filtresi** (`scraper/privacy.py`): beyaz liste şeması; e-posta, telefon ve fotoğraf/görsel verisi kaydedilmez.

Kaynak türüne göre kişi sayısı: {json.dumps(sources, ensure_ascii=False)}

## 3. Temizleme İstatistikleri

Elenen/birleştirilen kayıtlar: {json.dumps(removed, ensure_ascii=False) if removed else "yok"}

En sık 10 araştırma alanı:

| Alan | Akademisyen |
|---|---|
{top_fields}

## 4. Veri Çekilen Üniversiteler

| # | Üniversite | Akademisyen |
|---|---|---|
{rows}
"""


def main() -> None:
    academics = json.loads((DATA_DIR / "academics.json").read_text(encoding="utf-8"))
    stats_path = DATA_DIR / "cleaning_stats.json"
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(build_report(academics, stats), encoding="utf-8")
    print(f"Rapor özeti yazıldı: {OUT_PATH}")


if __name__ == "__main__":
    main()
