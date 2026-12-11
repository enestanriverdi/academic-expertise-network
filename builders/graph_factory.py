"""
Aynı akademisyen listesinden projenin 4 grafını kuran fabrika sınıfı.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

import itertools
import time
from pathlib import Path

from models.academic import Academic, jaccard_similarity
from models.graph import Graph


class GraphFactory:
    """Akademisyen-Alan, Benzerlik, Alan ve Üniversite-Alan graflarını kurar."""

    def __init__(self, academics: list[Academic]) -> None:
        # Dışarıdaki liste sonradan değişirse etkilenmemek için kopyalıyoruz
        self.academics = list(academics)
        self._by_id: dict[str, Academic] = {}
        for ac in self.academics:
            if ac.id in self._by_id:
                raise ValueError(f"Tekrar eden akademisyen id'si: {ac.id!r}")
            self._by_id[ac.id] = ac

        # Akademisyen-Alan grafında id ile alan adı aynı düğüme denk gelmesin
        for ac in self.academics:
            for field_name in ac.fields:
                if field_name in self._by_id:
                    raise ValueError(f"Alan adı bir akademisyen id'si ile aynı: {field_name!r}")

    @property
    def academic_ids(self) -> set[str]:
        return set(self._by_id.keys())

    @property
    def all_fields(self) -> set[str]:
        fields = set()
        for ac in self.academics:
            fields.update(ac.fields)
        return fields

    @property
    def all_universities(self) -> set[str]:
        universities = set()
        for ac in self.academics:
            universities.add(ac.university)
        return universities

    def build_field_index(self) -> dict[str, list[str]]:
        """Ters indeks: her alan için o alanda çalışan akademisyen id'leri."""
        index: dict[str, list[str]] = {}
        for ac in self.academics:
            for field_name in sorted(ac.fields):
                if field_name not in index:
                    index[field_name] = []
                index[field_name].append(ac.id)
        return index

    def build_academic_field_graph(self) -> Graph:
        graph = Graph("Akademisyen-Alan")
        for ac in self.academics:
            graph.add_node(ac.id)
            for field_name in sorted(ac.fields):
                graph.add_edge(ac.id, field_name, 1.0)
        return graph

    def build_similarity_graph(self) -> Graph:
        graph = Graph("Akademisyen Benzerlik")
        # Ortak alanı olmayanlar da düğüm olmalı, yoksa bileşen sayısı yanlış çıkar
        for ac in self.academics:
            graph.add_node(ac.id)

        # Sadece en az bir ortak alanı olan çiftlere bakıyoruz (tüm çiftler yerine)
        index = self.build_field_index()
        checked_pairs = set()
        for id_list in index.values():
            for id_a, id_b in itertools.combinations(id_list, 2):
                if id_a < id_b:
                    pair = (id_a, id_b)
                else:
                    pair = (id_b, id_a)
                # Birden fazla ortak alanı olan çift birkaç listede çıkar, bir kez hesaplıyoruz
                if pair in checked_pairs:
                    continue
                checked_pairs.add(pair)
                weight = jaccard_similarity(self._by_id[id_a].fields, self._by_id[id_b].fields)
                graph.add_edge(id_a, id_b, weight)
        return graph

    def build_field_graph(self) -> Graph:
        graph = Graph("Alan")
        for field_name in sorted(self.all_fields):
            graph.add_node(field_name)
        # Aynı kişide birlikte görülen her alan çifti için ağırlık 1 artar
        for ac in self.academics:
            for field_a, field_b in itertools.combinations(sorted(ac.fields), 2):
                graph.increase_weight(field_a, field_b, 1.0)
        return graph

    def build_university_field_graph(self) -> Graph:
        graph = Graph("Üniversite-Alan")
        for university in sorted(self.all_universities):
            graph.add_node(university)
        # Ağırlık = o üniversitede o alanda çalışan hoca sayısı
        for ac in self.academics:
            for field_name in sorted(ac.fields):
                graph.increase_weight(ac.university, field_name, 1.0)
        return graph

    def build_all(self) -> dict[str, Graph]:
        return {
            "academic_field": self.build_academic_field_graph(),
            "similarity": self.build_similarity_graph(),
            "field": self.build_field_graph(),
            "university_field": self.build_university_field_graph(),
        }


if __name__ == "__main__":
    from models.data_loader import load_academics

    data_path = Path("data/academics.json")
    if not data_path.exists():
        data_path = Path("data/sample_academics.json")

    academic_list = load_academics(data_path)
    factory = GraphFactory(academic_list)
    print(f"Veri: {data_path} ({len(academic_list)} akademisyen)")
    print()
    print(f"{'Graf':<24}{'Düğüm':>8}{'Kenar':>10}{'Süre (sn)':>12}")
    print("-" * 54)

    build_functions = [
        factory.build_academic_field_graph,
        factory.build_similarity_graph,
        factory.build_field_graph,
        factory.build_university_field_graph,
    ]
    total_time = 0.0
    for build in build_functions:
        start = time.perf_counter()
        graph = build()
        elapsed = time.perf_counter() - start
        total_time += elapsed
        print(f"{graph.name:<24}{graph.node_count():>8}{graph.edge_count():>10}{elapsed:>12.4f}")

    print("-" * 54)
    print(f"{'Toplam':<24}{'':>8}{'':>10}{total_time:>12.4f}")
