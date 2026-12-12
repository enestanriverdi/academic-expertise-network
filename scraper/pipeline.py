"""Veri toplama hattı (1. Üye).

OpenAlex + isteğe bağlı resmî bölüm sayfası -> alan normalizasyonu -> gizlilik
filtresi -> kişi tekilleştirme -> JSON/CSV + doğrulama/temizleme raporları.

Çalıştırma proje kök dizininden yapılmalıdır: python -m scraper.pipeline
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import unicodedata
from collections import Counter
from pathlib import Path

from models.data_loader import CSV_FIELD_SEP, load_with_report
from scraper.manual_import import read_manual_csv, write_template
from scraper.normalizer import normalize_fields, split_free_text
from scraper.openalex_client import OpenAlexClient, OpenAlexError
from scraper.privacy import scrub_record
from scraper.uni_crawler import DepartmentCrawler, split_title
from scraper.universities_config import University, get_universities, validate_universities

log = logging.getLogger("pipeline")
DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "raw"
CACHE_SCHEMA_VERSION = 2
PUBLIC_FIELDS = ("id", "name", "title", "university", "department", "fields")


def _name_key(name: str) -> str:
    """Aksan ve noktalama farklarını kaldırırken Unicode harfleri korur."""
    normalized = unicodedata.normalize("NFKD", str(name).replace("İ", "I").replace("ı", "i"))
    normalized = "".join(char for char in normalized if not unicodedata.combining(char)).casefold()
    return " ".join("".join(char if char.isalnum() else " " for char in normalized).split())


def _cache_query(args) -> dict:
    return {
        "max_authors": int(getattr(args, "max_per_uni", 60)),
        "max_fields": int(getattr(args, "max_fields", 5)),
        "min_works": int(getattr(args, "min_works", 5)),
        "topic_level": getattr(args, "topic_level", "topic"),
        "computer_science_only": True,
    }


def _write_json_atomic(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def collect_openalex(uni: University, client: OpenAlexClient, args) -> list[dict]:
    """Sorgu parametreleriyle uyumlu önbellekten veya OpenAlex'ten yazarları alır."""
    cache = RAW_DIR / f"openalex_{uni.slug}.json"
    refresh = bool(getattr(args, "refresh", False))
    query = _cache_query(args)
    configured_id = uni.openalex_id

    if cache.exists() and not refresh:
        try:
            cached = json.loads(cache.read_text(encoding="utf-8"))
            if (
                isinstance(cached, dict)
                and cached.get("schema_version") == CACHE_SCHEMA_VERSION
                and cached.get("university") == uni.name
                and cached.get("openalex_name") == uni.openalex_name
                and cached.get("query") == query
                and isinstance(cached.get("institution_id"), str)
                and cached.get("institution_id")
                and (not configured_id or cached.get("institution_id") == configured_id)
                and isinstance(cached.get("records"), list)
                and all(isinstance(item, dict) for item in cached["records"])
            ):
                log.debug("%s: sorgu parametreleri uyumlu önbellek kullanılıyor (%d kayıt).", uni.name, len(cached["records"]))
                return cached["records"]
            log.info("%s: önbellek eski/uyumsuz; yeni sorgu yapılacak.", uni.name)
        except (OSError, json.JSONDecodeError) as exc:
            log.warning("%s: önbellek okunamadı (%s); yeniden indirilecek.", uni.name, exc)

    institution_id = configured_id
    institution_display_name = uni.openalex_name
    if not institution_id:
        resolved = client.resolve_institution(uni.openalex_name)
        if not resolved:
            log.warning("%s: OpenAlex'te güvenilir kurum eşleşmesi bulunamadı.", uni.name)
            return []
        institution_id, institution_display_name = resolved

    authors = client.fetch_authors(
        institution_id,
        max_authors=query["max_authors"],
        max_fields=query["max_fields"],
        min_works=query["min_works"],
        topic_level=query["topic_level"],
    )
    payload = {
        "schema_version": CACHE_SCHEMA_VERSION,
        "university": uni.name,
        "openalex_name": uni.openalex_name,
        "institution_id": institution_id,
        "institution_display_name": institution_display_name,
        "query": query,
        "records": authors,
    }
    _write_json_atomic(cache, payload)
    return authors


def _as_text_list(value) -> list[str]:
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, (list, tuple, set)):
        values = value
    else:
        return []
    return [item.strip() for item in values if isinstance(item, str) and item.strip()]


