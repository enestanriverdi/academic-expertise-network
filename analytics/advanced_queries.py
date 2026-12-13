"""
İleri Düzey Graf Sorguları (Sorgu 6 - Sorgu 10)
Sorumlu: 3. Üye (feature/analytics-ui)

Kapsam:
- Sorgu 6: Üniversitelerin güçlü olduğu ilk K alan (Üniversite-Alan grafı)
- Sorgu 7: Benzer üniversite çiftleri (Ağırlıklı profiller üzerinden Kosinüs Benzerliği)
- Sorgu 8: Üniversiteler arası işbirliği önerisi (Farklı üniversitelerdeki en benzer akademisyenler)
- Sorgu 9: Nadir alanlar (Yalnızca 1 veya 2 üniversitede çalışılan alanlar)
- Sorgu 10: Danışman önerisi (Standart Jaccard ve Bonus 4 Alan Hiyerarşisi uyumlu)
"""

from __future__ import annotations

import math
from typing import Any, Callable, Protocol, runtime_checkable


@runtime_checkable
class AcademicProtocol(Protocol):
    """2. Üyenin models/academic.py sınıfıyla uyumlu tip sözleşmesi."""

    id: str
    name: str
    title: str
    university: str
    department: str
    fields: set[str]


@runtime_checkable
class GraphProtocol(Protocol):
    """2. Üyenin models/graph.py sınıfıyla uyumlu tip sözleşmesi."""

    def nodes(self) -> list[str] | set[str]:
        ...

    def get_neighbors(self, node: str) -> dict[str, float]:
        ...

    def get_weight(self, u: str, v: str) -> float:
        ...

    def degree(self, node: str) -> int:
        ...


def compute_jaccard_similarity(fields_a: set[str], fields_b: set[str]) -> float:
    """İki çalışma alanı kümesi arasındaki Jaccard benzerliğini [0.0, 1.0] aralığında hesaplar."""
    if not fields_a or not fields_b:
        return 0.0

    norm_a = {f.strip().lower() for f in fields_a if f.strip()}
    norm_b = {f.strip().lower() for f in fields_b if f.strip()}

    union_size = len(norm_a | norm_b)
    if union_size == 0:
        return 0.0

    intersection_size = len(norm_a & norm_b)
    return intersection_size / union_size


def _resolve_universities_and_fields(
    academics: list[AcademicProtocol],
) -> tuple[set[str], set[str]]:
    """Akademisyen listesinden benzersiz üniversite ve alan kümelerini çıkarır."""
    universities = {
        ac.university.strip()
        for ac in academics
        if getattr(ac, "university", None) and ac.university.strip()
    }
    fields = {
        f.strip()
        for ac in academics
        for f in getattr(ac, "fields", set())
        if f and f.strip()
    }
    return universities, fields


# ==============================================================================
# SORGU 6: Üniversitelerin Güçlü Olduğu Alanlar
# ==============================================================================
def get_university_top_fields(
    university_field_graph: GraphProtocol,
    academics: list[AcademicProtocol],
    university_name: str | None = None,
    top_k: int = 5,
) -> dict[str, list[tuple[str, int]]]:
    """
    Üniversite-Alan grafı üzerinden her üniversite için en çok akademisyen barındıran
    ilk `top_k` (varsayılan 5) çalışma alanını döndürür.

    Args:
        university_field_graph: Üniversite ve alan düğümlerini bağlayan ağırlıklı graf.
        academics: Sistemdeki akademisyen nesneleri listesi.
        university_name: Belirli bir üniversite sorgulanıyorsa adı; None ise tüm üniversiteler.
        top_k: Listelenecek en güçlü alan sayısı.

    Returns:
        {üniversite_adı: [(alan_adı, akademisyen_sayısı), ...]} sözlüğü.

    Raises:
        ValueError: Belirtilen üniversite adı veri setinde bulunamazsa.
    """
    universities, _ = _resolve_universities_and_fields(academics)
    graph_nodes = set(university_field_graph.nodes())
    valid_universities = sorted(universities & graph_nodes)

    if university_name is not None:
        target = university_name.strip().lower()
        matched = [u for u in valid_universities if u.lower() == target]
        if not matched:
            raise ValueError(f"'{university_name}' adlı üniversite graf yapısında bulunamadı.")
        valid_universities = matched

    results: dict[str, list[tuple[str, int]]] = {}
    for uni in valid_universities:
        neighbors = university_field_graph.get_neighbors(uni)
        # Önce akademisyen sayısına (azalan), eşitlikte alan adına (artan) göre sırala
        sorted_fields = sorted(
            ((field, int(round(weight))) for field, weight in neighbors.items()),
            key=lambda item: (-item[1], item[0].lower()),
        )
        results[uni] = sorted_fields[:top_k]

    return results


