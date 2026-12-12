"""
API endpoint testleri. httpx kurulu olmadığı için endpoint fonksiyonları doğrudan çağrılıyor.
Sorumlu: 2. Üye
"""

from __future__ import annotations

import unittest

import api.server as server
from analytics.core_queries import (
    component_summary,
    connected_components,
    find_academics_by_field,
    find_academics_by_university,
    top_academics_by_degree,
    top_fields_by_degree,
    top_similar_academics,
)

ACADEMIC_KEYS = {"id", "title", "name", "full_name", "university", "department", "fields"}

# Veride en çok kişinin çalıştığı alan
MOST_COMMON_FIELD = top_fields_by_degree(server.af_graph, server.all_fields, 1)[0][0]


class TestBasicQuery(unittest.TestCase):
    def test_field_mode(self):
        response = server.basic_query(mode="field", value=MOST_COMMON_FIELD)
        self.assertEqual(response["mode"], "field")
        self.assertEqual(response["query"], MOST_COMMON_FIELD)
        self.assertGreater(len(response["results"]), 0)
        for person in response["results"]:
            self.assertEqual(set(person.keys()), ACADEMIC_KEYS)
            self.assertIn(MOST_COMMON_FIELD, person["fields"])

        expected_ids = []
        for ac in find_academics_by_field(server.af_graph, server.ac_by_id, MOST_COMMON_FIELD):
            expected_ids.append(ac.id)
        result_ids = []
        for person in response["results"]:
            result_ids.append(person["id"])
        self.assertEqual(result_ids, expected_ids)

    def test_field_mode_ignores_case(self):
        normal = server.basic_query(mode="field", value=MOST_COMMON_FIELD)
        lower = server.basic_query(mode="field", value=MOST_COMMON_FIELD.lower())
        self.assertEqual(len(normal["results"]), len(lower["results"]))

    def test_field_mode_not_found(self):
        response = server.basic_query(mode="field", value="Olmayan Alan XYZ")
        self.assertEqual(response["results"], [])

    def test_academic_mode(self):
        first = server.academics[0]
        response = server.basic_query(mode="academic", value=first.id)
        self.assertEqual(len(response["results"]), 1)
        self.assertEqual(response["results"][0]["id"], first.id)
        self.assertEqual(response["results"][0]["fields"], sorted(first.fields))

    def test_academic_mode_not_found(self):
        self.assertEqual(server.basic_query(mode="academic", value="AC_YOK")["results"], [])
        # Alan adı akademisyen id'si değildir
        self.assertEqual(server.basic_query(mode="academic", value=MOST_COMMON_FIELD)["results"], [])

    def test_university_mode(self):
        university = server.academics[0].university
        response = server.basic_query(mode="university", value=university)
        expected = find_academics_by_university(server.academics, university)
        self.assertEqual(len(response["results"]), len(expected))
        for person in response["results"]:
            self.assertEqual(person["university"], university)

    def test_university_mode_not_found(self):
        response = server.basic_query(mode="university", value="Olmayan Üniversite")
        self.assertEqual(response["results"], [])


class TestShortestPath(unittest.TestCase):
    def test_path_found_and_valid(self):
        # En büyük bileşenden iki kişi seçiyoruz, aralarında mutlaka yol vardır
        largest = connected_components(server.sim_graph)[0]
        start = largest[0]
        end = largest[-1]
        response = server.shortest_path(start_id=start, end_id=end)
        self.assertTrue(response["found"])
        self.assertEqual(set(response.keys()), {"found", "steps", "hops"})
        self.assertEqual(response["steps"][0]["id"], start)
        self.assertEqual(response["steps"][-1]["id"], end)
        self.assertEqual(response["hops"], len(response["steps"]) - 1)
        for step in response["steps"]:
            self.assertEqual(set(step.keys()), {"id", "label", "type"})
            self.assertIn(step["type"], ["academic", "field"])

        # Ardışık her adım grafta gerçekten bir kenar olmalı
        for i in range(len(response["steps"]) - 1):
            u = response["steps"][i]["id"]
            v = response["steps"][i + 1]["id"]
            self.assertTrue(server.af_graph.has_edge(u, v))

    def test_same_person(self):
        person = server.academics[0].id
        response = server.shortest_path(start_id=person, end_id=person)
        self.assertTrue(response["found"])
        self.assertEqual(response["hops"], 0)

    def test_not_found(self):
        response = server.shortest_path(start_id="AC_YOK", end_id=server.academics[0].id)
        self.assertEqual(response, {"found": False, "steps": [], "hops": 0})

    def test_field_node_is_not_accepted(self):
        # Sorgu 2 iki akademisyen arasında, alan adı başlangıç olamaz
        response = server.shortest_path(start_id=MOST_COMMON_FIELD, end_id=server.academics[0].id)
        self.assertFalse(response["found"])

    def test_no_path_between_components(self):
        components = connected_components(server.sim_graph)
        if len(components) < 2:
            self.skipTest("Veride tek bileşen var")
        response = server.shortest_path(start_id=components[0][0], end_id=components[-1][0])
        self.assertFalse(response["found"])


