"""
1. Üye modüllerinin birim testleri: data_loader, normalizer, privacy, crawler, openalex, pipeline.
Çalıştırmak için proje kökünde: python -m unittest tests/test_loader.py
"""

import csv
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

from models.data_loader import load_academics, load_with_report
from scraper import pipeline
from scraper.normalizer import normalize_field, normalize_fields
from scraper.openalex_client import OpenAlexClient
from scraper.privacy import contains_pii, scrub_record
from scraper.uni_crawler import parse_people, split_title
from scraper.universities_config import get_universities


class NormalizerTests(unittest.TestCase):
    def test_aliases(self):
        for raw in ("ML", "machine learning", "Machine  Learning", "MAKİNE ÖĞRENMESİ", "Machine Learning (ML)"):
            self.assertEqual(normalize_field(raw), "Machine Learning", raw)
        self.assertEqual(normalize_field("yapay zeka"), "Artificial Intelligence")
        self.assertEqual(normalize_field("NLP"), "Natural Language Processing")

    def test_generic_and_invalid_dropped(self):
        for raw in ("Computer Science", "", "  ", "x", None, 5, "a" * 100):
            self.assertIsNone(normalize_field(raw))

    def test_unknown_gets_title_case(self):
        self.assertEqual(normalize_field("graph neural networks"), "Graph Neural Networks")

    def test_normalize_fields_split_and_dedupe(self):
        self.assertEqual(normalize_fields("ML; deep learning, machine learning | Robotik"),
                         ["Machine Learning", "Deep Learning", "Robotics"])


class PrivacyTests(unittest.TestCase):
    def test_contains_pii(self):
        self.assertTrue(contains_pii("ali@btu.edu.tr"))
        self.assertTrue(contains_pii("+90 224 300 30 00"))
        self.assertTrue(contains_pii("foto.jpg"))
        self.assertFalse(contains_pii("Machine Learning"))

    def test_scrub_record_whitelist(self):
        rec = {"id": "AC_001", "name": "Ali Veli ali@x.edu.tr", "title": "Prof. Dr.", "university": "U",
               "department": "D", "fields": ["ML", "mail@x.com"], "email": "a@b.c", "phone": "123", "photo": "p.jpg"}
        clean = scrub_record(rec)
        self.assertEqual(set(clean), {"id", "name", "title", "university", "department", "fields"})
        self.assertEqual(clean["name"], "Ali Veli")
        self.assertEqual(clean["fields"], ["ML"])


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write_json(self, data, name="a.json"):
        p = self.dir / name
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return p

    def test_valid_and_invalid_rows_do_not_crash(self):
        p = self._write_json([
            {"id": "A1", "name": "A", "title": "Prof. Dr.", "university": "U1", "department": "CE", "fields": ["ML", "NLP"]},
            {"id": "A2", "name": "B", "university": "", "fields": ["ML"]},                       # üniversite boş
            {"id": "A3", "name": "C", "university": "U2", "fields": []},                         # alan boş
            {"id": "A1", "name": "D", "university": "U3", "fields": ["ML"]},                     # tekrar id
            {"id": "A5", "name": "E", "university": "U4", "department": "", "fields": ["X"], "email": "e@x.com"},
            "bozuk satir",
        ])
        res = load_with_report(p)
        self.assertEqual([a.id for a in res.academics], ["A1", "A5"])
        self.assertEqual(len(res.errors), 4)
        self.assertTrue(any("email" in w for w in res.warnings))
        self.assertIsInstance(res.academics[0].fields, set)
        report = (self.dir / "validation_report.txt").read_text(encoding="utf-8")
        self.assertIn("HATALAR (4)", report)

    def test_missing_and_broken_files(self):
        self.assertEqual(load_academics(self.dir / "yok.json"), [])
        bad = self.dir / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        self.assertEqual(load_academics(bad), [])
        self.assertEqual(load_academics(self.dir / "x.txt"), [])

    def test_csv_pipe_separated(self):
        p = self.dir / "a.csv"
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "name", "title", "university", "department", "fields"])
            w.writerow(["AC_001", "Ayşe Yılmaz", "Prof. Dr.", "BTÜ", "Bilgisayar Mühendisliği", "Machine Learning|Computer Vision"])
            w.writerow(["AC_002", "Boş", "", "BTÜ", "", ""])
        res = load_with_report(p)
        self.assertEqual(len(res.academics), 1)
        self.assertEqual(res.academics[0].fields, {"Machine Learning", "Computer Vision"})
        self.assertEqual(len(res.errors), 1)

    def test_sample_dataset_is_valid(self):
        sample = Path("data/sample_academics.json")
        if sample.exists():
            res = load_with_report(sample, self.dir / "r.txt")
            self.assertEqual(res.errors, [])
            self.assertGreaterEqual(len({a.university for a in res.academics}), 30)


