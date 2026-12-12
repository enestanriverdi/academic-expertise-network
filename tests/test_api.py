"""
API endpoint testleri. httpx kurulu olmadığı için endpoint fonksiyonları doğrudan çağrılıyor.
"""

from __future__ import annotations

import unittest

import api.server as server
from analytics.core_queries import (
    bfs_shortest_path,
    component_summary,
    connected_components,
    find_academics_by_field,
    find_academics_by_university,
    top_academics_by_degree,
    top_fields_by_degree,
    top_similar_academics,
)

AKADEMISYEN_ALANLARI = {"id", "title", "name", "full_name", "university", "department", "fields"}

# Veride en çok kişinin çalıştığı alan
EN_YAYGIN_ALAN = top_fields_by_degree(server.af_graph, server.all_fields, 1)[0][0]


class TestBasicQuery(unittest.TestCase):
    def test_field_mode(self):
        alan = EN_YAYGIN_ALAN
        cevap = server.basic_query(mode="field", value=alan)
        self.assertEqual(cevap["mode"], "field")
        self.assertEqual(cevap["query"], alan)
        self.assertGreater(len(cevap["results"]), 0)
        for kisi in cevap["results"]:
            self.assertEqual(set(kisi.keys()), AKADEMISYEN_ALANLARI)
            self.assertIn(alan, kisi["fields"])

        beklenen = []
        for ac in find_academics_by_field(server.af_graph, server.ac_by_id, alan):
            beklenen.append(ac.id)
        gelen = []
        for kisi in cevap["results"]:
            gelen.append(kisi["id"])
        self.assertEqual(gelen, beklenen)

    def test_field_mode_buyuk_kucuk_harf(self):
        normal = server.basic_query(mode="field", value=EN_YAYGIN_ALAN)
        kucuk = server.basic_query(mode="field", value=EN_YAYGIN_ALAN.lower())
        self.assertEqual(len(normal["results"]), len(kucuk["results"]))

    def test_field_mode_bulunamadi(self):
        cevap = server.basic_query(mode="field", value="Olmayan Alan XYZ")
        self.assertEqual(cevap["results"], [])

    def test_academic_mode(self):
        ilk = server.academics[0]
        cevap = server.basic_query(mode="academic", value=ilk.id)
        self.assertEqual(len(cevap["results"]), 1)
        self.assertEqual(cevap["results"][0]["id"], ilk.id)
        self.assertEqual(cevap["results"][0]["fields"], sorted(ilk.fields))

    def test_academic_mode_bulunamadi(self):
        self.assertEqual(server.basic_query(mode="academic", value="AC_YOK")["results"], [])
        # Alan adı akademisyen id'si değildir
        self.assertEqual(server.basic_query(mode="academic", value=EN_YAYGIN_ALAN)["results"], [])

    def test_university_mode(self):
        universite = server.academics[0].university
        cevap = server.basic_query(mode="university", value=universite)
        beklenen = find_academics_by_university(server.academics, universite)
        self.assertEqual(len(cevap["results"]), len(beklenen))
        for kisi in cevap["results"]:
            self.assertEqual(kisi["university"], universite)

    def test_university_mode_bulunamadi(self):
        cevap = server.basic_query(mode="university", value="Olmayan Üniversite")
        self.assertEqual(cevap["results"], [])


class TestShortestPath(unittest.TestCase):
    def test_yol_bulunur(self):
        # En büyük bileşenden iki kişi seçiyoruz, aralarında mutlaka yol vardır
        en_buyuk = connected_components(server.sim_graph)[0]
        baslangic = en_buyuk[0]
        bitis = en_buyuk[-1]
        cevap = server.shortest_path(start_id=baslangic, end_id=bitis)
        self.assertTrue(cevap["found"])
        self.assertEqual(set(cevap.keys()), {"found", "steps", "hops"})
        self.assertEqual(cevap["steps"][0]["id"], baslangic)
        self.assertEqual(cevap["steps"][-1]["id"], bitis)
        for adim in cevap["steps"]:
            self.assertEqual(set(adim.keys()), {"id", "label", "type"})
            self.assertIn(adim["type"], ["academic", "field"])

        yol = bfs_shortest_path(server.af_graph, baslangic, bitis)
        self.assertEqual(cevap["hops"], len(yol) - 1)

    def test_ayni_kisi(self):
        kisi = server.academics[0].id
        cevap = server.shortest_path(start_id=kisi, end_id=kisi)
        self.assertTrue(cevap["found"])
        self.assertEqual(cevap["hops"], 0)

    def test_bulunamadi(self):
        cevap = server.shortest_path(start_id="AC_YOK", end_id=server.academics[0].id)
        self.assertEqual(cevap, {"found": False, "steps": [], "hops": 0})

    def test_farkli_bilesenler_arasinda_yol_yok(self):
        bilesenler = connected_components(server.sim_graph)
        if len(bilesenler) < 2:
            self.skipTest("Veride tek bileşen var")
        cevap = server.shortest_path(start_id=bilesenler[0][0], end_id=bilesenler[-1][0])
        self.assertFalse(cevap["found"])


