"""
Performans Kıyaslama Modülü (Madde 4.4)
Sorumlu: 3. Üye (feature/analytics-ui)
"""

from __future__ import annotations

import csv
import os
import random
import time
from dataclasses import dataclass
from typing import Sequence

from analytics.advanced_queries import AcademicProtocol, compute_jaccard_similarity


@dataclass
class BenchmarkRecord:
    dataset_label: str
    academic_count: int
    field_count: int
    all_pairs_comparisons: int
    inverted_index_candidates: int
    similar_pairs_found: int
    all_pairs_ms: float
    inverted_index_ms: float
    speedup_ratio: float
    results_identical: bool


def compute_similarities_all_pairs(
    academics: Sequence[AcademicProtocol],
) -> tuple[dict[tuple[str, str], float], int]:
    """Yöntem A (Brute-Force): Tüm akademisyen çiftlerini O(N²) ile karşılaştırır."""
    similarities: dict[tuple[str, str], float] = {}
    comparisons = 0
    n = len(academics)

    for i in range(n):
        ac_a = academics[i]
        for j in range(i + 1, n):
            ac_b = academics[j]
            comparisons += 1

            score = compute_jaccard_similarity(ac_a.fields, ac_b.fields)
            if score > 0.0:
                pair_key = (min(ac_a.id, ac_b.id), max(ac_a.id, ac_b.id))
                similarities[pair_key] = round(score, 6)

    return similarities, comparisons


def compute_similarities_inverted_index(
    academics: Sequence[AcademicProtocol],
) -> tuple[dict[tuple[str, str], float], int]:
    """Yöntem B (Inverted Index): Yalnızca en az 1 ortak alanı olan çiftleri karşılaştırır."""
    field_to_indices: dict[str, list[int]] = {}
    for idx, ac in enumerate(academics):
        for field in ac.fields:
            norm_field = field.strip().lower()
            if norm_field:
                field_to_indices.setdefault(norm_field, []).append(idx)

    candidate_pairs: set[tuple[int, int]] = set()
    for idx_list in field_to_indices.values():
        m = len(idx_list)
        for i in range(m):
            u = idx_list[i]
            for j in range(i + 1, m):
                v = idx_list[j]
                candidate_pairs.add((min(u, v), max(u, v)))

    similarities: dict[tuple[str, str], float] = {}
    for u, v in candidate_pairs:
        ac_a = academics[u]
        ac_b = academics[v]
        score = compute_jaccard_similarity(ac_a.fields, ac_b.fields)
        if score > 0.0:
            pair_key = (min(ac_a.id, ac_b.id), max(ac_a.id, ac_b.id))
            similarities[pair_key] = round(score, 6)

    return similarities, len(candidate_pairs)


def run_single_benchmark(
    academics: Sequence[AcademicProtocol],
    dataset_label: str = "Gerçek Veri Seti",
    repeats: int = 3,
) -> BenchmarkRecord:
    """İki yöntemi `repeats` kez çalıştırıp ortalama sürelerini `time.perf_counter()` ile ölçer."""
    unique_fields = {
        f.strip().lower()
        for ac in academics
        for f in getattr(ac, "fields", set())
        if f and f.strip()
    }

    total_time_a = 0.0
    res_a: dict[tuple[str, str], float] = {}
    comp_a = 0
    for _ in range(repeats):
        start = time.perf_counter()
        res_a, comp_a = compute_similarities_all_pairs(academics)
        total_time_a += time.perf_counter() - start
    avg_ms_a = (total_time_a / repeats) * 1000.0

    total_time_b = 0.0
    res_b: dict[tuple[str, str], float] = {}
    comp_b = 0
    for _ in range(repeats):
        start = time.perf_counter()
        res_b, comp_b = compute_similarities_inverted_index(academics)
        total_time_b += time.perf_counter() - start
    avg_ms_b = (total_time_b / repeats) * 1000.0

    speedup = (avg_ms_a / avg_ms_b) if avg_ms_b > 0 else 0.0

    return BenchmarkRecord(
        dataset_label=dataset_label,
        academic_count=len(academics),
        field_count=len(unique_fields),
        all_pairs_comparisons=comp_a,
        inverted_index_candidates=comp_b,
        similar_pairs_found=len(res_a),
        all_pairs_ms=round(avg_ms_a, 3),
        inverted_index_ms=round(avg_ms_b, 3),
        speedup_ratio=round(speedup, 2),
        results_identical=(res_a == res_b),
    )


