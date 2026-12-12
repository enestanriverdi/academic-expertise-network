"""
Sorgu 1 - Sorgu 5 birim testleri (tests/fixtures.py'deki 6 kişilik veri ile).
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

import unittest

from analytics.core_queries import (
    bfs_shortest_path,
    component_summary,
    connected_components,
    find_academics_by_field,
    find_academics_by_university,
    get_fields_of_academic,
    index_by_id,
    rank_by_degree,
    top_academics_by_degree,
    top_fields_by_degree,
    top_similar_academics,
)
from builders.graph_factory import GraphFactory
from models.graph import Graph
from tests.fixtures import make_academics


class TestQuery1Listing(unittest.TestCase):
    def setUp(self):
        self.academics = make_academics()
        self.academics_by_id = index_by_id(self.academics)
        self.af_graph = GraphFactory(self.academics).build_academic_field_graph()

    def test_index_by_id(self):
        self.assertEqual(len(self.academics_by_id), 6)
        self.assertEqual(self.academics_by_id["AC_3"].name, "Zeynep Çelik")

    def test_academics_in_ml(self):
        # ML: AC_1 (Ayşe), AC_2 (Mehmet), AC_3 (Zeynep) -> isme göre de bu sırada
        result = find_academics_by_field(self.af_graph, self.academics_by_id, "ML")
        ids = []
        for academic in result:
            ids.append(academic.id)
        self.assertEqual(ids, ["AC_1", "AC_2", "AC_3"])

    def test_field_is_case_insensitive(self):
        result = find_academics_by_field(self.af_graph, self.academics_by_id, " robotics ")
        ids = []
        for academic in result:
            ids.append(academic.id)
        self.assertEqual(ids, ["AC_4", "AC_5"])

    def test_unknown_field_raises(self):
        with self.assertRaises(ValueError):
            find_academics_by_field(self.af_graph, self.academics_by_id, "Biyoloji")

    def test_academic_id_is_not_a_field(self):
        with self.assertRaises(ValueError):
            find_academics_by_field(self.af_graph, self.academics_by_id, "AC_1")

    def test_fields_of_academic(self):
        self.assertEqual(get_fields_of_academic(self.af_graph, "AC_3"), ["CV", "ML", "NLP"])

    def test_fields_of_unknown_academic_raises(self):
        with self.assertRaises(ValueError):
            get_fields_of_academic(self.af_graph, "AC_99")

    def test_academics_by_university(self):
        # BTÜ: AC_1 (Ayşe), AC_2 (Mehmet)
        result = find_academics_by_university(self.academics, "btü")
        ids = []
        for academic in result:
            ids.append(academic.id)
        self.assertEqual(ids, ["AC_1", "AC_2"])

    def test_unknown_university_raises(self):
        with self.assertRaises(ValueError):
            find_academics_by_university(self.academics, "Hacettepe")


class TestQuery2Bfs(unittest.TestCase):
    def setUp(self):
        self.af_graph = GraphFactory(make_academics()).build_academic_field_graph()

    def assert_valid_path(self, path, start, goal):
        self.assertEqual(path[0], start)
        self.assertEqual(path[-1], goal)
        for i in range(len(path) - 1):
            self.assertTrue(self.af_graph.has_edge(path[i], path[i + 1]))

    def test_path_ac2_to_ac5(self):
        # Örnek: AC_2 -> ML -> AC_1 -> CV -> AC_4 -> Robotics -> AC_5 (6 adım, 7 düğüm)
        # Aynı uzunlukta başka yol da var, bu yüzden yolu birebir kontrol etmiyoruz
        path = bfs_shortest_path(self.af_graph, "AC_2", "AC_5")
        self.assertIsNotNone(path)
        self.assertEqual(len(path) - 1, 6)
        self.assert_valid_path(path, "AC_2", "AC_5")

    def test_short_path(self):
        # AC_1 ile AC_2 ortak ML alanı üzerinden 2 adım
        path = bfs_shortest_path(self.af_graph, "AC_1", "AC_2")
        self.assertEqual(path, ["AC_1", "ML", "AC_2"])

    def test_disconnected_returns_none(self):
        # AC_6 sadece Quantum ile bağlı, başka kimse Quantum'da yok
        self.assertIsNone(bfs_shortest_path(self.af_graph, "AC_1", "AC_6"))

    def test_same_start_and_goal(self):
        self.assertEqual(bfs_shortest_path(self.af_graph, "AC_1", "AC_1"), ["AC_1"])

    def test_unknown_node_raises(self):
        with self.assertRaises(ValueError):
            bfs_shortest_path(self.af_graph, "AC_1", "AC_99")
        with self.assertRaises(ValueError):
            bfs_shortest_path(self.af_graph, "AC_99", "AC_1")


class TestQuery3Degree(unittest.TestCase):
    def setUp(self):
        self.academics = make_academics()
        self.factory = GraphFactory(self.academics)
        self.af_graph = self.factory.build_academic_field_graph()

    def test_top_academic_has_most_fields(self):
        # AC_3 = {ML, CV, NLP} -> 3 alan; 2 alanlılar isme göre: Ayşe, Can, Mehmet
        result = top_academics_by_degree(self.af_graph, self.academics, top_n=4)
        ids = []
        for academic, degree in result:
            ids.append((academic.id, degree))
        self.assertEqual(ids, [("AC_3", 3), ("AC_1", 2), ("AC_4", 2), ("AC_2", 2)])

    def test_top_fields(self):
        # ML ve CV 3'er kişi (eşitlikte alfabetik: CV önce), NLP ve Robotics 2'şer, Quantum 1
        result = top_fields_by_degree(self.af_graph, self.factory.all_fields, top_n=5)
        self.assertEqual(result, [("CV", 3), ("ML", 3), ("NLP", 2), ("Robotics", 2), ("Quantum", 1)])

    def test_top_n_limits_result(self):
        result = top_fields_by_degree(self.af_graph, self.factory.all_fields, top_n=2)
        self.assertEqual(len(result), 2)

    def test_rank_by_degree_ties_sorted_by_name(self):
        graph = Graph()
        graph.add_edge("b", "x")
        graph.add_edge("a", "y")
        graph.add_node("c")
        self.assertEqual(rank_by_degree(graph, ["c", "b", "a"]), [("a", 1), ("b", 1), ("c", 0)])

    def test_invalid_top_n_raises(self):
        with self.assertRaises(ValueError):
            rank_by_degree(self.af_graph, ["ML"], top_n=0)
        with self.assertRaises(ValueError):
            top_academics_by_degree(self.af_graph, self.academics, top_n=-1)


class TestQuery4Components(unittest.TestCase):
    def setUp(self):
        self.sim_graph = GraphFactory(make_academics()).build_similarity_graph()

    def test_components(self):
        # {AC_1..AC_5} birbirine bağlı, AC_6 (Quantum) tek başına
        components = connected_components(self.sim_graph)
        self.assertEqual(len(components), 2)
        self.assertEqual(sorted(components[0]), ["AC_1", "AC_2", "AC_3", "AC_4", "AC_5"])
        self.assertEqual(components[1], ["AC_6"])

    def test_summary(self):
        summary = component_summary(self.sim_graph)
        self.assertEqual(summary["count"], 2)
        self.assertEqual(summary["largest_size"], 5)
        self.assertEqual(summary["isolated_count"], 1)
        self.assertEqual(summary["sizes"], [5, 1])

    def test_equal_sizes_sorted_by_first_node(self):
        graph = Graph()
        graph.add_edge("d", "e")
        graph.add_edge("a", "b")
        graph.add_node("z")
        components = connected_components(graph)
        self.assertEqual(components, [["a", "b"], ["d", "e"], ["z"]])

    def test_empty_graph(self):
        summary = component_summary(Graph())
        self.assertEqual(summary["count"], 0)
        self.assertEqual(summary["largest_size"], 0)
        self.assertEqual(summary["sizes"], [])

    def test_long_chain_does_not_hit_recursion_limit(self):
        graph = Graph()
        for i in range(5000):
            graph.add_edge(f"n{i}", f"n{i + 1}")
        self.assertEqual(component_summary(graph)["largest_size"], 5001)


class TestQuery5Similar(unittest.TestCase):
    def setUp(self):
        self.sim_graph = GraphFactory(make_academics()).build_similarity_graph()

    def test_most_similar_to_ac1(self):
        # AC_1 = {ML, CV}
        # AC_3 = {ML, CV, NLP} -> 2/3, AC_2 = {ML, NLP} -> 1/3, AC_4 = {Robotics, CV} -> 1/3
        result = top_similar_academics(self.sim_graph, "AC_1")
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0][0], "AC_3")
        self.assertAlmostEqual(result[0][1], 2 / 3)
        # Eşit skorda id'ye göre sıralı
        self.assertEqual(result[1][0], "AC_2")
        self.assertEqual(result[2][0], "AC_4")
        self.assertAlmostEqual(result[1][1], 1 / 3)
        self.assertAlmostEqual(result[2][1], 1 / 3)

    def test_tie_sorted_by_name(self):
        # AC_2 (Mehmet Kaya) ve AC_4 (Can Demir) ikisi de 1/3 -> isme göre Can önce gelir
        academics_by_id = index_by_id(make_academics())
        result = top_similar_academics(self.sim_graph, "AC_1", academics_by_id=academics_by_id)
        self.assertEqual(result[0][0], "AC_3")
        self.assertEqual(result[1][0], "AC_4")
        self.assertEqual(result[2][0], "AC_2")

    def test_top_n_limits_result(self):
        self.assertEqual(len(top_similar_academics(self.sim_graph, "AC_1", top_n=1)), 1)

    def test_isolated_academic_returns_empty(self):
        self.assertEqual(top_similar_academics(self.sim_graph, "AC_6"), [])

    def test_unknown_academic_raises(self):
        with self.assertRaises(ValueError):
            top_similar_academics(self.sim_graph, "AC_99")


if __name__ == "__main__":
    unittest.main()
