"""
Veri toplama hattı (1. Üye):
  OpenAlex (+ opsiyonel bölüm sayfası crawler'ı) -> normalize -> gizlilik filtresi
  -> tekilleştirme -> data/academics.json + data/academics.csv + doğrulama raporu

Çalıştırma (proje kökünden):
    python -m scraper.pipeline                         # tüm üniversiteler
    python -m scraper.pipeline --max-per-uni 40 --topic-level subfield
    python -m scraper.pipeline --use-crawler           # dept_url tanımlı üniversitelerde web sayfası da
    python -m scraper.pipeline --refresh               # önbelleği (data/raw) yok say, yeniden çek
Ham OpenAlex çıktıları data/raw/ altında önbelleklenir (git'e girmez); kesintiden sonra kaldığı yerden devam eder.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import unicodedata
from collections import Counter
from pathlib import Path

from models.data_loader import CSV_FIELD_SEP, load_with_report
from scraper.normalizer import normalize_fields
from scraper.openalex_client import OpenAlexClient, OpenAlexError
from scraper.privacy import scrub_record
from scraper.uni_crawler import DepartmentCrawler, split_title
from scraper.universities_config import University, get_universities

log = logging.getLogger("pipeline")
DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "raw"


def _name_key(name: str) -> str:
    name = unicodedata.normalize("NFKD", name.replace("İ", "I").replace("ı", "i"))
    name = "".join(c for c in name if not unicodedata.combining(c)).casefold()
    return re.sub(r"[^a-z ]", "", name).strip()


def collect_openalex(uni: University, client: OpenAlexClient, args) -> list[dict]:
    """Önbellekten ya da OpenAlex'ten bir üniversitenin ham yazar listesini döndürür."""
    cache = RAW_DIR / f"openalex_{uni.slug}.json"
    refresh = bool(getattr(args, "refresh", False))
    inst_id = uni.openalex_id

    if cache.exists() and not refresh:
        try:
            cached = json.loads(cache.read_text(encoding="utf-8"))
            # Önceki sürümün liste biçimindeki önbelleği de okunabilir.
            if isinstance(cached, list):
                if all(isinstance(item, dict) for item in cached):
                    log.debug("%s: eski biçimli önbellek kullanılıyor.", uni.name)
                    return cached
            elif isinstance(cached, dict) and cached.get("schema_version") == 1:
                cached_records = cached.get("records")
                cached_inst_id = cached.get("institution_id")
                if isinstance(cached_records, list) and all(isinstance(item, dict) for item in cached_records):
                    if not inst_id or not cached_inst_id or cached_inst_id == inst_id:
                        log.debug("%s: önbellek kullanılıyor (%d kayıt).", uni.name, len(cached_records))
                        return cached_records
            log.warning("%s: önbellek biçimi geçersiz; yeniden indirilecek.", uni.name)
        except (OSError, json.JSONDecodeError) as exc:
            log.warning("%s: önbellek okunamadı (%s); yeniden indirilecek.", uni.name, exc)

    if not inst_id:
        resolved = client.resolve_institution(uni.openalex_name)
        if not resolved:
            log.warning("%s: OpenAlex'te güvenilir kurum eşleşmesi bulunamadı.", uni.name)
            return []
        inst_id = resolved[0]

    authors = client.fetch_authors(
        inst_id,
        max_authors=int(getattr(args, "max_per_uni", 60)),
        max_fields=int(getattr(args, "max_fields", 5)),
        topic_level=getattr(args, "topic_level", "topic"),
    )
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, "university": uni.name, "institution_id": inst_id, "records": authors}
    temp_cache = cache.with_suffix(cache.suffix + ".tmp")
    temp_cache.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp_cache.replace(cache)
    return authors


def build_records(uni: University, oa_authors: list[dict], web_people: list[dict]) -> list[dict]:
    """Bir üniversite için ham verileri birleştirip normalize edilmiş kayıtlar üretir."""
    merged: dict[str, dict] = {}
    for a in oa_authors:
        if not isinstance(a, dict) or not str(a.get("name") or "").strip():
            continue
        key = _name_key(str(a["name"]))
        if not key:
            continue
        raw_fields = a.get("fields", [])
        if isinstance(raw_fields, str):
            raw_fields = [raw_fields]
        elif not isinstance(raw_fields, (list, tuple, set)):
            raw_fields = []
        entry = merged.setdefault(key, {"name": str(a["name"]).strip(), "title": "", "fields": []})
        entry["fields"].extend(str(value) for value in raw_fields if isinstance(value, str))
    for p in web_people:                      # web sayfası: unvanı tamamlar, yeni kişi ekler, alanları birleştirir
        if not isinstance(p, dict) or not str(p.get("name") or "").strip():
            continue
        person_name = str(p["name"]).strip()
        key = _name_key(person_name)
        if not key:
            continue
        entry = merged.setdefault(key, {"name": person_name, "title": "", "fields": []})
        entry["title"] = entry["title"] or p.get("title", "")
        web_fields = p.get("fields", [])
        if isinstance(web_fields, str):
            web_fields = [web_fields]
        if isinstance(web_fields, (list, tuple, set)):
            entry["fields"].extend(str(value) for value in web_fields if isinstance(value, str))
    records = []
    for entry in merged.values():
        title, clean_name = split_title(entry["name"])
        records.append({
            "name": clean_name or entry["name"],
            "title": entry["title"] or title,
            "university": uni.name,
            "department": uni.department,
            "fields": normalize_fields(entry["fields"]),
        })
    return records