class TestCentrality(unittest.TestCase):
    def test_keys_and_order(self):
        response = server.centrality(top_n=5)
        self.assertEqual(len(response["top_academics"]), 5)
        self.assertEqual(len(response["top_fields"]), 5)
        for row in response["top_academics"]:
            self.assertEqual(set(row.keys()), {"id", "full_name", "university", "degree"})
        for row in response["top_fields"]:
            self.assertEqual(set(row.keys()), {"field", "degree"})
        for i in range(len(response["top_fields"]) - 1):
            self.assertGreaterEqual(response["top_fields"][i]["degree"], response["top_fields"][i + 1]["degree"])

    def test_matches_core_queries(self):
        response = server.centrality(top_n=8)
        expected_people = top_academics_by_degree(server.af_graph, server.academics, 8)
        for i in range(8):
            self.assertEqual(response["top_academics"][i]["id"], expected_people[i][0].id)
            self.assertEqual(response["top_academics"][i]["degree"], expected_people[i][1])
        expected_fields = top_fields_by_degree(server.af_graph, server.all_fields, 8)
        for i in range(8):
            self.assertEqual(response["top_fields"][i]["field"], expected_fields[i][0])
            self.assertEqual(response["top_fields"][i]["degree"], expected_fields[i][1])


class TestComponents(unittest.TestCase):
    def test_keys_and_summary(self):
        response = server.components()
        summary = component_summary(server.sim_graph)
        self.assertEqual(response["count"], summary["count"])
        self.assertEqual(response["largest_size"], summary["largest_size"])
        self.assertEqual(response["isolated_count"], summary["isolated_count"])
        self.assertEqual(len(response["components"]), response["count"])
        self.assertEqual(len(response["components"][0]), response["largest_size"])

        total = 0
        for component in response["components"]:
            total += len(component)
            for person in component:
                self.assertEqual(set(person.keys()), {"id", "full_name", "university"})
        self.assertEqual(total, len(server.academics))


class TestSimilarAcademics(unittest.TestCase):
    def _person_with_neighbors(self):
        for ac in server.academics:
            if server.sim_graph.degree(ac.id) > 0:
                return ac
        return None

    def test_keys_and_scores(self):
        target = self._person_with_neighbors()
        response = server.similar_academics(academic_id=target.id, top_n=8)
        self.assertGreater(len(response["results"]), 0)
        self.assertLessEqual(len(response["results"]), 8)

        expected = top_similar_academics(server.sim_graph, target.id, 8, academics_by_id=server.ac_by_id)
        for i in range(len(expected)):
            result = response["results"][i]
            self.assertEqual(result["id"], expected[i][0])
            self.assertEqual(result["similarity"], round(expected[i][1], 4))
            self.assertTrue(ACADEMIC_KEYS.issubset(result.keys()))
            self.assertGreater(len(result["shared_fields"]), 0)
            for field_name in result["shared_fields"]:
                self.assertIn(field_name, target.fields)
                self.assertIn(field_name, result["fields"])

    def test_not_found(self):
        self.assertEqual(server.similar_academics(academic_id="AC_YOK", top_n=8), {"results": []})

    def test_invalid_top_n(self):
        target = self._person_with_neighbors()
        self.assertEqual(server.similar_academics(academic_id=target.id, top_n=0), {"results": []})


