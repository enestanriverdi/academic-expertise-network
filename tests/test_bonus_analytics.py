"""
Alan hiyerarşisi (Bonus 4) ve topluluk tespiti testleri.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

import json
import os
import unittest

from analytics.advanced_queries import recommend_advisors
from analytics.bonus_analytics import (
    DEFAULT_HIERARCHY,
    PARENT_CHILD_MATCH,
    SIBLING_MATCH,
    FieldHierarchy,
    analyze_communities,
    cross_university_summary,
    detect_communities,
)
from models.academic import Academic, jaccard_similarity
from models.graph import Graph
from tests.fixtures import make_academics

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "academics.json")

# Fixture alanları için küçük bir hiyerarşi
SMALL_HIERARCHY = {
    "AI": ["ML", "CV", "NLP"],
    "ML": ["Deep Learning"],
}


class TestFieldHierarchy(unittest.TestCase):
    def setUp(self):
        self.hierarchy = FieldHierarchy(SMALL_HIERARCHY)

    def test_parents_and_children(self):
        self.assertEqual(self.hierarchy.parents_of("ML"), {"AI"})
        self.assertEqual(self.hierarchy.children_of("AI"), {"ML", "CV", "NLP"})
        self.assertEqual(self.hierarchy.parents_of("Yok"), set())

    def test_multiple_parents(self):
        hierarchy = FieldHierarchy({"ML": ["ML in Healthcare"], "Health": ["ML in Healthcare"]})
        self.assertEqual(hierarchy.parents_of("ML in Healthcare"), {"ML", "Health"})

    def test_self_parent_raises(self):
        with self.assertRaises(ValueError):
            FieldHierarchy({"ML": ["ML"]})

    def test_match_scores(self):
        self.assertEqual(self.hierarchy.match_score("ML", "ML"), 1.0)
        self.assertEqual(self.hierarchy.match_score("AI", "ML"), PARENT_CHILD_MATCH)
        self.assertEqual(self.hierarchy.match_score("Deep Learning", "ML"), 0.5)
        self.assertEqual(self.hierarchy.match_score("ML", "CV"), SIBLING_MATCH)
        self.assertEqual(self.hierarchy.match_score("CV", "NLP"), 0.25)
        self.assertEqual(self.hierarchy.match_score("ML", "Quantum"), 0.0)
        # Dede-torun ilişkisi doğrudan değil, puan yok
        self.assertEqual(self.hierarchy.match_score("AI", "Deep Learning"), 0.0)

    def test_empty_hierarchy_equals_jaccard(self):
        empty = FieldHierarchy({})
        pairs = [
            ({"a", "b"}, {"b", "c"}),
            ({"a"}, {"a"}),
            ({"a", "b", "c"}, {"d"}),
            ({"ML", "CV"}, {"ML", "CV", "NLP"}),
            ({"x"}, {"x", "y", "z", "w"}),
        ]
        for query, fields in pairs:
            self.assertAlmostEqual(empty.hierarchical_similarity(query, fields), jaccard_similarity(query, fields))

    def test_soft_jaccard_value(self):
        # Q = {NLP}, A = {ML, CV} -> NLP en iyi kardeş eşleşmesi 0.25 -> 0.25 / (1 + 2 - 0.25)
        score = self.hierarchy.hierarchical_similarity({"NLP"}, {"ML", "CV"})
        self.assertAlmostEqual(score, 0.25 / 2.75)

    def test_score_in_range_and_empty(self):
        self.assertEqual(self.hierarchy.hierarchical_similarity(set(), {"ML"}), 0.0)
        self.assertEqual(self.hierarchy.hierarchical_similarity({"ML"}, set()), 0.0)
        queries = [{"AI"}, {"ML", "CV"}, {"NLP", "Quantum"}, {"Deep Learning", "AI", "ML"}]
        for query in queries:
            for academic in make_academics():
                score = self.hierarchy.hierarchical_similarity(query, academic.fields)
                self.assertGreaterEqual(score, 0.0)
                self.assertLessEqual(score, 1.0)

    def test_recommend_advisors_with_hierarchy(self):
        academics = make_academics()
        jaccard_result = recommend_advisors(academics, {"NLP"})
        jaccard_ids = []
        for academic, _ in jaccard_result:
            jaccard_ids.append(academic.id)
        # Jaccard'da sadece NLP çalışanlar çıkar (AC_2, AC_3), AC_1 çıkmaz
        self.assertNotIn("AC_1", jaccard_ids)

        hierarchy_result = recommend_advisors(
            academics, {"NLP"}, similarity_fn=self.hierarchy.hierarchical_similarity
        )
        hierarchy_ids = []
        for academic, _ in hierarchy_result:
            hierarchy_ids.append(academic.id)
        # AC_1 = {ML, CV}, NLP'nin kardeşleri -> hiyerarşi modunda listede
        self.assertIn("AC_1", hierarchy_ids)
        self.assertIn("AC_2", hierarchy_ids)
        self.assertNotIn("AC_6", hierarchy_ids)

    def test_default_hierarchy_leaves_in_data(self):
        if not os.path.exists(DATA_PATH):
            self.skipTest("data/academics.json bulunamadı")
        with open(DATA_PATH, encoding="utf-8") as file:
            records = json.load(file)
        data_fields = set()
        for record in records:
            for field_name in record.get("fields", []):
                data_fields.add(field_name)

        # Yaprak alan = kendisi üst alan olmayan alt alan
        missing = []
        for children in DEFAULT_HIERARCHY.values():
            for child in children:
                if child not in DEFAULT_HIERARCHY and child not in data_fields:
                    missing.append(child)
        self.assertEqual(missing, [])


def make_two_clique_graph() -> Graph:
    # {a, b, c} ve {d, e, f} iki klik, arada zayıf bir köprü
    graph = Graph()
    for u, v in [("a", "b"), ("a", "c"), ("b", "c"), ("d", "e"), ("d", "f"), ("e", "f")]:
        graph.add_edge(u, v, 1.0)
    graph.add_edge("c", "d", 0.1)
    return graph


class TestCommunities(unittest.TestCase):
    def test_two_cliques_give_two_communities(self):
        communities = detect_communities(make_two_clique_graph())
        self.assertEqual(len(communities), 2)
        self.assertIn({"a", "b", "c"}, communities)
        self.assertIn({"d", "e", "f"}, communities)

    def test_same_seed_same_result(self):
        graph = make_two_clique_graph()
        first = detect_communities(graph, seed=7)
        second = detect_communities(graph, seed=7)
        self.assertEqual(first, second)

    def test_single_university_does_not_cross(self):
        academics = {}
        for academic_id in ["X1", "X2", "X3"]:
            academics[academic_id] = Academic(
                id=academic_id, name=academic_id, title="", university="BTÜ", department="", fields={"ML"}
            )
        reports = analyze_communities([{"X1", "X2", "X3"}], academics)
        self.assertEqual(len(reports), 1)
        self.assertFalse(reports[0].crosses_universities)
        self.assertEqual(reports[0].university_count, 1)
        self.assertEqual(reports[0].top_university_ratio, 1.0)

    def test_analyze_and_summary_on_fixture(self):
        academics_by_id = {}
        for academic in make_academics():
            academics_by_id[academic.id] = academic
        communities = [{"AC_1", "AC_2", "AC_3"}, {"AC_4", "AC_5"}, {"AC_6"}]
        reports = analyze_communities(communities, academics_by_id, min_size=2)
        # AC_6 tek kişilik, min_size altında kalır
        self.assertEqual(len(reports), 2)
        self.assertEqual(reports[0].size, 3)
        # BTÜ 2 kişi, İTÜ 1 kişi -> en kalabalık BTÜ, oranı 2/3
        self.assertEqual(reports[0].top_university, "BTÜ")
        self.assertAlmostEqual(reports[0].top_university_ratio, 2 / 3)
        self.assertEqual(reports[0].top_fields[0], "ML")
        self.assertTrue(reports[0].crosses_universities)
        self.assertFalse(reports[1].crosses_universities)

        summary = cross_university_summary(reports)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["cross_count"], 1)
        self.assertAlmostEqual(summary["cross_ratio"], 0.5)
        self.assertAlmostEqual(summary["avg_university_count"], 1.5)

    def test_summary_empty(self):
        summary = cross_university_summary([])
        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["cross_ratio"], 0.0)


if __name__ == "__main__":
    unittest.main()
