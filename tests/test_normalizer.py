"""normalizer.py için ek regresyon testleri (1. Üye).

Özellikle OpenAlex konu adlarının virgülden bölünerek "And Type Systems" gibi
anlamsız etiketler üretmesi hatasının geri gelmemesini güvenceye alır.
"""

import unittest

from scraper.normalizer import normalize_field, normalize_fields, split_free_text


class NormalizerRegressionTests(unittest.TestCase):
    def test_list_items_with_commas_are_not_split(self):
        self.assertEqual(
            normalize_fields(["Logic, programming, and type systems"]),
            ["Logic, Programming, and Type Systems"],
        )
        self.assertEqual(
            normalize_fields(["Psychiatry, Mental Health, Neuroscience"]),
            ["Psychiatry, Mental Health, Neuroscience"],
        )

    def test_free_text_string_still_splits_on_commas(self):
        self.assertEqual(
            normalize_fields("ML, NLP; Robotik"),
            ["Machine Learning", "Natural Language Processing", "Robotics"],
        )
        self.assertEqual(split_free_text(["ML, NLP", "Robotik; IoT"]), ["ML", "NLP", "Robotik", "IoT"])

    def test_acronyms_and_compounds_are_preserved(self):
        self.assertEqual(normalize_field("IoT and Edge/fog Computing"), "IoT and Edge/Fog Computing")
        self.assertEqual(normalize_field("Machine Learning and ELM"), "Machine Learning and ELM")
        self.assertEqual(normalize_field("Peer-To-Peer Network Technologies"), "Peer-to-Peer Network Technologies")
        self.assertEqual(normalize_field("DEEP LEARNING FOR VISION"), "Deep Learning for Vision")

    def test_known_typo_is_fixed(self):
        self.assertEqual(normalize_field("Edcuational Technology Systems"), "Educational Technology Systems")

    def test_vacuous_labels_are_dropped(self):
        for raw in ("Computer Science and Engineering", "Engineering and Information Technology"):
            self.assertIsNone(normalize_field(raw), raw)

    def test_dedupe_keeps_first_seen_order(self):
        self.assertEqual(
            normalize_fields(["machine learning", "ML", "Robotics", "robotik"]),
            ["Machine Learning", "Robotics"],
        )


if __name__ == "__main__":
    unittest.main()