def _generate_synthetic_academics(count: int, seed: int = 42) -> list[AcademicProtocol]:
    """Ölçeklenebilirlik testi için sentetik akademisyen listesi üretir."""

    @dataclass
    class _BenchAcademic:
        id: str
        name: str
        title: str
        university: str
        department: str
        fields: set[str]

    rng = random.Random(seed)
    field_pool = [f"Research Field {i:02d}" for i in range(1, 61)]
    universities = [f"Üniversite {i:02d}" for i in range(1, 36)]

    academics: list[AcademicProtocol] = []
    for idx in range(1, count + 1):
        chosen_fields = set(rng.sample(field_pool, k=rng.randint(2, 5)))
        academics.append(
            _BenchAcademic(
                id=f"AC_{idx:04d}",
                name=f"Akademisyen {idx}",
                title="Dr. Öğr. Üyesi",
                university=rng.choice(universities),
                department="Bilgisayar Mühendisliği",
                fields=chosen_fields,
            )
        )
    return academics


def run_scaling_benchmark(
    real_academics: Sequence[AcademicProtocol] | None = None,
    sizes: Sequence[int] = (100, 300, 600, 1000),
    output_csv: str = "outputs/benchmark_results.csv",
) -> list[BenchmarkRecord]:
    """Farklı veri boyutları için performans ölçümü yapar ve CSV'ye yazar."""
    records: list[BenchmarkRecord] = []

    if real_academics:
        records.append(run_single_benchmark(real_academics, dataset_label="Proje Veri Seti"))

    for size in sizes:
        synth = _generate_synthetic_academics(size)
        records.append(run_single_benchmark(synth, dataset_label=f"Ölçek Testi (N={size})"))

    export_benchmark_csv(records, output_csv)
    return records


def export_benchmark_csv(
    records: Sequence[BenchmarkRecord],
    output_csv: str = "outputs/benchmark_results.csv",
) -> None:
    """Ölçüm sonuçlarını CSV tablosu olarak kaydeder."""
    os.makedirs(os.path.dirname(output_csv) or ".", exist_ok=True)
    with open(output_csv, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Veri Seti",
                "Akademisyen Sayısı (N)",
                "Alan Sayısı",
                "All-Pairs Karşılaştırma",
                "Inverted Index Aday Çift",
                "Benzer Çift Sayısı",
                "All-Pairs Süre (ms)",
                "Inverted Index Süre (ms)",
                "Hızlanma Katsayısı (x)",
                "Sonuçlar Birebir Eşit mi?",
            ]
        )
        for r in records:
            writer.writerow(
                [
                    r.dataset_label,
                    r.academic_count,
                    r.field_count,
                    r.all_pairs_comparisons,
                    r.inverted_index_candidates,
                    r.similar_pairs_found,
                    r.all_pairs_ms,
                    r.inverted_index_ms,
                    r.speedup_ratio,
                    "Evet" if r.results_identical else "Hayır",
                ]
            )


def format_benchmark_table(records: Sequence[BenchmarkRecord]) -> str:
    """Terminalde gösterilecek hizalı performans tablosunu döndürür."""
    header = (
        f"{'Veri Seti':<22} | {'N':>5} | {'All-Pairs':>10} | "
        f"{'Inv-Index':>10} | {'Süre A (ms)':>11} | {'Süre B (ms)':>11} | {'Hızlanma':>8}"
    )
    sep = "-" * len(header)
    lines = [sep, header, sep]
    for r in records:
        lines.append(
            f"{r.dataset_label:<22} | {r.academic_count:>5} | "
            f"{r.all_pairs_comparisons:>10} | {r.inverted_index_candidates:>10} | "
            f"{r.all_pairs_ms:>11.3f} | {r.inverted_index_ms:>11.3f} | "
            f"{r.speedup_ratio:>7.2f}x"
        )
    lines.append(sep)
    return "\n".join(lines)


if __name__ == "__main__":
    results = run_scaling_benchmark()
    print(format_benchmark_table(results))
    print("\nCSV çıktısı kaydedildi: outputs/benchmark_results.csv")