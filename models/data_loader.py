"""
JSON / CSV veri yükleyici ve doğrulayıcı (1. Üye).

Hatalı veya eksik satırlar programı çökertmez; atlanır ve validation_report.txt'ye yazılır.
  - Hata (kayıt atlanır): id/name/university boş, fields boş, tekrar eden id, bozuk satır
  - Uyarı (kayıt alınır): department boş, şemada olmayan/gizli anahtar (email, phone, photo...)

Kullanım:
    from models.data_loader import load_academics
    academics = load_academics("data/academics.json")
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

REQUIRED_KEYS = ("id", "name", "university", "fields")
SCHEMA_KEYS = {"id", "name", "title", "university", "department", "fields"}
CSV_FIELD_SEP = "|"


@dataclass
class LoadedAcademic:
    """models/academic.py (2. Üye) yoksa kullanılan, veri sözleşmesiyle birebir uyumlu model."""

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


def _make_academic(**kwargs):
    """2. Üyenin Academic sınıfı varsa onu, yoksa yedek sınıfı kullanır."""
    try:
        from models.academic import Academic  # type: ignore
        return Academic(**kwargs)
    except (ImportError, TypeError):
        return LoadedAcademic(**kwargs)


def _to_field_set(value) -> set[str]:
    if value is None:
        return set()
    if isinstance(value, str):
        value = value.split(CSV_FIELD_SEP)
    if not isinstance(value, (list, set, tuple)):
        return set()
    return {str(v).strip() for v in value if isinstance(v, str) and v.strip()}


def _read_rows(path: Path, result: LoadResult) -> list[tuple[str, dict]]:
    """Dosyayı (konum_etiketi, ham_kayıt) çiftlerine çevirir."""
    suffix = path.suffix.lower()
    try:
        if suffix == ".json":
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                result.errors.append("JSON kökü bir liste olmalı; dosya okunamadı.")
                return []
            return [(f"kayıt #{i + 1}", item if isinstance(item, dict) else {"__bozuk__": item})
                    for i, item in enumerate(data)]
        if suffix == ".csv":
            with open(path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    result.errors.append("CSV başlık satırı bulunamadı.")
                    return []
                return [(f"satır {i}", row) for i, row in enumerate(reader, start=2)]
        result.errors.append(f"Desteklenmeyen dosya türü: {suffix} (yalnızca .json / .csv)")
    except FileNotFoundError:
        result.errors.append(f"Dosya bulunamadı: {path}")
    except (json.JSONDecodeError, UnicodeDecodeError, csv.Error, OSError) as exc:
        result.errors.append(f"Dosya okunamadı/bozuk: {exc}")
    return []


def load_with_report(path: str | Path, report_path: str | Path | None = None) -> LoadResult:
    """Doğrulayarak yükler ve rapor dosyasını yazar. Asla istisna fırlatmaz."""
    path = Path(path)
    result = LoadResult()
    rows = _read_rows(path, result)
    result.total_rows = len(rows)
    seen_ids: set[str] = set()

    for where, raw in rows:
        if "__bozuk__" in raw:
            result.errors.append(f"{where}: kayıt bir nesne değil, atlandı.")
            continue
        record = {k: (v.strip() if isinstance(v, str) else v) for k, v in raw.items() if k is not None}

        extra = sorted(set(record) - SCHEMA_KEYS)
        if extra:
            result.warnings.append(f"{where}: şemada olmayan/gizlilik riski taşıyan alanlar yok sayıldı: {', '.join(extra)}")

        fields = _to_field_set(record.get("fields"))
        missing = [k for k in ("id", "name", "university") if not str(record.get(k) or "").strip()]
        if not fields:
            missing.append("fields")
        if missing:
            result.errors.append(f"{where} (id={record.get('id') or '?'}): zorunlu alan boş -> {', '.join(missing)}; atlandı.")
            continue
        if record["id"] in seen_ids:
            result.errors.append(f"{where}: tekrar eden id '{record['id']}'; atlandı.")
            continue
        seen_ids.add(record["id"])

        department = str(record.get("department") or "").strip()
        if not department:
            result.warnings.append(f"{where} (id={record['id']}): department boş.")

        result.academics.append(_make_academic(
            id=record["id"], name=record["name"], title=str(record.get("title") or ""),
            university=record["university"], department=department, fields=fields,
        ))

    _write_report(path, result, Path(report_path) if report_path else path.parent / "validation_report.txt")
    return result


def _write_report(source: Path, result: LoadResult, report_path: Path) -> None:
    universities = {a.university for a in result.academics}
    lines = [
        "DOĞRULAMA RAPORU",
        f"Tarih      : {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Kaynak     : {source}",
        f"Toplam kayıt: {result.total_rows} | Geçerli: {len(result.academics)} | "
        f"Atlanan: {len(result.errors)} | Uyarı: {len(result.warnings)}",
        f"Farklı üniversite sayısı: {len(universities)}"
        + ("  (UYARI: minimum 30 barajının altında!)" if len(universities) < 30 else ""),
        "", f"--- HATALAR ({len(result.errors)}) ---", *(result.errors or ["Yok"]),
        "", f"--- UYARILAR ({len(result.warnings)}) ---", *(result.warnings or ["Yok"]),
    ]
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"[data_loader] Rapor yazılamadı: {exc}")


def load_academics(path: str | Path, report_path: str | Path | None = None) -> list:
    """main.py'nin kullandığı ana giriş: geçerli akademisyen listesini döndürür."""
    result = load_with_report(path, report_path)
    if result.errors:
        print(f"[data_loader] {len(result.errors)} hatalı/eksik kayıt atlandı. Ayrıntı: validation_report.txt")
    return result.academics