def build_records(uni: University, oa_authors: list[dict], web_people: list[dict]) -> list[dict]:
    """OpenAlex ve web kişilerini güvenli kimlik anahtarıyla birleştirir.

    OpenAlex ID'si olan iki farklı kişi aynı ada sahip olsa bile birleştirilmez.
    Web kaydı, aynı isim için tek bir OpenAlex adayı varsa o kayda eklenir;
    birden fazla aday varsa belirsiz eşleştirme yapılmaz.
    """
    merged: dict[str, dict] = {}
    name_to_keys: dict[str, set[str]] = {}

    def new_entry(person_name: str) -> dict:
        return {
            "name": person_name,
            "title": "",
            "fields": [],
            "_sources": set(),
            "_openalex_ids": set(),
        }

    for author in oa_authors:
        if not isinstance(author, dict):
            continue
        person_name = str(author.get("name") or "").strip()
        name_key = _name_key(person_name)
        if not name_key:
            continue
        author_id = str(author.get("openalex_id") or "").strip()
        merge_key = f"openalex:{author_id}" if author_id else f"name:{name_key}"
        entry = merged.setdefault(merge_key, new_entry(person_name))
        entry["fields"].extend(_as_text_list(author.get("fields")))
        entry["_sources"].add("openalex")
        if author_id:
            entry["_openalex_ids"].add(author_id)
        name_to_keys.setdefault(name_key, set()).add(merge_key)

    for person in web_people:
        if not isinstance(person, dict):
            continue
        person_name = str(person.get("name") or "").strip()
        name_key = _name_key(person_name)
        if not name_key:
            continue
        candidates = name_to_keys.get(name_key, set())
        if len(candidates) == 1:
            merge_key = next(iter(candidates))
        elif len(candidates) > 1:
            # Aynı ada sahip birden fazla OpenAlex profili varsa web verisini
            # bunlardan birine keyfî biçimde bağlama.
            merge_key = f"website:{name_key}"
        else:
            merge_key = f"name:{name_key}"
        entry = merged.setdefault(merge_key, new_entry(person_name))
        entry["title"] = entry["title"] or str(person.get("title") or "").strip()
        entry["fields"].extend(split_free_text(_as_text_list(person.get("fields"))))
        entry["_sources"].add(str(person.get("_source") or "department_website"))

    records = []
    for entry in merged.values():
        parsed_title, clean_name = split_title(entry["name"])
        fields = normalize_fields(entry["fields"])
        if not fields:
            continue
        records.append({
            "name": clean_name or entry["name"],
            "title": entry["title"] or parsed_title,
            "university": uni.name,
            "department": uni.department,
            "fields": fields,
            "_sources": sorted(entry["_sources"]),
            "_openalex_ids": sorted(entry["_openalex_ids"]),
        })
    return records


def finalize(records: list[dict]) -> tuple[list[dict], Counter]:
    """PII temizliği, boş kayıt eleme, tekilleştirme ve kararlı ID ataması."""
    stats: Counter = Counter()
    unique: dict[tuple[str, str], dict] = {}
    for record in records:
        clean = scrub_record(record)
        if not clean.get("name") or not clean.get("fields"):
            stats["bos_alan_veya_ad_elendi"] += 1
            continue
        openalex_ids = sorted(set(record.get("_openalex_ids", [])))
        identity = f"openalex:{'|'.join(openalex_ids)}" if openalex_ids else f"name:{_name_key(clean['name'])}"
        key = (identity, clean["university"])
        provenance = {
            "sources": sorted(set(record.get("_sources", []))),
            "openalex_ids": sorted(set(record.get("_openalex_ids", []))),
        }
        if key in unique:
            stats["tekrar_birlestirildi"] += 1
            target = unique[key]
            for field_name in clean["fields"]:
                if field_name not in target["fields"]:
                    target["fields"].append(field_name)
            target["_provenance"]["sources"] = sorted(
                set(target["_provenance"]["sources"]) | set(provenance["sources"])
            )
            target["_provenance"]["openalex_ids"] = sorted(
                set(target["_provenance"]["openalex_ids"]) | set(provenance["openalex_ids"])
            )
            if not target["title"] and clean.get("title"):
                target["title"] = clean["title"]
        else:
            clean["_provenance"] = provenance
            unique[key] = clean

    final = sorted(
        unique.values(),
        key=lambda item: (
            item["university"],
            item["name"].casefold(),
            tuple(item["_provenance"]["openalex_ids"]),
        ),
    )
    for index, record in enumerate(final, start=1):
        record["id"] = f"AC_{index:03d}"
    ordered = [
        {**{key: record.get(key, []) if key == "fields" else record.get(key, "") for key in PUBLIC_FIELDS},
         "_provenance": record["_provenance"]}
        for record in final
    ]
    return ordered, stats


