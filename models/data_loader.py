"""JSON / CSV veri yükleyici ve doğrulayıcı (1. Üye).

Hatalı kayıtlar atlanır ve doğrulama raporuna yazılır. Veri sözleşmesinde
id, name, university, department ve en az bir fields öğesi zorunludur.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from scraper.privacy import contains_pii, scrub_text

REQUIRED_KEYS = ("id", "name", "university", "department", "fields")
TEXT_KEYS = ("id", "name", "title", "university", "department")
SCHEMA_KEYS = frozenset((*TEXT_KEYS, "fields"))
CSV_FIELD_SEP = "|"


@dataclass
class LoadedAcademic:
    """2. üyenin Academic sınıfı bulunmadığında kullanılan uyumlu yedek model."""

    id: str
    name: str
    title: str
    university: str
    department: str
    fields: set[str]


@dataclass
class LoadResult:
    academics: list = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    total_rows: int = 0
    skipped_rows: int = 0


def _make_academic(**kwargs):
    """Varsa 2. üyenin modelini kullanır; yoksa LoadedAcademic üretir."""
    try:
        from models.academic import Academic  # type: ignore
    except ModuleNotFoundError as exc:
        # Yalnızca hedef modül yoksa fallback uygula; Academic içindeki eksik
        # bağımlılıkları sessizce gizleme.
        if exc.name not in {"models.academic", "models"}:
            raise
        return LoadedAcademic(**kwargs)
    return Academic(**kwargs)


def _to_field_set(value) -> set[str]:
    """JSON listesi veya CSV pipe-ayraçlı metni alan kümesine dönüştürür."""
    if value is None:
        return set()
    if isinstance(value, str):
        values = value.split(CSV_FIELD_SEP)
    elif isinstance(value, (list, set, tuple)):
        values = value
    else:
        return set()
    return {item.strip() for item in values if isinstance(item, str) and item.strip()}


def _read_rows(path: Path, result: LoadResult) -> list[tuple[str, dict]]:
    """Dosyayı (konum etiketi, ham kayıt) çiftlerine dönüştürür."""
    suffix = path.suffix.lower()
    try:
        if suffix == ".json":
            with path.open(encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, list):
                result.errors.append("JSON kökü bir liste olmalı; dosya okunamadı.")
                return []
            return [
                (f"kayıt #{index}", item if isinstance(item, dict) else {"__bozuk__": item})
                for index, item in enumerate(data, start=1)
            ]
        if suffix == ".csv":
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    result.errors.append("CSV başlık satırı bulunamadı.")
                    return []
                reader.fieldnames = [name.strip() if isinstance(name, str) else name for name in reader.fieldnames]
                if len(reader.fieldnames) != len(set(reader.fieldnames)):
                    result.errors.append("CSV başlıklarında tekrar eden sütun adı var.")
                    return []
                missing_headers = sorted(set(REQUIRED_KEYS) - set(reader.fieldnames))
                if missing_headers:
                    result.errors.append(f"CSV zorunlu sütunları içermiyor: {', '.join(missing_headers)}")
                    return []
                rows = []
                for index, row in enumerate(reader, start=2):
                    if None in row:
                        rows.append((f"satır {index}", {"__bozuk__": "fazla sütun"}))
                    else:
                        rows.append((f"satır {index}", row))
                return rows
        result.errors.append(f"Desteklenmeyen dosya türü: {suffix or '(uzantısız)'} (yalnızca .json / .csv)")
    except FileNotFoundError:
        result.errors.append(f"Dosya bulunamadı: {path}")
    except (json.JSONDecodeError, UnicodeDecodeError, csv.Error, OSError) as exc:
        result.errors.append(f"Dosya okunamadı/bozuk: {exc}")
    return []


def _safe_scalar(value, key: str, where: str, result: LoadResult) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        raw = value.strip()
    else:
        result.errors.append(f"{where}: '{key}' metin türünde değil; kayıt atlandı.")
        return ""
    cleaned = scrub_text(raw)
    if cleaned != raw:
        result.warnings.append(f"{where}: iletişim/fotoğraf niteliğindeki metinler temizlendi.")
    return cleaned


def load_with_report(path: str | Path, report_path: str | Path | None = None) -> LoadResult:
    """JSON/CSV verisini doğrular, güvenli akademisyen nesneleri üretir ve rapor yazar.

    Satır/dosya hataları LoadResult içinde döner. Entegrasyon modelinin constructor
    hataları da ilgili satır için raporlanır; yükleme işlemi diğer satırlarla sürer.
    """
    source = Path(path)
    result = LoadResult()
    rows = _read_rows(source, result)
    result.total_rows = len(rows)
    seen_ids: set[str] = set()

    for where, raw in rows:
        errors_before = len(result.errors)
        if "__bozuk__" in raw:
            result.errors.append(f"{where}: kayıt bir nesne değil, atlandı.")
            result.skipped_rows += 1
            continue

        record = {key: value for key, value in raw.items() if key is not None}
        extra = sorted(set(record) - SCHEMA_KEYS)
        if extra:
            result.warnings.append(
                f"{where}: şemada olmayan/gizlilik riski taşıyan alanlar yok sayıldı: {', '.join(extra)}"
            )

        safe_text = {key: _safe_scalar(record.get(key), key, where, result) for key in TEXT_KEYS}
        fields_raw = record.get("fields")
        fields = _to_field_set(fields_raw)
        if fields_raw is not None and not isinstance(fields_raw, (str, list, tuple, set)):
            result.warnings.append(f"{where}: 'fields' list/string biçiminde değil; boş kabul edildi.")
        safe_fields: set[str] = set()
        removed_field = False
        for item in fields:
            if contains_pii(item):
                removed_field = True
                continue
            cleaned = scrub_text(item)
            if cleaned != item:
                removed_field = True
            if cleaned:
                safe_fields.add(cleaned)
        if removed_field:
            result.warnings.append(f"{where}: iletişim/fotoğraf niteliğindeki alan etiketleri temizlendi.")

        # _safe_scalar tür hatası eklediyse bu satırı ayrıca geçersiz say.
        if len(result.errors) > errors_before:
            result.skipped_rows += 1
            continue

        missing = [key for key in REQUIRED_KEYS if (not safe_fields if key == "fields" else not safe_text[key])]
        if missing:
            result.errors.append(
                f"{where} (id={safe_text['id'] or '?'}): zorunlu alan boş -> {', '.join(missing)}; atlandı."
            )
            result.skipped_rows += 1
            continue

        record_id = safe_text["id"]
        if record_id in seen_ids:
            result.errors.append(f"{where}: tekrar eden id '{record_id}'; atlandı.")
            result.skipped_rows += 1
            continue

        try:
            academic = _make_academic(
                id=record_id,
                name=safe_text["name"],
                title=safe_text["title"],
                university=safe_text["university"],
                department=safe_text["department"],
                fields=safe_fields,
            )
        except (TypeError, ValueError, AttributeError, ImportError) as exc:
            result.errors.append(f"{where}: Academic veri sözleşmesiyle uyumsuz ({type(exc).__name__}: {exc}); atlandı.")
            result.skipped_rows += 1
            continue

        seen_ids.add(record_id)
        result.academics.append(academic)

    target_report = Path(report_path) if report_path else source.parent / "validation_report.txt"
    _write_report(source, result, target_report)
    return result


def _write_report(source: Path, result: LoadResult, report_path: Path) -> None:
    universities = {academic.university for academic in result.academics}
    lines = [
        "DOĞRULAMA RAPORU",
        f"Tarih       : {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Kaynak      : {source}",
        f"Toplam satır: {result.total_rows} | Geçerli: {len(result.academics)} | "
        f"Atlanan satır: {result.skipped_rows} | Hata/uyarı: {len(result.errors)}/{len(result.warnings)}",
        f"Farklı üniversite sayısı: {len(universities)}"
        + (" (UYARI: minimum 30 barajının altında.)" if len(universities) < 30 else ""),
        "",
        f"--- HATALAR ({len(result.errors)}) ---",
        *(result.errors or ["Yok"]),
        "",
        f"--- UYARILAR ({len(result.warnings)}) ---",
        *(result.warnings or ["Yok"]),
    ]
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = report_path.with_suffix(report_path.suffix + ".tmp")
        temp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        temp_path.replace(report_path)
    except OSError as exc:
        print(f"[data_loader] Rapor yazılamadı: {exc}")


def load_academics(path: str | Path, report_path: str | Path | None = None) -> list:
    """Geçerli akademisyen listesini döndürür; hataları rapora yazar."""
    result = load_with_report(path, report_path)
    if result.errors:
        print(
            f"[data_loader] {result.skipped_rows} kayıt atlandı; "
            f"{len(result.errors)} doğrulama/dosya hatası var. Ayrıntı: validation_report.txt"
        )
    return result.academics
