"""
Sorgu 6 - Sorgu 10 Birim Testleri
Çalıştırmak için proje kök dizininde: python -m unittest tests/test_queries.py
"""

import unittest
from dataclasses import dataclass

from analytics.advanced_queries import (
    get_inter_university_collaborations,
    get_rare_fields,
    get_similar_universities,
    get_university_top_fields,
    recommend_advisors,
)


@dataclass
class MockAcademic:
    id: str
    name: str
    title: str
    university: str
    department: str
    fields: set[str]


class MockGraph:
    """2. üyenin Graph sınıfının sözleşmesini taklit eden hafif test grafı."""

    def __init__(self) -> None:
        self.adj: dict[str, dict[str, float]] = {}

    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        self.adj.setdefault(u, {})[v] = float(weight)
        self.adj.setdefault(v, {})[u] = float(weight)

    def nodes(self) -> list[str]:
        return list(self.adj.keys())

    def get_neighbors(self, node: str) -> dict[str, float]:
        return dict(self.adj.get(node, {}))

    def get_weight(self, u: str, v: str) -> float:
        return self.adj.get(u, {}).get(v, 0.0)

    def degree(self, node: str) -> int:
        return len(self.adj.get(node, {}))


class TestAdvancedQueries(unittest.TestCase):
    def setUp(self) -> None:
        self.academics = [
            MockAcademic("AC_1", "Prof. Dr. Ayşe Yılmaz", "Prof. Dr.", "BTÜ", "Bilgisayar Müh.", {"Machine Learning", "Computer Vision"}),
            MockAcademic("AC_2", "Doç. Dr. Ali Kaya", "Doç. Dr.", "BTÜ", "Bilgisayar Müh.", {"Machine Learning", "Quantum Computing"}),
            MockAcademic("AC_3", "Prof. Dr. Zeynep Demir", "Prof. Dr.", "İTÜ", "Bilgisayar Müh.", {"Machine Learning", "Computer Vision", "NLP"}),
            MockAcademic("AC_4", "Dr. Öğr. Üyesi Can Öztürk", "Dr. Öğr. Üyesi", "ODTÜ", "Bilgisayar Müh.", {"Robotics", "Embedded Systems"}),
        ]

        # Üniversite-Alan grafı
        self.uni_field_graph = MockGraph()
        self.uni_field_graph.add_edge("BTÜ", "Machine Learning", 2.0)
        self.uni_field_graph.add_edge("BTÜ", "Computer Vision", 1.0)
        self.uni_field_graph.add_edge("BTÜ", "Quantum Computing", 1.0)
        self.uni_field_graph.add_edge("İTÜ", "Machine Learning", 1.0)
        self.uni_field_graph.add_edge("İTÜ", "Computer Vision", 1.0)
        self.uni_field_graph.add_edge("İTÜ", "NLP", 1.0)
        self.uni_field_graph.add_edge("ODTÜ", "Robotics", 1.0)
        self.uni_field_graph.add_edge("ODTÜ", "Embedded Systems", 1.0)

        # Akademisyen Benzerlik grafı (Jaccard ağırlıklı)
        self.sim_graph = MockGraph()
        self.sim_graph.add_edge("AC_1", "AC_2", 1 / 3)
        self.sim_graph.add_edge("AC_1", "AC_3", 2 / 3)
        self.sim_graph.add_edge("AC_2", "AC_3", 1 / 4)

    def test_query_6_university_top_fields(self) -> None:
        res = get_university_top_fields(self.uni_field_graph, self.academics, university_name="BTÜ", top_k=2)
        self.assertEqual(res["BTÜ"][0], ("Machine Learning", 2))
        self.assertEqual(len(res["BTÜ"]), 2)

    def test_query_7_similar_universities_cosine(self) -> None:
        # BTÜ = (2, 1, 1) -> norm = sqrt(6), İTÜ = (1, 1, 1) -> norm = sqrt(3)
        # Dot = 2*1 + 1*1 = 3 -> Cosine = 3 / sqrt(18) ≈ 0.7071
        pairs = get_similar_universities(self.uni_field_graph, self.academics)
        self.assertEqual(pairs[0][0], "BTÜ")
        self.assertEqual(pairs[0][1], "İTÜ")
        self.assertAlmostEqual(pairs[0][2], 0.7071, places=4)

    def test_query_8_inter_university_collaborations(self) -> None:
        collabs = get_inter_university_collaborations(self.academics, self.sim_graph)
        # AC_1 (BTÜ) ve AC_2 (BTÜ) aynı üniversitede olduğu için elenmeli; zirvede AC_1 - AC_3 olmalı
        self.assertEqual({collabs[0][0].id, collabs[0][1].id}, {"AC_1", "AC_3"})
        self.assertAlmostEqual(collabs[0][2], 0.6667, places=4)

    def test_query_9_rare_fields(self) -> None:
        rare = get_rare_fields(self.uni_field_graph, self.academics, max_universities=1)
        rare_names = [item[0] for item in rare]
        self.assertIn("Quantum Computing", rare_names)
        self.assertIn("Robotics", rare_names)
        self.assertNotIn("Machine Learning", rare_names)

    def test_query_10_recommend_advisors(self) -> None:
        # Tüm üniversiteler
        recs_all = recommend_advisors(self.academics, {"machine learning", "computer vision"})
        self.assertEqual(recs_all[0][0].id, "AC_1")
        self.assertEqual(recs_all[0][1], 1.0)

        # Tek üniversite filtresi (İTÜ)
        recs_itu = recommend_advisors(
            self.academics, {"Machine Learning", "Computer Vision"}, university_filter="İTÜ"
        )
        self.assertEqual(len(recs_itu), 1)
        self.assertEqual(recs_itu[0][0].id, "AC_3")

        # Bonus 4 özel benzerlik fonksiyonu entegrasyonu
        custom_fn = lambda q, a: 0.85 if "Robotics" in a else 0.0
        recs_bonus = recommend_advisors(self.academics, {"AI"}, similarity_fn=custom_fn)
        self.assertEqual(recs_bonus[0][0].id, "AC_4")
        self.assertEqual(recs_bonus[0][1], 0.85)


if __name__ == "__main__":
    unittest.main()