def finalize(records: list[dict]) -> tuple[list[dict], Counter]:
    """Gizlilik filtresi, boş alanlıları eleme, tekilleştirme ve id atama."""
    stats: Counter = Counter()
    unique: dict[tuple[str, str], dict] = {}
    for rec in records:
        clean = scrub_record(rec)
        if not clean.get("name") or not clean.get("fields"):
            stats["bos_alan_veya_ad_elendi"] += 1
            continue
        key = (_name_key(clean["name"]), clean["university"])
        if key in unique:
            stats["tekrar_birlestirildi"] += 1
            for f in clean["fields"]:
                if f not in unique[key]["fields"]:
                    unique[key]["fields"].append(f)
        else:
            unique[key] = clean
    final = sorted(unique.values(), key=lambda r: (r["university"], r["name"]))
    for i, rec in enumerate(final, start=1):
        rec["id"] = f"AC_{i:03d}"
    ordered = [{k: r[k] for k in ("id", "name", "title", "university", "department", "fields")} for r in final]
    return ordered, stats


def save_outputs(records: list[dict], out_dir: Path | None = None) -> None:
    """JSON ve CSV dosyalarını geçici dosyaya yazıp güvenli biçimde değiştirir."""
    out_dir = out_dir or DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "academics.json"
    json_tmp = json_path.with_suffix(".json.tmp")
    json_tmp.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    json_tmp.replace(json_path)

    csv_path = out_dir / "academics.csv"
    csv_tmp = csv_path.with_suffix(".csv.tmp")
    with open(csv_tmp, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "name", "title", "university", "department", "fields"])
        for r in records:
            writer.writerow([r["id"], r["name"], r["title"], r["university"], r["department"],
                             CSV_FIELD_SEP.join(r["fields"])])
    csv_tmp.replace(csv_path)


def write_stats(records: list[dict], per_uni_source: dict, dropped: Counter, out_dir: Path | None = None) -> dict:
    """Rapor için temizleme istatistikleri (data/cleaning_stats.json)."""
    out_dir = out_dir or DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    uni_counts = Counter(r["university"] for r in records)
    field_counts = Counter(f for r in records for f in r["fields"])
    stats = {
        "toplam_akademisyen": len(records),
        "universite_sayisi": len(uni_counts),
        "benzersiz_alan_sayisi": len(field_counts),
        "ortalama_alan_sayisi": round(sum(len(r["fields"]) for r in records) / max(len(records), 1), 2),
        "universite_basina_kisi": dict(uni_counts.most_common()),
        "en_sik_20_alan": dict(field_counts.most_common(20)),
        "kaynak_ozeti": per_uni_source,
        "eleme_istatistikleri": dict(dropped),
    }
    (out_dir / "cleaning_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    return stats


def run(args) -> int:
    max_per_uni = int(getattr(args, "max_per_uni", 60))
    max_fields = int(getattr(args, "max_fields", 5))
    limit = int(getattr(args, "limit_universities", 0))
    if max_per_uni <= 0 or max_fields <= 0 or limit < 0:
        log.error("--max-per-uni ve --max-fields pozitif, --limit-universities sıfır veya pozitif olmalıdır.")
        return 2

    client = OpenAlexClient()
    crawler = DepartmentCrawler() if getattr(args, "use_crawler", False) else None
    unis = get_universities()[:limit or None]
    if crawler:
        configured = sum(bool(u.dept_url and u.selectors) for u in unis)
        if configured == 0:
            log.warning("--use-crawler etkin ancak universities_config.py içinde dept_url/selectors tanımlı üniversite yok. Web kazıma yapılmayacak.")
        elif configured < len(unis):
            log.warning("Web kazıma yalnızca %d/%d üniversite için yapılandırılmış.", configured, len(unis))
    all_records: list[dict] = []
    source_summary: dict[str, dict] = {}

    for uni in unis:
        try:
            oa = collect_openalex(uni, client, args)
        except (OpenAlexError, OSError, ValueError) as exc:
            log.error("%s: OpenAlex hatası, atlandı: %s", uni.name, exc)
            oa = []
        web = crawler.crawl(uni) if crawler else []
        recs = build_records(uni, oa, web)
        source_summary[uni.name] = {"openalex": len(oa), "web": len(web), "kayit": len(recs)}
        all_records.extend(recs)
        log.info("%s: %d kayıt", uni.name, len(recs))

    final, dropped = finalize(all_records)
    if not final:
        log.error("Hiç kayıt üretilemedi (ağ erişimi / OpenAlex yanıtını kontrol edin).")
        return 1
    save_outputs(final)
    stats = write_stats(final, source_summary, dropped)
    result = load_with_report(DATA_DIR / "academics.json")      # çıktıyı kendi yükleyicimizle doğrula
    print(f"\nTamamlandı: {stats['toplam_akademisyen']} akademisyen, {stats['universite_sayisi']} üniversite, "
          f"{stats['benzersiz_alan_sayisi']} benzersiz alan.")
    print(f"Doğrulama: {len(result.academics)} geçerli, {len(result.errors)} hatalı (data/validation_report.txt)")
    if stats["universite_sayisi"] < 30:
        print("UYARI: 30 üniversite barajının altındasınız! --max-per-uni / config'i kontrol edin.")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Akademik Uzmanlık Ağı veri toplama hattı")
    ap.add_argument("--max-per-uni", type=int, default=60, help="Üniversite başına en fazla akademisyen")
    ap.add_argument("--max-fields", type=int, default=5, help="Akademisyen başına en fazla alan")
    ap.add_argument("--topic-level", choices=["topic", "subfield"], default="topic")
    ap.add_argument("--limit-universities", type=int, default=0, help="Test için ilk N üniversite")
    ap.add_argument("--use-crawler", action="store_true", help="dept_url tanımlı üniversitelerde web sayfasını da kazı")
    ap.add_argument("--refresh", action="store_true", help="Önbelleği yok say")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
