"""
Akademik Uzmanlık Ağı - Ana Giriş Noktası
Sorumlu: 3. Üye (feature/analytics-ui)
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

from analytics.advanced_queries import compute_jaccard_similarity
from ui.cli import AcademicCLI


@dataclass
class _DefaultAcademic:
    """2. üyenin Academic sınıfı henüz eklenmediyse kullanılan uyumlu veri modeli."""

    id: str
    name: str
    title: str
    university: str
    department: str
    fields: set[str]


class _DefaultGraph:
    """2. üyenin Graph sınıfı henüz eklenmediyse kullanılan uyumlu yönsüz graf modeli."""

    def __init__(self) -> None:
        self._adj: dict[str, dict[str, float]] = {}

    def add_node(self, node: str) -> None:
        self._adj.setdefault(node, {})

    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        self._adj.setdefault(u, {})[v] = float(weight)
        self._adj.setdefault(v, {})[u] = float(weight)

    def nodes(self) -> list[str]:
        return list(self._adj.keys())

    def has_node(self, node: str) -> bool:
        return node in self._adj

    def get_neighbors(self, node: str) -> dict[str, float]:
        return dict(self._adj.get(node, {}))

    def get_weight(self, u: str, v: str) -> float:
        return self._adj.get(u, {}).get(v, 0.0)

    def degree(self, node: str) -> int:
        return len(self._adj.get(node, {}))


def _load_academics():
    """Önce 1. üyenin veri yükleyicisini dener, yoksa JSON/yerleşik test verisi yükler."""
    try:
        from models.data_loader import load_academics  # type: ignore

        for path in ("data/academics.json", "data/sample_academics.json"):
            if os.path.exists(path):
                return load_academics(path)
    except ImportError:
        pass

    for path in ("data/academics.json", "data/sample_academics.json"):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                raw_list = json.load(f)
            return [
                _DefaultAcademic(
                    id=item["id"],
                    name=item["name"],
                    title=item.get("title", ""),
                    university=item["university"],
                    department=item.get("department", "Bilgisayar Mühendisliği"),
                    fields=set(item.get("fields", [])),
                )
                for item in raw_list
                if item.get("fields") and item.get("university")
            ]

    # Henüz veri dosyası yoksa CLI testleri için yerleşik örnek veri
    return [
        _DefaultAcademic("AC_001", "Ayşe Yılmaz", "Prof. Dr.", "Bursa Teknik Üniversitesi", "Bilgisayar Mühendisliği", {"Machine Learning", "Computer Vision", "Deep Learning"}),
        _DefaultAcademic("AC_002", "Mehmet Kaya", "Doç. Dr.", "İstanbul Teknik Üniversitesi", "Bilgisayar Mühendisliği", {"Machine Learning", "Natural Language Processing"}),
        _DefaultAcademic("AC_003", "Can Demir", "Dr. Öğr. Üyesi", "Orta Doğu Teknik Üniversitesi", "Bilgisayar Mühendisliği", {"Robotics", "Computer Vision"}),
        _DefaultAcademic("AC_004", "Zeynep Arslan", "Prof. Dr.", "Bursa Teknik Üniversitesi", "Bilgisayar Mühendisliği", {"Machine Learning", "Quantum Computing"}),
        _DefaultAcademic("AC_005", "Burak Şahin", "Doç. Dr.", "Bilkent Üniversitesi", "Bilgisayar Mühendisliği", {"Cybersecurity", "Computer Networks"}),
    ]


def _build_graphs(academics):
    """Önce 2. üyenin GraphFactory yapısını dener, yoksa yerleşik graf kurucuyu kullanır."""
    try:
        from builders.graph_factory import GraphFactory  # type: ignore

        factory = GraphFactory(academics)
        return (
            factory.build_academic_field_graph(),
            factory.build_similarity_graph(),
            factory.build_field_graph(),
            factory.build_university_field_graph(),
        )
    except ImportError:
        pass

    af_graph = _DefaultGraph()
    sim_graph = _DefaultGraph()
    field_graph = _DefaultGraph()
    uni_field_graph = _DefaultGraph()

    for ac in academics:
        af_graph.add_node(ac.id)
        sim_graph.add_node(ac.id)
        uni_field_graph.add_node(ac.university)

        fields_sorted = sorted(ac.fields)
        for f in fields_sorted:
            af_graph.add_edge(ac.id, f, 1.0)
            prev_w = uni_field_graph.get_weight(ac.university, f)
            uni_field_graph.add_edge(ac.university, f, prev_w + 1.0)

        for i in range(len(fields_sorted)):
            for j in range(i + 1, len(fields_sorted)):
                f1, f2 = fields_sorted[i], fields_sorted[j]
                prev_fw = field_graph.get_weight(f1, f2)
                field_graph.add_edge(f1, f2, prev_fw + 1.0)

    for i in range(len(academics)):
        for j in range(i + 1, len(academics)):
            score = compute_jaccard_similarity(academics[i].fields, academics[j].fields)
            if score > 0.0:
                sim_graph.add_edge(academics[i].id, academics[j].id, score)

    return af_graph, sim_graph, field_graph, uni_field_graph


def main() -> None:
    academics = _load_academics()
    af_graph, sim_graph, field_graph, uni_field_graph = _build_graphs(academics)

    # Bonus 4 (Alan Hiyerarşisi) 2. üye tarafından eklendiyse otomatik bağla
    similarity_fn = None
    try:
        from analytics.bonus_analytics import DEFAULT_HIERARCHY, FieldHierarchy  # type: ignore

        similarity_fn = FieldHierarchy(DEFAULT_HIERARCHY).hierarchical_similarity
    except ImportError:
        pass

    print(f"Sistem hazır: {len(academics)} akademisyen kaydı yüklendi.")
    cli = AcademicCLI(
        academics=academics,
        academic_field_graph=af_graph,
        similarity_graph=sim_graph,
        field_graph=field_graph,
        university_field_graph=uni_field_graph,
        similarity_fn=similarity_fn,
    )
    cli.run()


if __name__ == "__main__":
    main()