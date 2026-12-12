"""
GraphFactory'nin 4 grafı doğru kurduğunu 6 kişilik fixture ile kontrol eden testler.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

import unittest

from builders.graph_factory import GraphFactory
from models.academic import Academic, jaccard_similarity
from models.graph import Graph
from tests.fixtures import make_academics

# Fixture:
# AC_1 BTÜ     {ML, CV}
# AC_2 BTÜ     {ML, NLP}
# AC_3 İTÜ     {ML, CV, NLP}
# AC_4 ODTÜ    {Robotics, CV}
# AC_5 ODTÜ    {Robotics}
# AC_6 Bilkent {Quantum}


def edge_set(graph: Graph) -> set[tuple[str, str, float]]:
    """Kenarları yönden bağımsız karşılaştırmak için (küçük, büyük, ağırlık) kümesi."""
    result = set()
    for u, v, w in graph.edges():
        if u < v:
            result.add((u, v, round(w, 9)))
        else:
            result.add((v, u, round(w, 9)))
    return result


class TestGraphFactory(unittest.TestCase):

    def setUp(self):
        self.academics = make_academics()
        self.factory = GraphFactory(self.academics)

    def test_init_copies_list(self):
        self.academics.append(Academic("AC_7", "Yeni Kişi", "", "BTÜ", "Fizik", {"ML"}))
        self.assertEqual(len(self.factory.academic_ids), 6)

    def test_duplicate_id_raises(self):
        academics = make_academics()
        academics.append(Academic("AC_1", "Başka Kişi", "", "BTÜ", "Fizik", {"ML"}))
        with self.assertRaises(ValueError):
            GraphFactory(academics)

    def test_field_equal_to_id_raises(self):
        academics = make_academics()
        academics.append(Academic("AC_7", "Başka Kişi", "", "BTÜ", "Fizik", {"AC_1"}))
        with self.assertRaises(ValueError):
            GraphFactory(academics)

    def test_properties(self):
        self.assertEqual(self.factory.academic_ids, {"AC_1", "AC_2", "AC_3", "AC_4", "AC_5", "AC_6"})
        self.assertEqual(self.factory.all_fields, {"ML", "CV", "NLP", "Robotics", "Quantum"})
        self.assertEqual(self.factory.all_universities, {"BTÜ", "İTÜ", "ODTÜ", "Bilkent"})

    def test_field_index(self):
        index = self.factory.build_field_index()
        self.assertEqual(sorted(index["ML"]), ["AC_1", "AC_2", "AC_3"])
        self.assertEqual(sorted(index["CV"]), ["AC_1", "AC_3", "AC_4"])
        self.assertEqual(sorted(index["NLP"]), ["AC_2", "AC_3"])
        self.assertEqual(sorted(index["Robotics"]), ["AC_4", "AC_5"])
        self.assertEqual(index["Quantum"], ["AC_6"])

    def test_academic_field_graph(self):
        g = self.factory.build_academic_field_graph()
        self.assertEqual(g.name, "Akademisyen-Alan")
        # 6 kişi + 5 farklı alan = 11 düğüm
        self.assertEqual(g.node_count(), 11)
        # Alan sayıları toplamı: 2 + 2 + 3 + 2 + 1 + 1 = 11 kenar
        self.assertEqual(g.edge_count(), 11)
        for u, v, w in g.edges():
            self.assertEqual(w, 1.0)
        for ac in self.academics:
            self.assertEqual(g.degree(ac.id), len(ac.fields))

    def test_similarity_graph_weights(self):
        g = self.factory.build_similarity_graph()
        self.assertEqual(g.name, "Akademisyen Benzerlik")
        # AC_1 = {ML, CV}, AC_3 = {ML, CV, NLP} -> ortak 2, birleşim 3 -> 2/3
        self.assertAlmostEqual(g.get_weight("AC_1", "AC_3"), 2 / 3)
        # AC_1 = {ML, CV}, AC_2 = {ML, NLP} -> ortak 1, birleşim 3 -> 1/3
        self.assertAlmostEqual(g.get_weight("AC_1", "AC_2"), 1 / 3)
        # AC_4 = {Robotics, CV}, AC_5 = {Robotics} -> ortak 1, birleşim 2 -> 1/2
        self.assertAlmostEqual(g.get_weight("AC_4", "AC_5"), 1 / 2)
        # AC_1 = {ML, CV}, AC_4 = {Robotics, CV} -> ortak 1, birleşim 3 -> 1/3
        self.assertAlmostEqual(g.get_weight("AC_1", "AC_4"), 1 / 3)
        # Ortak alanı olmayan çift arasında kenar yok
        self.assertFalse(g.has_edge("AC_2", "AC_5"))

    def test_similarity_graph_keeps_isolated_node(self):
        g = self.factory.build_similarity_graph()
        # AC_6 = {Quantum}, kimseyle ortak alanı yok ama düğüm olarak var
        self.assertEqual(g.node_count(), 6)
        self.assertTrue(g.has_node("AC_6"))
        self.assertEqual(g.degree("AC_6"), 0)

    def test_similarity_graph_equals_brute_force(self):
        g = self.factory.build_similarity_graph()
        # Tüm çiftleri tek tek deneyen basit O(N²) sürüm
        brute = Graph()
        for i in range(len(self.academics)):
            for j in range(i + 1, len(self.academics)):
                a = self.academics[i]
                b = self.academics[j]
                weight = jaccard_similarity(a.fields, b.fields)
                if weight > 0:
                    brute.add_edge(a.id, b.id, weight)
        self.assertEqual(edge_set(g), edge_set(brute))
        # Elle: 1-2, 1-3, 1-4, 2-3, 3-4, 4-5 -> 6 kenar
        self.assertEqual(g.edge_count(), 6)

    def test_field_graph(self):
        g = self.factory.build_field_graph()
        self.assertEqual(g.name, "Alan")
        # ML–CV: AC_1 ve AC_3 -> 2.0
        self.assertEqual(g.get_weight("ML", "CV"), 2.0)
        # ML–NLP: AC_2 ve AC_3 -> 2.0
        self.assertEqual(g.get_weight("ML", "NLP"), 2.0)
        # CV–NLP: sadece AC_3 -> 1.0
        self.assertEqual(g.get_weight("CV", "NLP"), 1.0)
        # Robotics–CV: sadece AC_4 -> 1.0
        self.assertEqual(g.get_weight("Robotics", "CV"), 1.0)
        # Quantum tek başına görülüyor -> izole düğüm
        self.assertTrue(g.has_node("Quantum"))
        self.assertEqual(g.degree("Quantum"), 0)
        self.assertEqual(g.node_count(), 5)
        self.assertEqual(g.edge_count(), 4)

    def test_university_field_graph(self):
        g = self.factory.build_university_field_graph()
        self.assertEqual(g.name, "Üniversite-Alan")
        # BTÜ'de ML çalışan: AC_1, AC_2 -> 2.0
        self.assertEqual(g.get_weight("BTÜ", "ML"), 2.0)
        # ODTÜ'de Robotics çalışan: AC_4, AC_5 -> 2.0
        self.assertEqual(g.get_weight("ODTÜ", "Robotics"), 2.0)
        self.assertEqual(g.get_weight("BTÜ", "CV"), 1.0)
        self.assertEqual(g.get_weight("Bilkent", "Quantum"), 1.0)
        self.assertEqual(g.get_weight("İTÜ", "Robotics"), 0.0)

    def test_each_build_returns_new_graph(self):
        g1 = self.factory.build_field_graph()
        g1.add_edge("ML", "Quantum", 5.0)
        g2 = self.factory.build_field_graph()
        self.assertIsNot(g1, g2)
        self.assertFalse(g2.has_edge("ML", "Quantum"))

    def test_build_all(self):
        graphs = self.factory.build_all()
        self.assertEqual(set(graphs.keys()), {"academic_field", "similarity", "field", "university_field"})
        for graph in graphs.values():
            self.assertIsInstance(graph, Graph)

    def test_main_build_graphs_uses_factory(self):
        import main

        result = main._build_graphs(make_academics())
        self.assertEqual(len(result), 4)
        for graph in result:
            self.assertIsInstance(graph, Graph)


if __name__ == "__main__":
    unittest.main()
