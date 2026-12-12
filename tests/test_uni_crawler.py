import unittest

from scraper.uni_crawler import parse_people


class TestMetuFacultyMarkup(unittest.TestCase):
    def test_extracts_name_title_and_research_without_contact_data(self):
        html = '''
        <div class="view view-personel-faculty-members">
          <div class="view-content">
            <div class="card">
              <div class="views-field views-field-title"><strong><h5>Prof. Dr. Ahmet Oğuz Akyüz</h5></strong></div>
              <div class="views-field-field-e-mail-address">akyuz[at]ceng.metu.edu.tr</div>
              <div class="views-field-field-tel">+90-312-210-5565</div>
              <div class="views-field-field-research-interests"><div class="field-content">High Dynamic Range Imaging, Computer Graphics, Visual Perception</div></div>
            </div>
            <div class="card">
              <div class="views-field views-field-title"><strong><h5>Assoc. Prof. Dr. Emre Akbaş</h5></strong></div>
              <div class="views-field-field-research-interests"><div class="field-content">Computer Vision, Machine Learning</div></div>
            </div>
          </div>
        </div>
        '''
        selectors = {
            "card": ".view-personel-faculty-members .view-content .card",
            "name": ".views-field-title h5",
            "fields": ".views-field-field-research-interests .field-content",
        }
        people = parse_people(html, selectors)

        self.assertEqual(len(people), 2)
        self.assertEqual(people[0]["name"], "Ahmet Oğuz Akyüz")
        self.assertEqual(people[0]["title"], "Prof. Dr.")
        self.assertEqual(people[0]["fields"], ["High Dynamic Range Imaging, Computer Graphics, Visual Perception"])
        self.assertEqual(people[1]["name"], "Emre Akbaş")
        self.assertEqual(people[1]["title"], "Assoc. Prof. Dr.")
        self.assertNotIn("akyuz", str(people))
        self.assertNotIn("5565", str(people))


if __name__ == "__main__":
    unittest.main()
