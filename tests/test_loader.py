"""
1. Üye modüllerinin birim testleri: data_loader, normalizer, privacy, crawler, openalex, pipeline.
Çalıştırmak için proje kökünde: python -m unittest tests/test_loader.py
"""

import csv
from collections import Counter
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
from scraper.uni_crawler import DepartmentCrawler, parse_people, split_title
from scraper.universities_config import University, get_universities, validate_universities


class NormalizerTests(unittest.TestCase):
    def test_aliases(self):
        for raw in ("ML", "machine learning", "Machine  Learning", "MAKİNE ÖĞRENMESİ", "Machine Learning (ML)"):
            self.assertEqual(normalize_field(raw), "Machine Learning", raw)
        self.assertEqual(normalize_field("yapay zeka"), "Artificial Intelligence")
        self.assertEqual(normalize_field("NLP"), "Natural Language Processing")

    def test_composite_concepts_are_not_collapsed(self):
        self.assertEqual(
            normalize_fields("Yapay Zeka ve Makine Öğrenmesi"),
            ["Artificial Intelligence", "Machine Learning"],
        )
        self.assertEqual(
            normalize_fields("Artificial Intelligence and Machine Learning"),
            ["Artificial Intelligence", "Machine Learning"],
        )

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

    def test_technical_numbers_are_not_misclassified_as_phones(self):
        for text in (
            "IPv4 and IPv6 protocols",
            "IEEE 802.11 wireless networks",
            "Deep Learning with 3D data",
            "Computer Architecture 2024",
        ):
            self.assertFalse(contains_pii(text), text)
        self.assertTrue(contains_pii("Call +90 532 123 45 67"))

    def test_scrub_record_accepts_pipe_separated_fields(self):
        clean = scrub_record({"fields": "Machine Learning|ali@example.edu.tr|Cryptography"})
        self.assertEqual(clean["fields"], ["Machine Learning", "Cryptography"])

    def test_scrub_record_whitelist(self):
        rec = {"id": "AC_001", "name": "Ali Veli ali@x.edu.tr", "title": "Prof. Dr.", "university": "U",
               "department": "D", "fields": ["ML", "mail@x.com"], "email": "a@b.c", "phone": "123", "photo": "p.jpg"}
        clean = scrub_record(rec)
        self.assertEqual(set(clean), {"id", "name", "title", "university", "department", "fields"})
        self.assertEqual(clean["name"], "Ali Veli")
        self.assertEqual(clean["fields"], ["ML"])

    def test_scrub_text_removes_image_file_names(self):
        from scraper.privacy import scrub_text
        self.assertEqual(scrub_text("Ayşe Yılmaz ayse.jpg"), "Ayşe Yılmaz")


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
        self.assertEqual([a.id for a in res.academics], ["A1"])
        self.assertEqual(len(res.errors), 5)
        self.assertTrue(any("email" in w for w in res.warnings))
        self.assertIsInstance(res.academics[0].fields, set)
        report = (self.dir / "validation_report.txt").read_text(encoding="utf-8")
        self.assertIn("HATALAR (5)", report)

    def test_missing_and_broken_files(self):
        self.assertEqual(load_academics(self.dir / "yok.json"), [])
        bad = self.dir / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        self.assertEqual(load_academics(bad), [])
        self.assertEqual(load_academics(self.dir / "x.txt"), [])

    def test_csv_missing_required_header_is_rejected(self):
        p = self.dir / "missing_headers.csv"
        p.write_text("id,name,university,fields\nA1,Ayşe,BTÜ,ML\n", encoding="utf-8")
        result = load_with_report(p, self.dir / "missing_headers_report.txt")
        self.assertEqual(result.academics, [])
        self.assertTrue(any("department" in error for error in result.errors))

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

    def test_loader_removes_personal_data_from_allowed_fields(self):
        p = self._write_json([
            {"id": "P1", "name": "Ali Veli ali@example.edu.tr", "title": "Prof. Dr.",
             "university": "Örnek Üniversitesi", "department": "Bilgisayar Mühendisliği",
             "fields": ["Machine Learning", "contact: ali@example.edu.tr"]}
        ])
        result = load_with_report(p, self.dir / "privacy_report.txt")
        self.assertEqual(len(result.academics), 1)
        self.assertEqual(result.academics[0].name, "Ali Veli")
        self.assertEqual(result.academics[0].fields, {"Machine Learning"})
        self.assertTrue(any("temizlendi" in warning for warning in result.warnings))

    def test_non_string_text_field_is_rejected(self):
        p = self._write_json([{
            "id": "BAD1", "name": 123, "title": "",
            "university": "BTÜ", "department": "Bilgisayar Mühendisliği",
            "fields": ["Machine Learning"],
        }])
        result = load_with_report(p, self.dir / "type_report.txt")
        self.assertEqual(result.academics, [])
        self.assertEqual(result.skipped_rows, 1)
        self.assertTrue(any("metin türünde değil" in error for error in result.errors))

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
        self.assertEqual(split_title("Assistant Professor Jane Doe"), ("Assistant Professor", "Jane Doe"))
        self.assertEqual(split_title("Assoc. Prof. Dr. John Smith"), ("Assoc. Prof. Dr.", "John Smith"))
        self.assertEqual(split_title("Can Demir"), ("", "Can Demir"))

    def test_parse_people_ignores_pii(self):
        people = parse_people(self.HTML, {"card": ".p", "name": "h3", "fields": ".f"})
        self.assertEqual([p["name"] for p in people], ["Ayşe Yılmaz", "Can Demir"])
        self.assertEqual(people[0]["title"], "Prof. Dr.")
        self.assertNotIn("@", json.dumps(people))

    def test_robots_disallow_is_respected(self):
        response = mock.Mock(status_code=200, text="User-agent: *\nDisallow: /\n")
        crawler = DepartmentCrawler()
        with mock.patch("scraper.uni_crawler.requests.get", return_value=response):
            self.assertFalse(crawler.allowed("https://example.edu/ceng/faculty"))

    def test_robots_fetch_failure_fails_closed(self):
        import requests
        crawler = DepartmentCrawler()
        with mock.patch("scraper.uni_crawler.requests.get", side_effect=requests.RequestException("offline")):
            self.assertFalse(crawler.allowed("https://example.edu/ceng/faculty"))

    def test_robots_404_means_no_published_rules(self):
        response = mock.Mock(status_code=404, text="")
        crawler = DepartmentCrawler()
        with mock.patch("scraper.uni_crawler.requests.get", return_value=response):
            self.assertTrue(crawler.allowed("https://example.edu/ceng/faculty"))


