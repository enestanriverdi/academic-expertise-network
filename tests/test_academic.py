"""
Academic sınıfı ve jaccard_similarity birim testleri.
Sorumlu: 2. Üye (feature/graph-core)
Çalıştırmak için: python -m unittest tests.test_academic -v
"""

from __future__ import annotations

import os
import tempfile
import unittest

from models.academic import Academic, jaccard_similarity
from tests.fixtures import make_academics

SAMPLE_PATH = "data/sample_academics.json"
LOADER_PATH = "models/data_loader.py"


class TestJaccard(unittest.TestCase):
    def test_basic_value(self):
        # ortak {b} = 1, birleşim {a, b, c} = 3 -> 1/3
        self.assertAlmostEqual(jaccard_similarity({"a", "b"}, {"b", "c"}), 1 / 3)

    def test_both_empty(self):
        self.assertEqual(jaccard_similarity(set(), set()), 0.0)

    def test_symmetric(self):
        a = {"ML", "CV"}
        b = {"ML", "CV", "NLP"}
        self.assertEqual(jaccard_similarity(a, b), jaccard_similarity(b, a))


class TestAcademicCreate(unittest.TestCase):
    def test_fields_cleaned(self):
        ac = Academic(id="AC_1", name="Ayşe Yılmaz", title="Prof. Dr.",
                      university="BTÜ", department="Bilgisayar", fields=["ML", " ", "CV"])
        self.assertEqual(ac.fields, {"ML", "CV"})

    def test_strings_stripped(self):
        ac = Academic(id=" AC_1 ", name="  Ayşe Yılmaz ", title=" Prof. Dr. ",
                      university=" BTÜ ", department=" Bilgisayar ", fields=(" ML ",))
        self.assertEqual(ac.id, "AC_1")
        self.assertEqual(ac.name, "Ayşe Yılmaz")
        self.assertEqual(ac.title, "Prof. Dr.")
        self.assertEqual(ac.university, "BTÜ")
        self.assertEqual(ac.department, "Bilgisayar")
        self.assertEqual(ac.fields, {"ML"})

    def test_empty_id_raises(self):
        with self.assertRaises(ValueError):
            Academic(id="  ", name="Ayşe Yılmaz", title="", university="", department="")

    def test_empty_name_raises(self):
        with self.assertRaises(ValueError):
            Academic(id="AC_1", name="", title="", university="", department="")

    def test_other_fields_can_be_empty(self):
        ac = Academic(id="AC_1", name="Ayşe Yılmaz", title="", university="", department="")
        self.assertEqual(ac.fields, set())


class TestAcademicMethods(unittest.TestCase):
    def setUp(self):
        self.academics = make_academics()
        self.ac1 = self.academics[0]
        self.ac2 = self.academics[1]
        self.ac3 = self.academics[2]
        self.ac4 = self.academics[3]
        self.ac5 = self.academics[4]

    def test_full_name(self):
        self.assertEqual(self.ac1.full_name, "Prof. Dr. Ayşe Yılmaz")

    def test_full_name_no_repeat_title(self):
        ac = Academic(id="X", name="Prof. Dr. Ayşe Yılmaz", title="Prof. Dr.",
                      university="BTÜ", department="")
        self.assertEqual(ac.full_name, "Prof. Dr. Ayşe Yılmaz")

    def test_full_name_without_title(self):
        ac = Academic(id="X", name="Ayşe Yılmaz", title="", university="BTÜ", department="")
        self.assertEqual(ac.full_name, "Ayşe Yılmaz")

    def test_str(self):
        self.assertEqual(str(self.ac1), "Prof. Dr. Ayşe Yılmaz (BTÜ)")

    def test_common_fields(self):
        # AC_1 = {ML, CV}, AC_3 = {ML, CV, NLP} -> ortak {ML, CV}
        self.assertEqual(self.ac1.common_fields(self.ac3), {"ML", "CV"})

    def test_similarity_to(self):
        # AC_1 = {ML, CV}, AC_3 = {ML, CV, NLP} -> ortak 2, birleşim 3 -> 2/3
        self.assertAlmostEqual(self.ac1.similarity_to(self.ac3), 2 / 3)
        # AC_1 = {ML, CV}, AC_2 = {ML, NLP} -> ortak 1, birleşim 3 -> 1/3
        self.assertAlmostEqual(self.ac1.similarity_to(self.ac2), 1 / 3)
        # AC_4 = {Robotics, CV}, AC_5 = {Robotics} -> ortak 1, birleşim 2 -> 1/2
        self.assertAlmostEqual(self.ac4.similarity_to(self.ac5), 1 / 2)
        # AC_1 = {ML, CV}, AC_4 = {Robotics, CV} -> ortak 1, birleşim 3 -> 1/3
        self.assertAlmostEqual(self.ac1.similarity_to(self.ac4), 1 / 3)

    def test_same_id_equal_and_same_hash(self):
        a = Academic(id="AC_1", name="Ayşe Yılmaz", title="", university="BTÜ", department="")
        b = Academic(id="AC_1", name="Başka İsim", title="", university="İTÜ", department="")
        self.assertEqual(a, b)
        self.assertEqual(hash(a), hash(b))
        academic_set = {a, b}
        self.assertEqual(len(academic_set), 1)

    def test_different_id_not_equal(self):
        self.assertNotEqual(self.ac1, self.ac2)

    def test_to_dict_fields_sorted_list(self):
        data = self.ac3.to_dict()
        self.assertEqual(data["fields"], ["CV", "ML", "NLP"])

    def test_round_trip(self):
        copy = Academic.from_dict(self.ac3.to_dict())
        self.assertEqual(copy, self.ac3)
        self.assertEqual(copy.name, self.ac3.name)
        self.assertEqual(copy.title, self.ac3.title)
        self.assertEqual(copy.university, self.ac3.university)
        self.assertEqual(copy.department, self.ac3.department)
        self.assertEqual(copy.fields, self.ac3.fields)


class TestDataLoaderCompat(unittest.TestCase):
    # data_loader 1. üyenin branch'inde, merge olana kadar bu testler atlanır
    def setUp(self):
        if not os.path.exists(LOADER_PATH):
            self.skipTest("models/data_loader.py henüz yok")

    def test_make_academic_keywords(self):
        from models import data_loader

        ac = data_loader._make_academic(id="AC_1", name="Ayşe Yılmaz", title="Prof. Dr.",
                                        university="BTÜ", department="Bilgisayar",
                                        fields={"ML", "CV"})
        self.assertIsInstance(ac, Academic)
        self.assertEqual(ac.fields, {"ML", "CV"})

    def test_load_sample_file(self):
        if not os.path.exists(SAMPLE_PATH):
            self.skipTest("data/sample_academics.json bulunamadı")
        from models import data_loader

        # Rapor dosyası proje klasörünü kirletmesin diye geçici klasöre yazılıyor
        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = os.path.join(temp_dir, "validation_report.txt")
            academics = data_loader.load_academics(SAMPLE_PATH, report_path)
        self.assertGreater(len(academics), 0)
        for ac in academics:
            self.assertIsInstance(ac, Academic)


if __name__ == "__main__":
    unittest.main()
