"""selector_finder.py testleri (sentetik HTML; gerçek kişi içermez)."""

import unittest
from pathlib import Path

from scraper.selector_finder import config_snippet, find_selectors, looks_like_name
from scraper.uni_crawler import parse_people

FIX = Path(__file__).parent / "fixtures_html"


class SelectorFinderTests(unittest.TestCase):
    def _best(self, name):
        html = (FIX / name).read_text(encoding="utf-8")
        found = find_selectors(html)
        self.assertTrue(found, name)
        return html, found[0]

    def test_div_layout(self):
        html, best = self._best("staff_div.html")
        self.assertEqual(best["selectors"]["card"], "div.person-card")
        self.assertEqual(best["parsed"], 8)
        people = parse_people(html, best["selectors"])
        self.assertEqual(people[0]["name"], "Ayşe Yılmaz")
        self.assertEqual(people[0]["title"], "Prof. Dr.")
        self.assertIn("Machine Learning, Computer Vision", people[0]["fields"])

    def test_list_layout(self):
        _, best = self._best("staff_list.html")
        self.assertEqual(best["selectors"]["card"], "li.member")
        self.assertEqual(best["selectors"]["name"], "a.member-name")
        self.assertEqual(best["coverage"]["name"], 1.0)

    def test_pii_in_fixture_never_reaches_output(self):
        html, best = self._best("staff_div.html")
        text = str(parse_people(html, best["selectors"]))
        self.assertNotIn("@", text)
        self.assertNotIn("300 00 00", text)

    def test_menu_is_not_a_card_group(self):
        self.assertEqual(find_selectors("<ul><li>Anasayfa menü</li><li>Duyurular listesi</li></ul>"), [])

    def test_name_heuristic(self):
        self.assertTrue(looks_like_name("Prof. Dr. Ayşe Yılmaz"))
        self.assertFalse(looks_like_name("Anasayfa"))
        self.assertFalse(looks_like_name("info@uni.edu.tr kişi"))
        self.assertFalse(looks_like_name("Contact us today for 24 hours"))

    def test_snippet_is_valid_python_shape(self):
        snippet = config_snippet("X Üniversitesi", "https://x.edu.tr/kadro", True, {"card": "div.a", "name": "h3"})
        self.assertIn("dynamic=True", snippet)
        self.assertIn('"card": "div.a"', snippet)


if __name__ == "__main__":
    unittest.main()