class OpenAlexTests(unittest.TestCase):
    @staticmethod
    def _author(name, cs=True):
        field = {"display_name": "Computer Science" if cs else "Medicine"}
        return {"id": f"https://openalex.org/A{name.replace(' ', '')}", "display_name": name, "works_count": 50, "topics": [
            {"display_name": "Deep Learning Methods", "subfield": {"display_name": "Artificial Intelligence"}, "field": field},
            {"display_name": "Image Segmentation", "subfield": {"display_name": "Computer Vision"}, "field": field},
            {"display_name": "Neural Nets", "subfield": {"display_name": "Artificial Intelligence"}, "field": field},
        ]}

    def test_fetch_authors_accepts_single_cs_topic(self):
        client = OpenAlexClient(pause=0)
        author = self._author("Tek Konulu Araştırmacı")
        author["topics"] = author["topics"][:1]
        pages = [{"results": [author]}, {"results": []}]
        with mock.patch.object(client, "_get", side_effect=pages):
            authors = client.fetch_authors("I1", max_authors=10, topic_level="topic")
        self.assertEqual(len(authors), 1)

    def test_fetch_authors_filters_non_cs(self):
        client = OpenAlexClient(pause=0)
        pages = [{"results": [self._author("A"), self._author("B", cs=False)]}, {"results": []}]
        with mock.patch.object(client, "_get", side_effect=pages):
            authors = client.fetch_authors("I1", max_authors=10, topic_level="subfield")
        self.assertEqual([a["name"] for a in authors], ["A"])
        self.assertEqual(authors[0]["fields"], ["Artificial Intelligence", "Computer Vision"])
        self.assertEqual(authors[0]["openalex_id"], "AA")

    def test_fetch_authors_uses_basic_page_pagination(self):
        client = OpenAlexClient(pause=0)
        # İlk sayfa tam 100 kayıt olmalı ki istemci ikinci sayfaya geçsin.
        first_results = [self._author("A")] + [self._author(f"Non-CS-{i}", cs=False) for i in range(99)]
        first = {"results": first_results}
        second = {"results": [self._author("B")]}
        with mock.patch.object(client, "_get", side_effect=[first, second]) as get:
            authors = client.fetch_authors("I1", max_authors=10, topic_level="topic")
        self.assertEqual([a["name"] for a in authors], ["A", "B"])
        self.assertEqual([call.args[1]["page"] for call in get.call_args_list], [1, 2])

    def test_permanent_http_error_is_not_retried(self):
        import requests
        from scraper.openalex_client import OpenAlexHTTPError

        class Response:
            status_code = 404
            def raise_for_status(self):
                raise requests.HTTPError("404")

        client = OpenAlexClient(pause=0, max_retries=4)
        with mock.patch.object(client.session, "get", return_value=Response()) as get:
            with self.assertRaises(OpenAlexHTTPError):
                client._get("/missing", {})
            self.assertEqual(get.call_count, 1)

    def test_resolve_institution_prefers_exact(self):
        client = OpenAlexClient(pause=0)
        resp = {"results": [{"id": "https://openalex.org/I9", "display_name": "Bursa Uludağ Hospital", "works_count": 999},
                            {"id": "https://openalex.org/I1", "display_name": "Bursa Technical University", "works_count": 10}]}
        with mock.patch.object(client, "_get", return_value=resp):
            self.assertEqual(client.resolve_institution("Bursa Technical University")[0], "I1")

    def test_resolve_institution_rejects_unrelated_high_volume_result(self):
        client = OpenAlexClient(pause=0)
        resp = {"results": [
            {"id": "https://openalex.org/I9", "display_name": "Bursa City Hospital", "works_count": 999999},
            {"id": "https://openalex.org/I1", "display_name": "Bursa Technical University Hospital", "works_count": 10},
        ]}
        with mock.patch.object(client, "_get", return_value=resp):
            self.assertIsNone(client.resolve_institution("Bursa Technical University"))


