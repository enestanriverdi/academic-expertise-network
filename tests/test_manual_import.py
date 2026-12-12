"""manual_import.py ve pipeline entegrasyonu testleri (1. Üye)."""

import tempfile
import unittest
from pathlib import Path

from scraper.manual_import import SOURCE_TAG, read_manual_csv, write_template
from scraper.pipeline import build_records, finalize
from scraper.universities_config import University

UNIS = [
    University("Bursa Teknik Üniversitesi", "Bursa Technical University"),
    University("Gazi Üniversitesi", "Gazi University"),
]


def _csv(text: str) -> Path:
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    handle.write(text)
    handle.close()
    return Path(handle.name)


class ManualImportTests(unittest.TestCase):
    def test_valid_rows_title_split_and_university_aliases(self):
        path = _csv(
            "university,name,title,fields\n"
            "bursa teknik universitesi,Prof. Dr. Ayşe Yılmaz,,ML; deep learning\n"
            "Gazi University,Can Demir,Doç. Dr.,Robotics|Computer Vision\n"
        )
        result = read_manual_csv(path, UNIS)
        self.assertEqual(result.accepted, 2)
        bursa = result.people_by_university["Bursa Teknik Üniversitesi"][0]
        self.assertEqual((bursa["name"], bursa["title"]), ("Ayşe Yılmaz", "Prof. Dr."))
        self.assertEqual(bursa["_source"], SOURCE_TAG)
        gazi = result.people_by_university["Gazi Üniversitesi"][0]
        self.assertEqual(gazi["fields"], ["Robotics", "Computer Vision"])

    def test_semicolon_delimiter_and_bom(self):
        path = _csv("\ufeffuniversity;name;title;fields\nGazi Üniversitesi;Ali Veli;Dr.;Databases, Big Data\n")
        result = read_manual_csv(path, UNIS)
        self.assertEqual(result.accepted, 1)
        self.assertEqual(result.people_by_university["Gazi Üniversitesi"][0]["fields"], ["Databases", "Big Data"])

    def test_bad_rows_are_rejected_without_crashing(self):
        path = _csv(
            "university,name,title,fields,email\n"
            "Yok Üniversitesi,Ali Veli,,ML,a@b.com\n"
            "Gazi Üniversitesi,,,ML,\n"
            "Gazi Üniversitesi,ali@uni.edu.tr,,ML,\n"
            "Gazi Üniversitesi,Ayşe Kaya,,ML; 0532 123 45 67,x@y.com\n"
        )
        result = read_manual_csv(path, UNIS)
        self.assertEqual(len(result.rejected), 3)
        self.assertEqual(result.accepted, 1)
        person = result.people_by_university["Gazi Üniversitesi"][0]
        self.assertNotIn("0532", " ".join(person["fields"]))
        self.assertTrue(any("email" in w for w in result.warnings))
        self.assertIn("REDDEDİLENLER (3)", result.report())

    def test_missing_required_column_and_missing_file(self):
        self.assertTrue(read_manual_csv(_csv("a,b\n1,2\n"), UNIS).rejected)
        self.assertTrue(read_manual_csv("/yok/dosya.csv", UNIS).rejected)

    def test_template_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_template(Path(tmp) / "t.csv")
            result = read_manual_csv(path, UNIS + [University("Orta Doğu Teknik Üniversitesi", "Middle East Technical University")])
            self.assertEqual(result.accepted, 2)


class PipelineIntegrationTests(unittest.TestCase):
    def test_manual_title_fills_openalex_record_and_provenance(self):
        oa = [{"openalex_id": "A1", "name": "Ayşe Yılmaz", "fields": ["Topic Modeling"]}]
        manual = [{"name": "AYSE YILMAZ", "title": "Prof. Dr.", "fields": [], "_source": SOURCE_TAG}]
        records = build_records(UNIS[0], oa, manual)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["title"], "Prof. Dr.")
        self.assertEqual(records[0]["_sources"], ["manual_csv", "openalex"])
        final, _ = finalize(records)
        self.assertEqual(final[0]["title"], "Prof. Dr.")

    def test_manual_only_person_needs_fields(self):
        manual = [
            {"name": "Yeni Kişi", "title": "Dr.", "fields": ["NLP"], "_source": SOURCE_TAG},
            {"name": "Alansız Kişi", "title": "Dr.", "fields": [], "_source": SOURCE_TAG},
        ]
        final, dropped = finalize(build_records(UNIS[0], [], manual))
        self.assertEqual([r["name"] for r in final], ["Yeni Kişi"])
        self.assertEqual(final[0]["fields"], ["Natural Language Processing"])


if __name__ == "__main__":
    unittest.main()