class TestUniversityQueries(unittest.TestCase):
    def test_top_fields_is_list_for_frontend(self):
        university = server.academics[0].university
        response = server.uni_top_fields(university=university, top_n=3)
        self.assertGreater(len(response["results"]), 0)
        self.assertLessEqual(len(response["results"]), 3)
        for row in response["results"]:
            self.assertEqual(set(row.keys()), {"field", "count"})
            # Sayı, Üniversite-Alan grafındaki kenar ağırlığıyla aynı olmalı
            self.assertEqual(row["count"], server.uni_field_graph.get_weight(university, row["field"]))

    def test_top_fields_unknown_university(self):
        self.assertEqual(server.uni_top_fields(university="Olmayan Üniversite", top_n=3)["results"], [])

    def test_similar_universities_belong_to_selected(self):
        university = server.academics[0].university
        response = server.sim_universities(university=university, top_n=5)
        self.assertGreater(len(response["results"]), 0)
        self.assertLessEqual(len(response["results"]), 5)
        previous = None
        for row in response["results"]:
            self.assertEqual(set(row.keys()), {"university", "similarity", "shared_fields"})
            self.assertNotEqual(row["university"], university)
            self.assertGreater(row["similarity"], 0)
            if previous is not None:
                self.assertLessEqual(row["similarity"], previous)
            previous = row["similarity"]


class TestRecommendAdvisors(unittest.TestCase):
    def test_hierarchy_mode(self):
        response = server.advisors(fields="Machine Learning, Computer Vision", top_n=5)
        self.assertEqual(response["mode"], "hierarchy")
        self.assertEqual(response["query_fields"], ["Computer Vision", "Machine Learning"])
        self.assertGreater(len(response["results"]), 0)
        self.assertLessEqual(len(response["results"]), 5)
        # Next.js her öneride academic, score ve matched_fields bekliyor
        for item in response["results"]:
            self.assertTrue(ACADEMIC_KEYS.issubset(item["academic"].keys()))
            self.assertGreater(item["score"], 0)
            # Bu iki alan veride yok, eşleşmeler hiyerarşiden geliyor ama liste boş kalmamalı
            self.assertGreater(len(item["matched_fields"]), 0)

    def test_exact_field_is_matched(self):
        response = server.advisors(fields=MOST_COMMON_FIELD, top_n=5)
        first = response["results"][0]
        self.assertIn(MOST_COMMON_FIELD, first["matched_fields"])
        for field_name in first["matched_fields"]:
            self.assertIn(field_name, first["academic"]["fields"])

    def test_field_name_with_comma(self):
        comma_field = None
        for field_name in server.all_fields:
            if "," in field_name:
                comma_field = field_name
                break
        if comma_field is None:
            self.skipTest("Veride adında virgül olan alan yok")
        # Next.js seçilen alanları virgülle birleştirip gönderiyor
        response = server.advisors(fields=MOST_COMMON_FIELD + "," + comma_field, top_n=5)
        self.assertEqual(response["query_fields"], sorted([MOST_COMMON_FIELD, comma_field]))
        self.assertGreater(len(response["results"]), 0)

    def test_empty_fields(self):
        response = server.advisors(fields="", top_n=5)
        self.assertEqual(response["query_fields"], [])
        self.assertEqual(response["results"], [])


class TestCommunities(unittest.TestCase):
    def test_keys_and_order(self):
        response = server.communities(min_size=3)
        self.assertEqual(set(response["summary"].keys()), {"total", "cross_count", "cross_ratio", "avg_university_count"})
        self.assertEqual(response["summary"]["total"], len(response["communities"]))
        self.assertGreater(len(response["communities"]), 0)
        expected_keys = {
            "community_id", "size", "university_count", "top_university",
            "top_university_ratio", "top_fields", "crosses_universities",
        }
        previous_size = None
        for community in response["communities"]:
            self.assertEqual(set(community.keys()), expected_keys)
            self.assertGreaterEqual(community["size"], 3)
            if previous_size is not None:
                self.assertLessEqual(community["size"], previous_size)
            previous_size = community["size"]

    def test_everyone_in_a_community(self):
        response = server.communities(min_size=1)
        total = 0
        for community in response["communities"]:
            total += community["size"]
        self.assertEqual(total, len(server.academics))

    def test_cache_gives_same_result(self):
        first = server.communities(min_size=3)
        server.communities(min_size=1)
        again = server.communities(min_size=3)
        self.assertEqual(first, again)

    def test_very_large_min_size(self):
        response = server.communities(min_size=1000000)
        self.assertEqual(response["communities"], [])
        self.assertEqual(response["summary"]["total"], 0)


if __name__ == "__main__":
    unittest.main()