class CrawlerTests(unittest.TestCase):
    HTML = """<div class="p"><h3>Prof. Dr. Ayşe Yılmaz</h3><a href="mailto:a@b.c">a@b.c</a><img src="x.jpg">
              <span class="f">Yapay Zeka; Robotik</span></div>
              <div class="p"><h3>Dr. Öğr. Üyesi Can Demir</h3></div>"""

    def test_split_title(self):
        self.assertEqual(split_title("Doç. Dr. Can Demir"), ("Doç. Dr.", "Can Demir"))
        self.assertEqual(split_title("Can Demir"), ("", "Can Demir"))

    def test_parse_people_ignores_pii(self):
        people = parse_people(self.HTML, {"card": ".p", "name": "h3", "fields": ".f"})
        self.assertEqual([p["name"] for p in people], ["Ayşe Yılmaz", "Can Demir"])
        self.assertEqual(people[0]["title"], "Prof. Dr.")
        self.assertNotIn("@", json.dumps(people))


class OpenAlexTests(unittest.TestCase):
    @staticmethod
    def _author(name, cs=True):
        field = {"display_name": "Computer Science" if cs else "Medicine"}
        return {"display_name": name, "works_count": 50, "topics": [
            {"display_name": "Deep Learning Methods", "subfield": {"display_name": "Artificial Intelligence"}, "field": field},
            {"display_name": "Image Segmentation", "subfield": {"display_name": "Computer Vision"}, "field": field},
            {"display_name": "Neural Nets", "subfield": {"display_name": "Artificial Intelligence"}, "field": field},
        ]}

    def test_fetch_authors_filters_non_cs(self):
        client = OpenAlexClient(pause=0)
        pages = [{"results": [self._author("A"), self._author("B", cs=False)], "meta": {"next_cursor": None}}]
        with mock.patch.object(client, "_get", side_effect=pages):
            authors = client.fetch_authors("I1", max_authors=10, topic_level="subfield")
        self.assertEqual([a["name"] for a in authors], ["A"])
        self.assertEqual(authors[0]["fields"], ["Artificial Intelligence", "Computer Vision"])

    def test_resolve_institution_prefers_exact(self):
        client = OpenAlexClient(pause=0)
        resp = {"results": [{"id": "https://openalex.org/I9", "display_name": "Bursa Uludağ Hospital", "works_count": 999},
                            {"id": "https://openalex.org/I1", "display_name": "Bursa Technical University", "works_count": 10}]}
        with mock.patch.object(client, "_get", return_value=resp):
            self.assertEqual(client.resolve_institution("Bursa Technical University")[0], "I1")


class PipelineTests(unittest.TestCase):
    def test_end_to_end_with_fake_openalex(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake = lambda uni, client, args: [
                {"name": "Ali Veli", "fields": ["ML", "deep learning", "Computer Science"]},
                {"name": "Ali  Veli", "fields": ["Robotik"]},          # aynı kişi (tekrar)
                {"name": "Boş Kişi", "fields": ["Computer Science"]},   # genel -> alanı boş kalır -> elenir
            ]
            args = Namespace(max_per_uni=10, max_fields=5, topic_level="topic", limit_universities=3,
                             use_crawler=False, refresh=False)
            with mock.patch.object(pipeline, "collect_openalex", fake), \
                 mock.patch.object(pipeline, "DATA_DIR", tmp), mock.patch("scraper.pipeline.OpenAlexClient"):
                self.assertEqual(pipeline.run(args), 0)
            data = json.loads((tmp / "academics.json").read_text(encoding="utf-8"))
            self.assertEqual(len(data), 3)                               # 3 üniversite x 1 kişi
            self.assertEqual(data[0]["id"], "AC_001")
            self.assertEqual(data[0]["fields"], ["Machine Learning", "Deep Learning", "Robotics"])
            self.assertTrue((tmp / "academics.csv").exists())
            self.assertTrue((tmp / "validation_report.txt").exists())
            self.assertTrue((tmp / "cleaning_stats.json").exists())


class ConfigTests(unittest.TestCase):
    def test_at_least_30_unique_universities(self):
        names = [u.name for u in get_universities()]
        self.assertGreaterEqual(len(set(names)), 30)
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