# ==============================================================================
# SORGU 7: Benzer Üniversiteler (Ağırlıklı Kosinüs Benzerliği)
# ==============================================================================
def get_similar_universities(
    university_field_graph: GraphProtocol,
    academics: list[AcademicProtocol],
    top_k: int = 10,
) -> list[tuple[str, str, float, list[str]]]:
    """
    Üniversite-Alan grafındaki ağırlıklı profilleri (o alanda çalışan hoca sayıları)
    kullanarak Kosinüs Benzerliği (Cosine Similarity) ile en benzer üniversite çiftlerini bulur.

    Returns:
        [(uni_1, uni_2, kosinüs_benzerliği, ortak_alanlar), ...] listesi.
    """
    universities, _ = _resolve_universities_and_fields(academics)
    graph_nodes = set(university_field_graph.nodes())
    uni_list = sorted(universities & graph_nodes)

    # Her üniversitenin alan vektörünü ve Öklid normunu önceden hesapla
    profiles: dict[str, dict[str, float]] = {}
    norms: dict[str, float] = {}

    for uni in uni_list:
        vec = university_field_graph.get_neighbors(uni)
        profiles[uni] = vec
        norms[uni] = math.sqrt(sum(w * w for w in vec.values()))

    similar_pairs: list[tuple[str, str, float, list[str]]] = []

    for i in range(len(uni_list)):
        uni_a = uni_list[i]
        norm_a = norms[uni_a]
        if norm_a == 0.0:
            continue
        vec_a = profiles[uni_a]

        for j in range(i + 1, len(uni_list)):
            uni_b = uni_list[j]
            norm_b = norms[uni_b]
            if norm_b == 0.0:
                continue
            vec_b = profiles[uni_b]

            common_fields = sorted(set(vec_a.keys()) & set(vec_b.keys()))
            if not common_fields:
                continue

            dot_product = sum(vec_a[f] * vec_b[f] for f in common_fields)
            cosine_sim = dot_product / (norm_a * norm_b)

            if cosine_sim > 0.0:
                similar_pairs.append((uni_a, uni_b, round(cosine_sim, 4), common_fields))

    similar_pairs.sort(key=lambda item: (-item[2], item[0].lower(), item[1].lower()))
    return similar_pairs[:top_k]


# ==============================================================================
# SORGU 8: Üniversiteler Arası İşbirliği Önerisi
# ==============================================================================
def get_inter_university_collaborations(
    academics: list[AcademicProtocol],
    academic_similarity_graph: GraphProtocol | None = None,
    top_k: int = 10,
    min_similarity: float = 0.0,
) -> list[tuple[AcademicProtocol, AcademicProtocol, float, list[str]]]:
    """
    Farklı üniversitelerde görev yapıp Jaccard benzerlik skoru en yüksek olan
    akademisyen çiftlerini işbirliği önerisi olarak sıralar.

    Returns:
        [(akademisyen_1, akademisyen_2, jaccard_skoru, ortak_alanlar), ...] listesi.
    """
    ac_by_id = {ac.id: ac for ac in academics}
    collaborations: list[tuple[AcademicProtocol, AcademicProtocol, float, list[str]]] = []

    # Akademisyen Benzerlik grafı verilmişse mevcut kenarlar üzerinden O(|E|) tarama yap
    if academic_similarity_graph is not None:
        visited_pairs: set[tuple[str, str]] = set()
        graph_nodes = set(academic_similarity_graph.nodes())

        for ac_id, ac_a in ac_by_id.items():
            if ac_id not in graph_nodes:
                continue

            for neighbor_id, weight in academic_similarity_graph.get_neighbors(ac_id).items():
                if neighbor_id not in ac_by_id:
                    continue

                pair_key = (min(ac_id, neighbor_id), max(ac_id, neighbor_id))
                if pair_key in visited_pairs:
                    continue
                visited_pairs.add(pair_key)

                ac_b = ac_by_id[neighbor_id]
                if ac_a.university.strip().lower() == ac_b.university.strip().lower():
                    continue

                score = float(weight)
                if score > min_similarity:
                    shared = sorted(ac_a.fields & ac_b.fields)
                    collaborations.append((ac_a, ac_b, round(score, 4), shared))
    else:
        # Graf verilmemişse doğrudan akademisyen listesi üzerinden hesapla
        for i in range(len(academics)):
            ac_a = academics[i]
            for j in range(i + 1, len(academics)):
                ac_b = academics[j]
                if ac_a.university.strip().lower() == ac_b.university.strip().lower():
                    continue

                score = compute_jaccard_similarity(ac_a.fields, ac_b.fields)
                if score > min_similarity:
                    shared = sorted(ac_a.fields & ac_b.fields)
                    collaborations.append((ac_a, ac_b, round(score, 4), shared))

    # Benzerlik skoru eşit olan çiftlerde ortak alan sayısı fazla olanı öne al
    collaborations.sort(
        key=lambda item: (-item[2], -len(item[3]), item[0].name.lower(), item[1].name.lower())
    )
    return collaborations[:top_k]