def save_outputs(records: list[dict], out_dir: Path | None = None) -> None:
    """Veri sözleşmesini değiştirmeden JSON ve CSV çıktısını atomik yazar."""
    out_dir = out_dir or DATA_DIR
    public_records = [{key: record[key] for key in PUBLIC_FIELDS} for record in records]
    _write_json_atomic(out_dir / "academics.json", public_records)

    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "academics.csv"
    temp_path = csv_path.with_suffix(csv_path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(PUBLIC_FIELDS)
        for record in public_records:
            writer.writerow([
                record["id"], record["name"], record["title"], record["university"],
                record["department"], CSV_FIELD_SEP.join(record["fields"]),
            ])
    temp_path.replace(csv_path)


def write_stats(
    records: list[dict],
    per_uni_source: dict,
    dropped: Counter,
    out_dir: Path | None = None,
) -> dict:
    """Temizleme istatistikleri ve kaynak kökeni sidecar dosyasını üretir."""
    out_dir = out_dir or DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    uni_counts = Counter(record["university"] for record in records)
    field_counts = Counter(field for record in records for field in record["fields"])
    source_counts = Counter(source for record in records for source in record.get("_provenance", {}).get("sources", []))
    stats = {
        "toplam_akademisyen": len(records),
        "universite_sayisi": len(uni_counts),
        "benzersiz_alan_sayisi": len(field_counts),
        "ortalama_alan_sayisi": round(sum(len(record["fields"]) for record in records) / max(len(records), 1), 2),
        "universite_basina_kisi": dict(uni_counts.most_common()),
        "en_sik_20_alan": dict(field_counts.most_common(20)),
        "kaynak_ozeti": per_uni_source,
        "kaynak_turune_gore_kisi": dict(source_counts),
        "eleme_istatistikleri": dict(dropped),
    }
    _write_json_atomic(out_dir / "cleaning_stats.json", stats)
    provenance = {
        record["id"]: record.get("_provenance", {"sources": [], "openalex_ids": []})
        for record in records
    }
    _write_json_atomic(out_dir / "record_provenance.json", provenance)
    return stats



def verify_openalex_institutions(client: OpenAlexClient, universities: list[University], out_dir: Path | None = None) -> tuple[list[dict], bool]:
    """OpenAlex kurum adlarını canlı çözer ve sabit ID'lerle karşılaştırır.

    Bu denetim veri toplamaz; yalnızca kurum eşleşmelerini kontrol edip JSON raporu yazar.
    Ağ/API hataları kurum bazında raporlanır ve diğer kurumların kontrolünü durdurmaz.
    """
    audit: list[dict] = []
    all_ok = True
    for university in universities:
        item = {
            "university": university.name,
            "openalex_name": university.openalex_name,
            "configured_id": university.openalex_id,
            "resolved_id": None,
            "resolved_display_name": None,
            "status": "unresolved",
            "error": None,
        }
        try:
            resolved = client.resolve_institution(university.openalex_name)
            if resolved:
                resolved_id, display_name = resolved
                item["resolved_id"] = resolved_id
                item["resolved_display_name"] = display_name
                if university.openalex_id:
                    item["status"] = "id_match" if resolved_id == university.openalex_id else "id_mismatch"
                else:
                    item["status"] = "resolved_unpinned"
            else:
                item["status"] = "not_found"
        except Exception as exc:  # tek kurumun ağ/API hatası tüm denetimi durdurmasın
            item["status"] = "api_error"
            item["error"] = f"{type(exc).__name__}: {exc}"
        if item["status"] not in {"id_match", "resolved_unpinned"}:
            all_ok = False
        audit.append(item)

    destination = out_dir or DATA_DIR
    _write_json_atomic(destination / "openalex_institution_audit.json", {
        "checked_universities": len(universities),
        "verified_pinned_ids": sum(row["status"] == "id_match" for row in audit),
        "resolved_unpinned_ids": sum(row["status"] == "resolved_unpinned" for row in audit),
        "failures": sum(row["status"] not in {"id_match", "resolved_unpinned"} for row in audit),
        "results": audit,
    })
    return audit, all_ok

def check_crawlers(universities: list[University], out_dir: Path | None = None) -> int:
    """Seçicisi tanımlı her üniversiteyi canlı dener; kapsama oranlarını JSON'a yazar.

    Çıkış kodu: 0 = hepsi kişi döndürdü, 1 = en az biri 0 kişi döndürdü / hata verdi,
    3 = hiç crawler yapılandırması yok.
    """
    configured = [u for u in universities if u.dept_url and u.selectors]
    if not configured:
        print("Yapılandırılmış crawler yok. Seçici bulmak için: python -m scraper.selector_finder --help")
        return 3
    crawler = DepartmentCrawler()
    rows, failed = [], False
    for uni in configured:
        people = crawler.crawl(uni)
        n = len(people)
        row = {
            "university": uni.name, "url": uni.dept_url, "dynamic": uni.dynamic, "people": n,
            "with_title_pct": round(100 * sum(bool(p["title"]) for p in people) / n, 1) if n else 0.0,
            "with_fields_pct": round(100 * sum(bool(p["fields"]) for p in people) / n, 1) if n else 0.0,
            "sample": [p["name"] for p in people[:3]],
            "status": "ok" if n else "no_people",
        }
        failed = failed or not n
        rows.append(row)
        print(f"{row['status']:10} {uni.name}: {n} kişi (unvan %{row['with_title_pct']}, alan %{row['with_fields_pct']})")
    _write_json_atomic((out_dir or DATA_DIR) / "crawler_audit.json", {"configured": len(configured), "results": rows})
    return 1 if failed else 0


def run(args) -> int:
    max_per_uni = int(getattr(args, "max_per_uni", 60))
    max_fields = int(getattr(args, "max_fields", 5))
    min_works = int(getattr(args, "min_works", 5))
    limit = int(getattr(args, "limit_universities", 0))
    if max_per_uni <= 0 or max_fields <= 0 or min_works < 0 or limit < 0:
        log.error("--max-per-uni/--max-fields pozitif, --min-works/--limit-universities sıfır veya pozitif olmalıdır.")
        return 2

    universities = get_universities()
    selected = universities[:limit] if limit else universities
    crawler = DepartmentCrawler() if getattr(args, "use_crawler", False) else None
    if crawler:
        configured = sum(bool(uni.dept_url and uni.selectors) for uni in selected)
        if configured == 0:
            log.warning("--use-crawler etkin ancak seçili üniversitelerde doğrulanmış URL/seçici yok; web kazıması yapılmayacak.")
        elif configured < len(selected):
            log.warning("Web kazıma yalnızca %d/%d seçili üniversite için yapılandırılmış.", configured, len(selected))

    manual_people: dict[str, list[dict]] = {}
    import_path = getattr(args, "import_csv", None)
    if import_path:
        imported = read_manual_csv(import_path, selected)
        manual_people = imported.people_by_university
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / "manual_import_report.txt").write_text(imported.report(), encoding="utf-8")
        print(f"Elle içe aktarma: {imported.accepted} satır kabul, {len(imported.rejected)} reddedildi "
              f"(data/manual_import_report.txt)")

    client = OpenAlexClient()
    all_records: list[dict] = []
    source_summary: dict[str, dict] = {}
    for university in selected:
        try:
            openalex_people = collect_openalex(university, client, args)
        except (OpenAlexError, OSError, ValueError) as exc:
            log.error("%s: OpenAlex verisi alınamadı; web kaynağı varsa onunla devam edilecek: %s", university.name, exc)
            openalex_people = []
        web_people = crawler.crawl(university) if crawler else []
        web_people = web_people + manual_people.get(university.name, [])
        records = build_records(university, openalex_people, web_people)
        source_summary[university.name] = {
            "openalex": len(openalex_people),
            "web": len(web_people) - len(manual_people.get(university.name, [])),
            "manual_csv": len(manual_people.get(university.name, [])),
            "birlesik_kayit": len(records),
        }
        all_records.extend(records)
        log.info("%s: %d birleştirilmiş aday kayıt", university.name, len(records))

    final, dropped = finalize(all_records)
    if not final:
        log.error("Hiç geçerli kayıt üretilemedi. Ağ erişimini, OpenAlex kurum eşleşmelerini ve kaynak verileri kontrol edin.")
        return 1

    save_outputs(final)
    stats = write_stats(final, source_summary, dropped)
    validation = load_with_report(DATA_DIR / "academics.json")
    print(
        f"\nTamamlandı: {stats['toplam_akademisyen']} akademisyen, "
        f"{stats['universite_sayisi']} üniversite, {stats['benzersiz_alan_sayisi']} benzersiz alan."
    )
    print(
        f"Doğrulama: {len(validation.academics)} geçerli, {validation.skipped_rows} atlanan "
        f"(data/validation_report.txt)"
    )
    if stats["universite_sayisi"] < 30:
        if limit:
            print(f"UYARI: Test amacıyla yalnızca {limit} üniversite seçildi; 30 üniversite kapsamı bu çalıştırmada ölçülmedi.")
        else:
            print(
                f"UYARI: Geçerli kaydı bulunan üniversite sayısı {stats['universite_sayisi']}; "
                "hedef en az 30. --max-per-uni değerini artırmak üniversite sayısını artırmaz."
            )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Akademik Uzmanlık Ağı veri toplama hattı")
    parser.add_argument("--max-per-uni", type=int, default=60, help="Üniversite başına en fazla akademisyen")
    parser.add_argument("--max-fields", type=int, default=5, help="Akademisyen başına en fazla araştırma alanı")
    parser.add_argument("--min-works", type=int, default=5, help="OpenAlex minimum yayın sayısı eşiği")
    parser.add_argument("--topic-level", choices=["topic", "subfield"], default="topic")
    parser.add_argument("--limit-universities", type=int, default=0, help="Test için ilk N üniversite; 0=tümü")
    parser.add_argument("--use-crawler", action="store_true", help="Yapılandırılmış resmî bölüm sayfalarını da tara")
    parser.add_argument("--refresh", action="store_true", help="OpenAlex önbelleğini yok say ve yeniden çek")
    parser.add_argument("--check-config", action="store_true", help="Üniversite yapılandırmasını ağ isteği yapmadan denetle")
    parser.add_argument("--verify-openalex", action="store_true", help="40 kurumun OpenAlex eşleşmesini canlı API ile denetle ve JSON raporu yaz")
    parser.add_argument("--import-csv", metavar="DOSYA", help="Elle hazırlanmış kadro CSV'sini (unvan/alan) veriye ekle")
    parser.add_argument("--write-import-template", metavar="DOSYA", nargs="?", const="data/manual_import_template.csv",
                        help="Elle içe aktarma için örnek CSV şablonu yaz ve çık")
    parser.add_argument("--check-crawler", action="store_true",
                        help="Yapılandırılmış crawler'ları canlı dener, data/crawler_audit.json yazar (internet gerekir)")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    if args.write_import_template:
        print(f"Şablon yazıldı: {write_template(args.write_import_template)}")
        raise SystemExit(0)
    if args.check_crawler:
        raise SystemExit(check_crawlers(get_universities()))
    if args.verify_openalex:
        audit, success = verify_openalex_institutions(OpenAlexClient(), get_universities())
        counts = Counter(row["status"] for row in audit)
        print(f"OpenAlex kurum denetimi: {len(audit)} kurum")
        for status, count in sorted(counts.items()):
            print(f"  {status}: {count}")
        print("Rapor: data/openalex_institution_audit.json")
        raise SystemExit(0 if success else 1)
    if args.check_config:
        universities = get_universities()
        errors = validate_universities(universities)
        crawler_count = sum(bool(item.dept_url and item.selectors) for item in universities)
        pinned_count = sum(bool(item.openalex_id) for item in universities)
        print(f"Üniversite yapılandırması: {len(universities)} kayıt")
        print(f"Sabit OpenAlex kurum ID: {pinned_count}/{len(universities)}")
        print(f"Ad üzerinden çözümlenecek kurum: {len(universities) - pinned_count}")
        print(f"Resmî bölüm crawler yapılandırması: {crawler_count}/{len(universities)}")
        if errors:
            for error in errors:
                print(f"HATA: {error}")
            raise SystemExit(1)
        print("Statik yapılandırma denetimi başarılı. OpenAlex kurum eşleşmeleri ve URL erişimleri bu kontrolün kapsamı dışındadır.")
        raise SystemExit(0)
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
