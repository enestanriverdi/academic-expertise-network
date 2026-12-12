"""
Graph sınıfının birim testleri.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

import os
import unittest

from analytics.advanced_queries import GraphProtocol
from models.graph import Graph


def make_triangle() -> Graph:
    g = Graph("Üçgen")
    g.add_edge("a", "b", 1)
    g.add_edge("b", "c", 2)
    g.add_edge("a", "c", 3)
    return g


class TestGraph(unittest.TestCase):

    def test_add_edge_is_undirected_and_float(self):
        g = Graph()
        g.add_edge("a", "b", 2)
        self.assertEqual(g.get_weight("a", "b"), 2.0)
        self.assertEqual(g.get_weight("b", "a"), 2.0)
        self.assertIsInstance(g.get_weight("a", "b"), float)

    def test_add_edge_adds_missing_nodes(self):
        g = Graph()
        g.add_edge("a", "b")
        self.assertTrue(g.has_node("a"))
        self.assertTrue(g.has_node("b"))
        self.assertEqual(g.get_weight("a", "b"), 1.0)

    def test_add_edge_overwrites_weight(self):
        g = Graph()
        g.add_edge("a", "b", 2)
        g.add_edge("a", "b", 5)
        self.assertEqual(g.get_weight("b", "a"), 5.0)

    def test_self_loop_raises(self):
        g = Graph()
        with self.assertRaises(ValueError):
            g.add_edge("a", "a")

    def test_invalid_weight_raises(self):
        g = Graph()
        with self.assertRaises(ValueError):
            g.add_edge("a", "b", "x")
        # None TypeError verir, ValueError'a çevrilmeli
        with self.assertRaises(ValueError):
            g.add_edge("a", "b", None)

    def test_add_node_keeps_neighbors(self):
        g = Graph()
        g.add_edge("a", "b")
        g.add_node("a")
        self.assertEqual(g.degree("a"), 1)

    def test_increase_weight_twice(self):
        g = Graph()
        g.increase_weight("a", "b")
        g.increase_weight("a", "b")
        # kenar yoktu -> 1.0, sonra 1.0 + 1.0 = 2.0
        self.assertEqual(g.get_weight("a", "b"), 2.0)
        self.assertEqual(g.get_weight("b", "a"), 2.0)

    def test_get_neighbors_returns_copy(self):
        g = Graph()
        g.add_edge("a", "b", 1)
        neighbors = g.get_neighbors("a")
        neighbors["b"] = 5
        neighbors["c"] = 7
        self.assertEqual(g.get_weight("a", "b"), 1.0)
        self.assertFalse(g.has_edge("a", "c"))

    def test_missing_node_queries(self):
        g = Graph()
        self.assertEqual(g.get_neighbors("yok"), {})
        self.assertEqual(g.degree("yok"), 0)
        self.assertEqual(g.get_weight("yok", "yok2"), 0.0)
        self.assertEqual(g.weighted_degree("yok"), 0.0)

    def test_triangle_edges(self):
        g = make_triangle()
        self.assertEqual(g.edge_count(), 3)
        self.assertEqual(len(g.edges()), 3)
        self.assertEqual(g.node_count(), 3)
        self.assertEqual(len(g), 3)

    def test_weighted_degree(self):
        g = make_triangle()
        # b'nin kenarları: a-b = 1, b-c = 2 -> 3.0
        self.assertEqual(g.weighted_degree("b"), 3.0)

    def test_remove_node(self):
        g = make_triangle()
        g.remove_node("b")
        self.assertFalse(g.has_node("b"))
        for node in g.nodes():
            self.assertNotIn("b", g.get_neighbors(node))
        self.assertEqual(g.edge_count(), 1)

    def test_remove_edge(self):
        g = make_triangle()
        g.remove_edge("a", "b")
        self.assertFalse(g.has_edge("a", "b"))
        self.assertFalse(g.has_edge("b", "a"))
        self.assertEqual(g.edge_count(), 2)

    def test_remove_missing_raises(self):
        g = make_triangle()
        with self.assertRaises(KeyError):
            g.remove_node("yok")
        with self.assertRaises(KeyError):
            g.remove_edge("a", "yok")

    def test_contains_and_repr(self):
        g = Graph("Benzerlik")
        g.add_edge("a", "b")
        self.assertIn("a", g)
        self.assertNotIn("z", g)
        self.assertEqual(repr(g), "Graph(name='Benzerlik', nodes=2, edges=1)")

    def test_graph_protocol(self):
        self.assertTrue(isinstance(Graph(), GraphProtocol))

    def test_no_networkx_in_source(self):
        path = os.path.join(os.path.dirname(__file__), "..", "models", "graph.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        self.assertNotIn("networkx", source)


if __name__ == "__main__":
    unittest.main()