class PipelineTests(unittest.TestCase):
    def test_corrupt_openalex_cache_is_refetched(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            uni = get_universities()[0]
            cache = tmp_path / f"openalex_{uni.slug}.json"
            cache.write_text("{broken", encoding="utf-8")
            args = Namespace(refresh=False, max_per_uni=10, max_fields=5, topic_level="topic")
            client = mock.Mock()
            client.resolve_institution.return_value = ("I123", "Bursa Technical University")
            client.fetch_authors.return_value = [{"name": "Test User", "fields": ["Machine Learning"]}]
            with mock.patch.object(pipeline, "RAW_DIR", tmp_path):
                result = pipeline.collect_openalex(uni, client, args)
            self.assertEqual(result[0]["name"], "Test User")
            saved = json.loads(cache.read_text(encoding="utf-8"))
            self.assertEqual(saved["institution_id"], "I123")
            self.assertEqual(saved["records"], result)
            self.assertEqual(saved["schema_version"], 2)
            self.assertEqual(saved["query"]["max_authors"], 10)
            client.resolve_institution.assert_called_once_with(uni.openalex_name)

    def test_valid_cache_is_reused_without_network_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            uni = get_universities()[0]
            args = Namespace(refresh=False, max_per_uni=10, max_fields=5, min_works=5, topic_level="topic")
            query = pipeline._cache_query(args)
            cache = tmp_path / f"openalex_{uni.slug}.json"
            cache.write_text(json.dumps({
                "schema_version": 2,
                "university": uni.name,
                "openalex_name": uni.openalex_name,
                "institution_id": "I123",
                "institution_display_name": uni.openalex_name,
                "query": query,
                "records": [{"name": "Cached", "fields": ["ML"], "openalex_id": "A1"}],
            }), encoding="utf-8")
            client = mock.Mock()
            with mock.patch.object(pipeline, "RAW_DIR", tmp_path):
                result = pipeline.collect_openalex(uni, client, args)
            self.assertEqual(result[0]["name"], "Cached")
            client.resolve_institution.assert_not_called()
            client.fetch_authors.assert_not_called()

    def test_cache_is_invalidated_when_query_parameters_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            uni = get_universities()[0]
            cache = tmp_path / f"openalex_{uni.slug}.json"
            cache.write_text(json.dumps({
                "schema_version": 2,
                "university": uni.name,
                "institution_id": "I123",
                "institution_display_name": uni.openalex_name,
                "query": {"max_authors": 5, "max_fields": 5, "min_works": 5,
                          "topic_level": "topic", "computer_science_only": True},
                "records": [{"name": "Stale", "fields": ["ML"]}],
            }), encoding="utf-8")
            args = Namespace(refresh=False, max_per_uni=10, max_fields=5, min_works=5, topic_level="topic")
            client = mock.Mock()
            client.resolve_institution.return_value = ("I123", uni.openalex_name)
            client.fetch_authors.return_value = [{"name": "Fresh", "fields": ["ML"]}]
            with mock.patch.object(pipeline, "RAW_DIR", tmp_path):
                result = pipeline.collect_openalex(uni, client, args)
            self.assertEqual(result[0]["name"], "Fresh")
            client.fetch_authors.assert_called_once()

    def test_distinct_openalex_ids_with_same_name_are_not_merged(self):
        uni = get_universities()[0]
        records = pipeline.build_records(
            uni,
            [
                {"openalex_id": "A111", "name": "Alex Kim", "fields": ["Machine Learning"]},
                {"openalex_id": "A222", "name": "Alex Kim", "fields": ["Computer Vision"]},
            ],
            [{"name": "Alex Kim", "title": "Dr.", "fields": ["Cryptography"]}],
        )
        final, _ = pipeline.finalize(records)
        self.assertEqual(len(final), 3)
        self.assertEqual(
            {tuple(record["_provenance"]["openalex_ids"]) for record in final},
            {("A111",), ("A222",), ()},
        )

    def test_pipeline_preserves_provenance_outside_public_contract(self):
        uni = get_universities()[0]
        records = pipeline.build_records(
            uni,
            [{"openalex_id": "A123", "name": "Mehmet Özay", "fields": ["ML"]}],
            [{"name": "Mehmet Ozay", "title": "Dr.", "fields": ["Cryptography"]}],
        )
        final, _ = pipeline.finalize(records)
        self.assertEqual(final[0]["_provenance"]["sources"], ["department_website", "openalex"])
        self.assertEqual(final[0]["_provenance"]["openalex_ids"], ["A123"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            pipeline.save_outputs(final, out)
            pipeline.write_stats(final, {}, Counter(), out)
            public = json.loads((out / "academics.json").read_text(encoding="utf-8"))
            provenance = json.loads((out / "record_provenance.json").read_text(encoding="utf-8"))
            self.assertNotIn("_provenance", public[0])
            self.assertEqual(provenance[public[0]["id"]]["openalex_ids"], ["A123"])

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
        self.assertEqual(validate_universities(), [])

    def test_at_least_30_openalex_ids_are_pinned_and_unique(self):
        institutions = get_universities()
        ids = [item.openalex_id for item in institutions if item.openalex_id]
        self.assertGreaterEqual(len(ids), 30)
        self.assertEqual(len(ids), len(set(ids)))

    def test_duplicate_openalex_ids_are_rejected(self):
        invalid = [
            University("Birinci", "First", openalex_id="I12345"),
            University("İkinci", "Second", openalex_id="I12345"),
        ]
        errors = validate_universities(invalid)
        self.assertTrue(any("tekrar eden OpenAlex kurum ID" in error for error in errors))

    def test_openalex_institution_audit_reports_matches_and_mismatches(self):
        class FakeClient:
            def resolve_institution(self, name):
                return {
                    "First": ("I12345", "First"),
                    "Second": ("I99999", "Second"),
                    "Third": None,
                }[name]

        universities = [
            University("Birinci", "First", openalex_id="I12345"),
            University("İkinci", "Second", openalex_id="I22222"),
            University("Üçüncü", "Third"),
        ]
        with tempfile.TemporaryDirectory() as temp:
            audit, success = pipeline.verify_openalex_institutions(FakeClient(), universities, Path(temp))
            self.assertFalse(success)
            self.assertEqual([row["status"] for row in audit], ["id_match", "id_mismatch", "not_found"])
            report = json.loads((Path(temp) / "openalex_institution_audit.json").read_text(encoding="utf-8"))
            self.assertEqual(report["checked_universities"], 3)
            self.assertEqual(report["verified_pinned_ids"], 1)

    def test_crawler_configuration_has_required_selectors(self):
        configured = [u for u in get_universities() if u.dept_url]
        self.assertGreaterEqual(len(configured), 1)
        for university in configured:
            self.assertIn("card", university.selectors)
            self.assertIn("name", university.selectors)

    def test_invalid_university_configuration_is_reported(self):
        invalid = [
            University("Örnek", "Example", dynamic=True),
            University("Örnek", "Example", dept_url="file:///tmp/page.html", selectors={"card": ".p"}),
        ]
        errors = validate_universities(invalid)
        self.assertTrue(any("dynamic=True" in error for error in errors))
        self.assertTrue(any("tekrar eden üniversite adı" in error for error in errors))
        self.assertTrue(any("HTTP(S) URL" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