# ==============================================================================
# SORGU 9: Nadir Alanlar (Yalnızca 1 veya 2 Üniversitede Çalışılan Alanlar)
# ==============================================================================
def get_rare_fields(
    university_field_graph: GraphProtocol,
    academics: list[AcademicProtocol],
    max_universities: int = 2,
) -> list[tuple[str, int, list[tuple[str, int]]]]:
    """
    Üniversite-Alan grafı üzerinde yalnızca 1 veya `max_universities` (varsayılan 2)
    üniversitede çalışılan niş/nadir çalışma alanlarını tespit eder.

    Returns:
        [(alan_adı, üniversite_sayısı, [(üniversite_adı, hoca_sayısı), ...]), ...] listesi.
    """
    _, all_fields = _resolve_universities_and_fields(academics)
    graph_nodes = set(university_field_graph.nodes())
    valid_fields = sorted(all_fields & graph_nodes)

    rare_fields: list[tuple[str, int, list[tuple[str, int]]]] = []

    for field in valid_fields:
        uni_count = university_field_graph.degree(field)
        if 1 <= uni_count <= max_universities:
            neighbors = university_field_graph.get_neighbors(field)
            uni_breakdown = sorted(
                ((uni, int(round(count))) for uni, count in neighbors.items()),
                key=lambda item: (-item[1], item[0].lower()),
            )
            rare_fields.append((field, uni_count, uni_breakdown))

    # En nadir alandan (1 üniversite) başlayarak toplam hoca sayısına ve isme göre sırala
    rare_fields.sort(
        key=lambda item: (item[1], sum(c for _, c in item[2]), item[0].lower())
    )
    return rare_fields


# ==============================================================================
# SORGU 10: Danışman Önerisi (Zorunlu Jaccard + Bonus 4 Alan Hiyerarşisi Uyumlu)
# ==============================================================================
def recommend_advisors(
    academics: list[AcademicProtocol],
    query_fields: set[str],
    university_filter: str | None = None,
    similarity_fn: Callable[[set[str], set[str]], float] | None = None,
    top_k: int = 10,
) -> list[tuple[AcademicProtocol, float]]:
    """
    Kullanıcının girdiği ilgi alanlarıyla akademisyenlerin çalışma alanlarını karşılaştırıp
    benzerlik skorlarına göre en uygun danışman adaylarını sıralar.

    Args:
        academics: Sistemdeki akademisyen nesneleri listesi.
        query_fields: Kullanıcının girdiği ilgi alanları kümesi.
        university_filter: İsteğe bağlı tek üniversite filtresi (None ise tüm üniversiteler).
        similarity_fn: Bonus 4 (FieldHierarchy.hierarchical_similarity) fonksiyonu.
                       None verilirse zorunlu standart Jaccard benzerliği kullanılır.
        top_k: Döndürülecek maksimum danışman sayısı.

    Returns:
        [(akademisyen, benzerlik_skoru), ...] listesi.
    """
    cleaned_query = {f.strip() for f in query_fields if f and f.strip()}
    if not cleaned_query:
        return []

    # Büyük/küçük harf duyarsız eşleşme için veri setindeki standart alan adlarıyla eşle
    _, canonical_fields = _resolve_universities_and_fields(academics)
    canonical_lookup = {cf.lower(): cf for cf in canonical_fields}
    normalized_query = {
        canonical_lookup.get(qf.lower(), qf) for qf in cleaned_query
    }

    scorer = similarity_fn if similarity_fn is not None else compute_jaccard_similarity
    uni_target = (
        university_filter.strip().lower()
        if university_filter and university_filter.strip()
        else None
    )

    recommendations: list[tuple[AcademicProtocol, float]] = []

    for ac in academics:
        if uni_target is not None and ac.university.strip().lower() != uni_target:
            continue

        score = float(scorer(normalized_query, ac.fields))
        if score > 0.0:
            recommendations.append((ac, round(score, 4)))

    recommendations.sort(key=lambda item: (-item[1], item[0].name.lower()))
    return recommendations[:top_k]