class TestCentrality(unittest.TestCase):
    def test_alanlar_ve_siralama(self):
        cevap = server.centrality(top_n=5)
        self.assertEqual(len(cevap["top_academics"]), 5)
        self.assertEqual(len(cevap["top_fields"]), 5)
        for satir in cevap["top_academics"]:
            self.assertEqual(set(satir.keys()), {"id", "full_name", "university", "degree"})
        for satir in cevap["top_fields"]:
            self.assertEqual(set(satir.keys()), {"field", "degree"})
        for i in range(len(cevap["top_fields"]) - 1):
            self.assertGreaterEqual(cevap["top_fields"][i]["degree"], cevap["top_fields"][i + 1]["degree"])

    def test_core_queries_ile_tutarli(self):
        cevap = server.centrality(top_n=8)
        beklenen_kisiler = top_academics_by_degree(server.af_graph, server.academics, 8)
        for i in range(8):
            self.assertEqual(cevap["top_academics"][i]["id"], beklenen_kisiler[i][0].id)
            self.assertEqual(cevap["top_academics"][i]["degree"], beklenen_kisiler[i][1])
        beklenen_alanlar = top_fields_by_degree(server.af_graph, server.all_fields, 8)
        for i in range(8):
            self.assertEqual(cevap["top_fields"][i]["field"], beklenen_alanlar[i][0])
            self.assertEqual(cevap["top_fields"][i]["degree"], beklenen_alanlar[i][1])


class TestComponents(unittest.TestCase):
    def test_alanlar_ve_tutarlilik(self):
        cevap = server.components()
        ozet = component_summary(server.sim_graph)
        self.assertEqual(cevap["count"], ozet["count"])
        self.assertEqual(cevap["largest_size"], ozet["largest_size"])
        self.assertEqual(cevap["isolated_count"], ozet["isolated_count"])
        self.assertEqual(len(cevap["components"]), cevap["count"])
        self.assertEqual(len(cevap["components"][0]), cevap["largest_size"])

        toplam = 0
        for bilesen in cevap["components"]:
            toplam += len(bilesen)
            for kisi in bilesen:
                self.assertEqual(set(kisi.keys()), {"id", "full_name", "university"})
        self.assertEqual(toplam, len(server.academics))


class TestSimilarAcademics(unittest.TestCase):
    def _komsusu_olan_kisi(self):
        for ac in server.academics:
            if server.sim_graph.degree(ac.id) > 0:
                return ac
        return None

    def test_alanlar_ve_tutarlilik(self):
        hedef = self._komsusu_olan_kisi()
        cevap = server.similar_academics(academic_id=hedef.id, top_n=8)
        self.assertGreater(len(cevap["results"]), 0)
        self.assertLessEqual(len(cevap["results"]), 8)

        beklenen = top_similar_academics(server.sim_graph, hedef.id, 8, academics_by_id=server.ac_by_id)
        for i in range(len(beklenen)):
            sonuc = cevap["results"][i]
            self.assertEqual(sonuc["id"], beklenen[i][0])
            self.assertEqual(sonuc["similarity"], round(beklenen[i][1], 4))
            self.assertTrue(AKADEMISYEN_ALANLARI.issubset(sonuc.keys()))
            self.assertGreater(len(sonuc["shared_fields"]), 0)
            for alan in sonuc["shared_fields"]:
                self.assertIn(alan, hedef.fields)
                self.assertIn(alan, sonuc["fields"])

    def test_bulunamadi(self):
        self.assertEqual(server.similar_academics(academic_id="AC_YOK", top_n=8), {"results": []})

    def test_gecersiz_top_n(self):
        hedef = self._komsusu_olan_kisi()
        self.assertEqual(server.similar_academics(academic_id=hedef.id, top_n=0), {"results": []})


class TestRecommendAdvisors(unittest.TestCase):
    def test_hiyerarsi_modu(self):
        cevap = server.advisors(fields="Machine Learning, Computer Vision", top_n=5)
        self.assertEqual(cevap["mode"], "hierarchy")
        self.assertEqual(cevap["query_fields"], ["Computer Vision", "Machine Learning"])
        self.assertGreater(len(cevap["results"]), 0)
        self.assertLessEqual(len(cevap["results"]), 5)
        # Next.js her öneride academic, score ve matched_fields bekliyor
        ilk = cevap["results"][0]
        self.assertIn("name", ilk["academic"])
        self.assertIn("university", ilk["academic"])
        self.assertGreater(ilk["score"], 0)
        self.assertIsInstance(ilk["matched_fields"], list)

    def test_bos_alan(self):
        cevap = server.advisors(fields="", top_n=5)
        self.assertEqual(cevap["query_fields"], [])
        self.assertEqual(cevap["results"], [])


class TestCommunities(unittest.TestCase):
    def test_alanlar(self):
        cevap = server.communities(min_size=3)
        self.assertEqual(set(cevap["summary"].keys()), {"total", "cross_count", "cross_ratio", "avg_university_count"})
        self.assertEqual(cevap["summary"]["total"], len(cevap["communities"]))
        self.assertGreater(len(cevap["communities"]), 0)
        beklenen_alanlar = {
            "community_id", "size", "university_count", "top_university",
            "top_university_ratio", "top_fields", "crosses_universities",
        }
        onceki_boyut = None
        for topluluk in cevap["communities"]:
            self.assertEqual(set(topluluk.keys()), beklenen_alanlar)
            self.assertGreaterEqual(topluluk["size"], 3)
            if onceki_boyut is not None:
                self.assertLessEqual(topluluk["size"], onceki_boyut)
            onceki_boyut = topluluk["size"]

    def test_herkes_bir_toplulukta(self):
        cevap = server.communities(min_size=1)
        toplam = 0
        for topluluk in cevap["communities"]:
            toplam += topluluk["size"]
        self.assertEqual(toplam, len(server.academics))

    def test_cok_buyuk_min_size(self):
        cevap = server.communities(min_size=1000000)
        self.assertEqual(cevap["communities"], [])
        self.assertEqual(cevap["summary"]["total"], 0)


if __name__ == "__main__":
    unittest.main()
