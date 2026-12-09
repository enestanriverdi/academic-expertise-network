"""
Hata Korumalı Komut Satırı Arayüzü (Madde 4.6)
Sorumlu: 3. Üye (feature/analytics-ui)
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Sequence

from analytics.advanced_queries import (
    AcademicProtocol,
    GraphProtocol,
    compute_jaccard_similarity,
    get_inter_university_collaborations,
    get_rare_fields,
    get_similar_universities,
    get_university_top_fields,
    recommend_advisors,
)
from analytics.benchmark import (
    format_benchmark_table,
    run_scaling_benchmark,
    run_single_benchmark,
)
from analytics.visualizer import plot_full_graph, plot_subgraph


class AcademicCLI:
    """10 zorunlu sorgu, performans testi ve görselleştirme için terminal menüsü."""

    def __init__(
        self,
        academics: Sequence[AcademicProtocol],
        academic_field_graph: GraphProtocol,
        similarity_graph: GraphProtocol,
        field_graph: GraphProtocol,
        university_field_graph: GraphProtocol,
        similarity_fn: Callable[[set[str], set[str]], float] | None = None,
    ) -> None:
        self.academics = list(academics)
        self.ac_by_id = {ac.id: ac for ac in self.academics}
        self.id_to_name = {ac.id: f"{ac.title} {ac.name}".strip() for ac in self.academics}

        self.academic_field_graph = academic_field_graph
        self.similarity_graph = similarity_graph
        self.field_graph = field_graph
        self.university_field_graph = university_field_graph
        self.similarity_fn = similarity_fn

    # ------------------------------------------------------------------
    # Hata Korumalı Arama Yardımcıları
    # ------------------------------------------------------------------
    def _find_academic(self, query: str) -> AcademicProtocol:
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Akademisyen adı veya ID boş bırakılamaz.")

        # 1. Tam ID eşleşmesi
        for ac in self.academics:
            if ac.id.lower() == cleaned.lower():
                return ac

        # 2. Tam isim (unvanlı veya unvansız) eşleşmesi
        lower_q = cleaned.lower()
        exact_matches = [
            ac
            for ac in self.academics
            if ac.name.lower() == lower_q
            or f"{ac.title} {ac.name}".strip().lower() == lower_q
        ]
        if len(exact_matches) == 1:
            return exact_matches[0]

        # 3. Kısmi isim eşleşmesi
        partial_matches = [
            ac
            for ac in self.academics
            if lower_q in f"{ac.title} {ac.name}".lower()
        ]
        if len(partial_matches) == 1:
            return partial_matches[0]
        if len(partial_matches) > 1:
            names = ", ".join(f"{a.name} ({a.id})" for a in partial_matches[:5])
            raise ValueError(
                f"'{cleaned}' ifadesiyle birden fazla akademisyen eşleşti: {names}. "
                "Lütfen tam adı veya ID bilgisini girin."
            )

        raise ValueError(f"'{cleaned}' adlı akademisyen veri setinde bulunamadı.")

    def _find_university(self, query: str) -> str:
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Üniversite adı boş bırakılamaz.")

        universities = sorted({ac.university for ac in self.academics if ac.university})
        lower_q = cleaned.lower()

        for uni in universities:
            if uni.lower() == lower_q:
                return uni

        partial = [u for u in universities if lower_q in u.lower()]
        if len(partial) == 1:
            return partial[0]
        if len(partial) > 1:
            raise ValueError(
                f"Birden fazla üniversite eşleşti: {', '.join(partial[:5])}. Tam adını yazın."
            )

        raise ValueError(f"'{cleaned}' adlı üniversite veri setinde bulunamadı.")

    def _find_field(self, query: str) -> str:
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("Çalışma alanı adı boş bırakılamaz.")

        fields = sorted({f for ac in self.academics for f in ac.fields})
        lower_q = cleaned.lower()

        for field in fields:
            if field.lower() == lower_q:
                return field

        partial = [f for f in fields if lower_q in f.lower()]
        if len(partial) == 1:
            return partial[0]
        if len(partial) > 1:
            raise ValueError(
                f"Birden fazla çalışma alanı eşleşti: {', '.join(partial[:6])}. Tam adını yazın."
            )

        raise ValueError(f"'{cleaned}' adlı çalışma alanı veri setinde bulunamadı.")

    def _read_positive_int(self, prompt: str, default: int) -> int:
        raw = input(prompt).strip()
        if not raw:
            return default
        try:
            val = int(raw)
            if val <= 0:
                raise ValueError
            return val
        except ValueError:
            print(f"[Uyarı] Geçersiz sayı girildi; varsayılan değer ({default}) kullanılıyor.")
            return default

    # ------------------------------------------------------------------
    # Sorgu 1 - 5 (Graf Üzerinden Doğrudan Çalışan Çekirdek Sorgular)
    # ------------------------------------------------------------------
    def _handle_query_1(self) -> None:
        print("\n--- Sorgu 1: Temel Sorgular ---")
        print("  a) Bir çalışma alanındaki akademisyenleri listele")
        print("  b) Bir akademisyenin çalışma alanlarını listele")
        print("  c) Bir üniversitedeki akademisyenleri listele")
        sub = input("Alt seçim (a/b/c): ").strip().lower()

        if sub == "a":
            field = self._find_field(input("Çalışma alanı adı: "))
            neighbors = self.academic_field_graph.get_neighbors(field)
            matched = [self.ac_by_id[nid] for nid in neighbors if nid in self.ac_by_id]
            print(f"\n'{field}' alanında çalışan {len(matched)} akademisyen:")
            for ac in sorted(matched, key=lambda x: x.name):
                print(f"  - {ac.title} {ac.name} ({ac.university})")

        elif sub == "b":
            ac = self._find_academic(input("Akademisyen adı veya ID: "))
            print(f"\n{ac.title} {ac.name} ({ac.university} - {ac.department}):")
            print(f"  Çalışma Alanları: {', '.join(sorted(ac.fields))}")

        elif sub == "c":
            uni = self._find_university(input("Üniversite adı: "))
            matched = [ac for ac in self.academics if ac.university == uni]
            print(f"\n'{uni}' bünyesindeki {len(matched)} akademisyen:")
            for ac in sorted(matched, key=lambda x: x.name):
                print(f"  - {ac.title} {ac.name} | Alanlar: {', '.join(sorted(ac.fields))}")
        else:
            print("[Uyarı] Geçersiz alt seçim. Lütfen 'a', 'b' veya 'c' girin.")

    def _handle_query_2(self) -> None:
        print("\n--- Sorgu 2: En Kısa Bağlantı Yolu (BFS) ---")
        ac_start = self._find_academic(input("Başlangıç akademisyeni (Ad veya ID): "))
        ac_end = self._find_academic(input("Hedef akademisyen (Ad veya ID): "))

        if ac_start.id == ac_end.id:
            print(f"Aynı akademisyen seçildi: {ac_start.name}")
            return

        # Akademisyen-Alan grafı üzerinde BFS
        visited = {ac_start.id}
        queue: deque[list[str]] = deque([[ac_start.id]])
        found_path: list[str] | None = None

        while queue:
            path = queue.popleft()
            current = path[-1]
            if current == ac_end.id:
                found_path = path
                break
            for neighbor in self.academic_field_graph.get_neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])

        if not found_path:
            print(f"\n{ac_start.name} ile {ac_end.name} arasında bağlantı yolu bulunamadı.")
            return

        readable_steps = [self.id_to_name.get(node, node) for node in found_path]
        print(f"\nEn Kısa Yol ({len(found_path) - 1} adım):")
        print("  " + " -> ".join(readable_steps))

    def _handle_query_3(self) -> None:
        print("\n--- Sorgu 3: Merkezi Düğümler (Derece / Degree) ---")
        top_n = self._read_positive_int("Kaç kayıt listelensin? [Varsayılan: 5]: ", 5)

        ac_degrees = [
            (ac, self.academic_field_graph.degree(ac.id)) for ac in self.academics
        ]
        ac_degrees.sort(key=lambda x: (-x[1], x[0].name))

        all_fields = sorted({f for ac in self.academics for f in ac.fields})
        field_degrees = [
            (f, self.academic_field_graph.degree(f)) for f in all_fields
        ]
        field_degrees.sort(key=lambda x: (-x[1], x[0]))

        print(f"\nEn Çok Alanda Çalışan İlk {top_n} Akademisyen:")
        for idx, (ac, deg) in enumerate(ac_degrees[:top_n], 1):
            print(f"  {idx}. {ac.title} {ac.name} ({ac.university}) -> {deg} alan")

        print(f"\nEn Popüler İlk {top_n} Çalışma Alanı:")
        for idx, (field, deg) in enumerate(field_degrees[:top_n], 1):
            print(f"  {idx}. {field} -> {deg} akademisyen")

    def _handle_query_4(self) -> None:
        print("\n--- Sorgu 4: Bağlantılı Bileşenler (Akademisyen Benzerlik Grafı) ---")
        nodes = list(self.similarity_graph.nodes())
        visited: set[str] = set()
        components: list[list[str]] = []

        for node in nodes:
            if node not in visited:
                comp: list[str] = []
                queue: deque[str] = deque([node])
                visited.add(node)
                while queue:
                    curr = queue.popleft()
                    comp.append(curr)
                    for nxt in self.similarity_graph.get_neighbors(curr):
                        if nxt not in visited:
                            visited.add(nxt)
                            queue.append(nxt)
                components.append(comp)

        components.sort(key=len, reverse=True)
        largest_size = len(components[0]) if components else 0

        print(f"\nToplam Bağlantılı Bileşen Sayısı : {len(components)}")
        print(f"Birbirinden Kopuk Grup Var mı?  : {'Evet' if len(components) > 1 else 'Hayır'}")
        print(f"En Büyük Bileşenin Kişi Sayısı  : {largest_size}")
        for idx, comp in enumerate(components[:5], 1):
            sample_names = ", ".join(self.id_to_name.get(nid, nid) for nid in comp[:3])
            print(f"  Bileşen #{idx}: {len(comp)} kişi (Örn: {sample_names})")

    def _handle_query_5(self) -> None:
        print("\n--- Sorgu 5: En Benzer 5 Akademisyen (Jaccard) ---")
        target = self._find_academic(input("Referans akademisyen (Ad veya ID): "))
        neighbors = self.similarity_graph.get_neighbors(target.id)

        scored = []
        for nid, weight in neighbors.items():
            if nid in self.ac_by_id:
                other = self.ac_by_id[nid]
                score = float(weight) if weight > 0 else compute_jaccard_similarity(target.fields, other.fields)
                scored.append((other, score))

        scored.sort(key=lambda x: (-x[1], x[0].name))
        top_5 = scored[:5]

        if not top_5:
            print(f"\n{target.name} ile ortak çalışma alanı paylaşan başka akademisyen bulunamadı.")
            return

        print(f"\n{target.title} {target.name} için En Benzer {len(top_5)} Akademisyen:")
        for idx, (other, score) in enumerate(top_5, 1):
            shared = ", ".join(sorted(target.fields & other.fields))
            print(
                f"  {idx}. {other.title} {other.name} ({other.university}) "
                f"| Jaccard: {score:.4f} | Ortak: [{shared}]"
            )

    # ------------------------------------------------------------------
    # Sorgu 6 - 10 (3. Üye İleri Sorgular Modülü)
    # ------------------------------------------------------------------
    def _handle_query_6(self) -> None:
        print("\n--- Sorgu 6: Üniversitelerin Güçlü Olduğu İlk 5 Alan ---")
        raw_uni = input("Üniversite adı (Tüm üniversiteler için Enter'a basın): ").strip()
        uni_filter = self._find_university(raw_uni) if raw_uni else None

        res = get_university_top_fields(
            self.university_field_graph, self.academics, university_name=uni_filter, top_k=5
        )
        for uni, fields in list(res.items())[:15]:
            summary = ", ".join(f"{f} ({c})" for f, c in fields)
            print(f"  • {uni}: {summary}")
        if not uni_filter and len(res) > 15:
            print(f"  ... toplam {len(res)} üniversiteden ilk 15 tanesi listelendi.")

    def _handle_query_7(self) -> None:
        print("\n--- Sorgu 7: Benzer Üniversite Çiftleri (Kosinüs Benzerliği) ---")
        top_k = self._read_positive_int("Kaç üniversite çifti listelensin? [Varsayılan: 10]: ", 10)
        pairs = get_similar_universities(self.university_field_graph, self.academics, top_k=top_k)

        if not pairs:
            print("Benzerlik gösteren üniversite çifti bulunamadı.")
            return

        for idx, (u1, u2, sim, common) in enumerate(pairs, 1):
            print(f"  {idx}. {u1} <-> {u2} | Kosinüs Skoru: {sim:.4f} | Ortak Alan: {len(common)}")

    def _handle_query_8(self) -> None:
        print("\n--- Sorgu 8: Üniversiteler Arası İşbirliği Önerisi ---")
        top_k = self._read_positive_int("Kaç işbirliği çifti listelensin? [Varsayılan: 10]: ", 10)
        collabs = get_inter_university_collaborations(
            self.academics, self.similarity_graph, top_k=top_k
        )

        if not collabs:
            print("Farklı üniversiteler arasında ortak alan paylaşan akademisyen bulunamadı.")
            return

        for idx, (ac1, ac2, score, shared) in enumerate(collabs, 1):
            print(
                f"  {idx}. {ac1.name} ({ac1.university}) <-> {ac2.name} ({ac2.university}) "
                f"| Jaccard: {score:.4f} | Ortak: {', '.join(shared)}"
            )

    def _handle_query_9(self) -> None:
        print("\n--- Sorgu 9: Nadir Alanlar (Yalnızca 1 veya 2 Üniversitede Çalışılan) ---")
        rare = get_rare_fields(self.university_field_graph, self.academics, max_universities=2)

        if not rare:
            print("Yalnızca 1 veya 2 üniversitede çalışılan nadir alan bulunamadı.")
            return

        print(f"\nToplam {len(rare)} nadir alan bulundu:")
        for field, uni_cnt, breakdown in rare[:25]:
            detail = ", ".join(f"{u}: {c} hoca" for u, c in breakdown)
            print(f"  • {field} ({uni_cnt} üniversite) -> [{detail}]")

    def _handle_query_10(self) -> None:
        print("\n--- Sorgu 10: Danışman Önerisi ---")
        raw_fields = input("İlgi alanlarınızı virgülle ayırarak girin (Örn: Machine Learning, NLP): ").strip()
        if not raw_fields:
            raise ValueError("En az bir ilgi alanı girmelisiniz.")

        query_fields = {f.strip() for f in raw_fields.split(",") if f.strip()}
        raw_uni = input("Tek üniversite filtresi (Tüm üniversiteler için Enter'a basın): ").strip()
        uni_filter = self._find_university(raw_uni) if raw_uni else None

        recs = recommend_advisors(
            self.academics,
            query_fields=query_fields,
            university_filter=uni_filter,
            similarity_fn=self.similarity_fn,
            top_k=10,
        )

        if not recs:
            print("Girdiğiniz kriterlere uygun danışman adayı bulunamadı.")
            return

        mode_label = "Alan Hiyerarşisi (Bonus)" if self.similarity_fn else "Standart Jaccard"
        print(f"\nÖnerilen Danışmanlar [{mode_label}]:")
        for idx, (ac, score) in enumerate(recs, 1):
            print(
                f"  {idx}. {ac.title} {ac.name} ({ac.university}) "
                f"| Skor: {score:.4f} | Alanları: {', '.join(sorted(ac.fields))}"
            )

    # ------------------------------------------------------------------
    # Performans Ölçümü ve Görselleştirme Seçenekleri
    # ------------------------------------------------------------------
    def _handle_benchmark(self) -> None:
        print("\n--- Performans Ölçümü: All-Pairs O(N²) vs. Inverted Index ---")
        real_rec = run_single_benchmark(self.academics, dataset_label="Aktif Veri Seti")
        print(format_benchmark_table([real_rec]))

        run_scale = input("\nSentetik ölçek testleri (N=100..1000) de çalıştırılsın mı? (e/h): ").strip().lower()
        if run_scale == "e":
            records = run_scaling_benchmark(real_academics=self.academics)
            print(format_benchmark_table(records))
            print("Sonuçlar 'outputs/benchmark_results.csv' dosyasına kaydedildi.")

    def _handle_full_graph_plot(self) -> None:
        print("\n--- Genel Ağ Görselleştirmesi ---")
        print("  1) Akademisyen Benzerlik Grafı")
        print("  2) Alan (Co-occurrence) Grafı")
        print("  3) Üniversite-Alan Grafı")
        choice = input("Graf seçimi (1/2/3): ").strip()

        graph_map = {
            "1": (self.similarity_graph, "Akademisyen Benzerlik Ağı", "outputs/figures/genel_benzerlik_agi.png", self.id_to_name),
            "2": (self.field_graph, "Çalışma Alanları İlişki Ağı", "outputs/figures/genel_alan_agi.png", None),
            "3": (self.university_field_graph, "Üniversite-Alan Uzmanlık Ağı", "outputs/figures/genel_universite_alan_agi.png", None),
        }
        if choice not in graph_map:
            print("[Uyarı] Geçersiz seçim. 1, 2 veya 3 girmelisiniz.")
            return

        target_g, title, out_path, labels = graph_map[choice]
        saved = plot_full_graph(target_g, title=title, output_path=out_path, node_labels=labels)
        print(f"Genel ağ çizimi kaydedildi: {saved}")

    def _handle_subgraph_plot(self) -> None:
        print("\n--- Alt Graf (Subgraph) Çizimi ---")
        print("  1) Seçilen bir Akademisyenin yakın çevresi")
        print("  2) Seçilen bir Çalışma Alanının yakın çevresi")
        print("  3) Seçilen bir Üniversitenin yakın çevresi")
        choice = input("Odak türü (1/2/3): ").strip()

        if choice == "1":
            ac = self._find_academic(input("Akademisyen adı veya ID: "))
            saved = plot_subgraph(
                self.similarity_graph,
                center_node=ac.id,
                radius=1,
                node_labels=self.id_to_name,
            )
            print(f"Akademisyen alt grafı kaydedildi: {saved}")
        elif choice == "2":
            field = self._find_field(input("Çalışma alanı adı: "))
            saved = plot_subgraph(self.field_graph, center_node=field, radius=1)
            print(f"Alan alt grafı kaydedildi: {saved}")
        elif choice == "3":
            uni = self._find_university(input("Üniversite adı: "))
            saved = plot_subgraph(self.university_field_graph, center_node=uni, radius=1)
            print(f"Üniversite alt grafı kaydedildi: {saved}")
        else:
            print("[Uyarı] Geçersiz odak türü. 1, 2 veya 3 girmelisiniz.")

    # ------------------------------------------------------------------
    # Ana Menü Döngüsü
    # ------------------------------------------------------------------
    def print_menu(self) -> None:
        print("\n" + "=" * 62)
        print("  AKADEMİK UZMANLIK AĞI ANALİZ SİSTEMİ (BTÜ CENG)")
        print("=" * 62)
        print("  [1]  Sorgu 1  : Temel Sorgular (Alan / Akademisyen / Üniversite)")
        print("  [2]  Sorgu 2  : İki Akademisyen Arası En Kısa Yol (BFS)")
        print("  [3]  Sorgu 3  : Merkezi Düğümler (Derece Sıralaması)")
        print("  [4]  Sorgu 4  : Bağlantılı Bileşen Analizi")
        print("  [5]  Sorgu 5  : En Benzer 5 Akademisyen (Jaccard)")
        print("  [6]  Sorgu 6  : Üniversitelerin Güçlü Olduğu İlk 5 Alan")
        print("  [7]  Sorgu 7  : Benzer Üniversite Çiftleri (Kosinüs Benzerliği)")
        print("  [8]  Sorgu 8  : Üniversiteler Arası İşbirliği Önerileri")
        print("  [9]  Sorgu 9  : Nadir Alanlar (1 veya 2 Üniversitede)")
        print("  [10] Sorgu 10 : Danışman Önerisi (Üniversite Filtreli)")
        print("-" * 62)
        print("  [11] Performans Ölçümü (All-Pairs vs. Inverted Index)")
        print("  [12] Görselleştirme: Tüm Ağın Genel Görünümü (PNG)")
        print("  [13] Görselleştirme: Yakın Çevre Alt Graf Çizimi (PNG)")
        print("  [0]  Çıkış")
        print("=" * 62)

    def run(self) -> None:
        actions: dict[str, Callable[[], None]] = {
            "1": self._handle_query_1,
            "2": self._handle_query_2,
            "3": self._handle_query_3,
            "4": self._handle_query_4,
            "5": self._handle_query_5,
            "6": self._handle_query_6,
            "7": self._handle_query_7,
            "8": self._handle_query_8,
            "9": self._handle_query_9,
            "10": self._handle_query_10,
            "11": self._handle_benchmark,
            "12": self._handle_full_graph_plot,
            "13": self._handle_subgraph_plot,
        }

        while True:
            self.print_menu()
            try:
                choice = input("Seçiminiz [0-13]: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nProgram sonlandırıldı.")
                break

            if choice == "0":
                print("Çıkış yapılıyor. İyi çalışmalar!")
                break

            handler = actions.get(choice)
            if handler is None:
                print(f"[Hata] '{choice}' geçerli bir menü seçeneği değil. Lütfen 0-13 arası girin.")
                continue

            try:
                handler()
            except ValueError as err:
                print(f"\n[Uyarı] {err}")
            except Exception as err:
                print(f"\n[Hata] İşlem sırasında beklenmeyen bir durum oluştu: {err}")