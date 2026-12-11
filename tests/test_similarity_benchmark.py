"""
Benzerlik grafının 3. üyenin benchmark sonucuyla aynı olduğunu gerçek veride kontrol eder.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

import os
import tempfile
import unittest

from analytics.benchmark import compute_similarities_inverted_index
from builders.graph_factory import GraphFactory

DATA_PATH = "data/academics.json"


class TestSimilarityMatchesBenchmark(unittest.TestCase):
    def test_same_edges_and_weights(self):
        if not os.path.exists(DATA_PATH):
            self.skipTest("data/academics.json yok")
        if not os.path.exists("models/data_loader.py"):
            self.skipTest("models/data_loader.py henüz yok")
        from models.data_loader import load_academics

        # Doğrulama raporu proje klasörüne yazılmasın
        report_path = os.path.join(tempfile.mkdtemp(), "rapor.txt")
        academics = load_academics(DATA_PATH, report_path)

        sim_graph = GraphFactory(academics).build_similarity_graph()
        expected, _ = compute_similarities_inverted_index(academics)

        # Benchmark çiftleri (küçük id, büyük id) olarak ve 6 basamağa yuvarlanmış tutuyor
        found = {}
        for u, v, w in sim_graph.edges():
            pair = (min(u, v), max(u, v))
            found[pair] = round(w, 6)

        self.assertEqual(len(found), len(expected))
        self.assertEqual(found, expected)


if __name__ == "__main__":
    unittest.main()
