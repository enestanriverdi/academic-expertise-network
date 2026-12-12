"""
Streamlit Web Arayüzü (Bonus 2)
Sorumlu: 3. Üye (feature/analytics-ui)

Çalıştırmak için proje kök dizininde:
    streamlit run ui/streamlit_app.py
"""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

# Proje kök dizinini Python arama yoluna ekle
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import streamlit.components.v1 as components

from analytics.advanced_queries import (
    compute_jaccard_similarity,
    get_inter_university_collaborations,
    get_rare_fields,
    get_similar_universities,
    get_university_top_fields,
    recommend_advisors,
)
from analytics.benchmark import run_scaling_benchmark, run_single_benchmark
from analytics.visualizer import plot_full_graph, plot_subgraph
from main import _build_graphs, _load_academics
from ui.pyvis_visualizer import export_interactive_graph, export_interactive_subgraph

st.set_page_config(
    page_title="Akademik Uzmanlık Ağı | BTÜ CENG",
    page_icon="🕸️",
    layout="wide",
)


@st.cache_resource
def load_system_state():
    """Veri setini ve 4 grafı bellekte önbelleğe alarak yükler."""
    academics = _load_academics()
    af_graph, sim_graph, field_graph, uni_field_graph = _build_graphs(academics)

    hierarchy_fn = None
    try:
        from analytics.bonus_analytics import DEFAULT_HIERARCHY, FieldHierarchy  # type: ignore

        hierarchy_fn = FieldHierarchy(DEFAULT_HIERARCHY).hierarchical_similarity
    except ImportError:
        pass

    return academics, af_graph, sim_graph, field_graph, uni_field_graph, hierarchy_fn


def main() -> None:
    academics, af_graph, sim_graph, field_graph, uni_field_graph, hierarchy_fn = (
        load_system_state()
    )

    ac_by_id = {ac.id: ac for ac in academics}
    id_to_label = {ac.id: f"{ac.title} {ac.name} ({ac.university})".strip() for ac in academics}
    id_to_short = {ac.id: f"{ac.title} {ac.name}".strip() for ac in academics}
    node_details = {
        ac.id: (
            f"{ac.title} {ac.name}\n"
            f"Üniversite: {ac.university}\n"
            f"Birim: {ac.department}\n"
            f"Alanlar: {', '.join(sorted(ac.fields))}"
        )
        for ac in academics
    }

    all_universities = sorted({ac.university for ac in academics if ac.university})
    all_fields = sorted({f for ac in academics for f in ac.fields})

    # ==================== YAN MENÜ (SIDEBAR) ====================
    st.sidebar.title("Akademik Uzmanlık Ağı")
    st.sidebar.caption("BTÜ Bilgisayar Mühendisliği • Python Dönem Projesi")

    section = st.sidebar.radio(
        "Analiz Modülü Seçin:",
        [
            "1. Genel Bakış & Veri Özeti",
            "2. Temel Graf Sorguları (Sorgu 1–5)",
            "3. İleri Analizler & Danışman Önerisi (Sorgu 6–10)",
            "4. Performans Kıyaslaması (Benchmark)",
            "5. Görselleştirme & Etkileşimli Ağ (Pyvis)",
        ],
    )

    st.sidebar.divider()
    st.sidebar.metric("Toplam Akademisyen", len(academics))
    st.sidebar.metric("Üniversite Sayısı", len(all_universities))
    st.sidebar.metric("Benzersiz Çalışma Alanı", len(all_fields))

    # ==================== 1. GENEL BAKIŞ ====================
    if section == "1. Genel Bakış & Veri Özeti":
        st.title("Akademik Uzmanlık Ağı — Genel Bakış")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Akademisyen", len(academics))
        col2.metric("Üniversite", len(all_universities))
        col3.metric("Çalışma Alanı", len(all_fields))
        col4.metric("Benzerlik Düğümü", len(sim_graph.nodes()))

        st.subheader("Yüklü Akademisyen Kayıtları")
        table_rows = [
            {
                "ID": ac.id,
                "Unvan & Ad": f"{ac.title} {ac.name}".strip(),
                "Üniversite": ac.university,
                "Birim": ac.department,
                "Çalışma Alanları": ", ".join(sorted(ac.fields)),
            }
            for ac in academics
        ]
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

    # ==================== 2. SORGU 1 - 5 ====================
    elif section == "2. Temel Graf Sorguları (Sorgu 1–5)":
        st.title("Çekirdek Graf Sorguları (Sorgu 1 – Sorgu 5)")
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            [
                "Sorgu 1: Temel Listeleme",
                "Sorgu 2: En Kısa Yol (BFS)",
                "Sorgu 3: Merkezi Düğümler",
                "Sorgu 4: Bağlı Bileşenler",
                "Sorgu 5: Benzer Akademisyenler",
            ]
        )

        with tab1:
            mode = st.selectbox(
                "Sorgu Türü",
                [
                    "Bir alandaki akademisyenler",
                    "Bir akademisyenin alanları",
                    "Bir üniversitedeki akademisyenler",
                ],
            )
            if mode == "Bir alandaki akademisyenler" and all_fields:
                sel_field = st.selectbox("Çalışma Alanı", all_fields)
                neighbors = af_graph.get_neighbors(sel_field)
                matched = [ac_by_id[nid] for nid in neighbors if nid in ac_by_id]
                st.write(f"**{sel_field}** alanında çalışan **{len(matched)}** akademisyen:")
                for ac in matched:
                    st.write(f"- **{ac.title} {ac.name}** — {ac.university}")

            elif mode == "Bir akademisyenin alanları" and academics:
                sel_ac_id = st.selectbox(
                    "Akademisyen", list(id_to_label.keys()), format_func=lambda x: id_to_label[x]
                )
                ac = ac_by_id[sel_ac_id]
                st.info(f"**{ac.title} {ac.name}** ({ac.university} - {ac.department})")
                st.write("Çalışma Alanları:", ", ".join(sorted(ac.fields)))

            elif mode == "Bir üniversitedeki akademisyenler" and all_universities:
                sel_uni = st.selectbox("Üniversite", all_universities)
                matched = [ac for ac in academics if ac.university == sel_uni]
                st.write(f"**{sel_uni}** bünyesinde **{len(matched)}** akademisyen:")
                for ac in matched:
                    st.write(f"- **{ac.title} {ac.name}**: {', '.join(sorted(ac.fields))}")

        with tab2:
            st.subheader("İki Akademisyen Arası En Kısa Bağlantı Yolu (BFS)")
            c1, c2 = st.columns(2)
            start_id = c1.selectbox(
                "Başlangıç Akademisyeni",
                list(id_to_label.keys()),
                format_func=lambda x: id_to_label[x],
                key="bfs_start",
            )
            end_id = c2.selectbox(
                "Hedef Akademisyen",
                list(id_to_label.keys()),
                index=min(2, len(academics) - 1),
                format_func=lambda x: id_to_label[x],
                key="bfs_end",
            )
            if st.button("En Kısa Yolu Bul", type="primary"):
                visited = {start_id}
                queue = deque([[start_id]])
                found = None
                while queue:
                    path = queue.popleft()
                    if path[-1] == end_id:
                        found = path
                        break
                    for nxt in af_graph.get_neighbors(path[-1]):
                        if nxt not in visited:
                            visited.add(nxt)
                            queue.append(path + [nxt])

                if found:
                    steps = [id_to_short.get(n, n) for n in found]
                    st.success(f"En Kısa Yol ({len(found) - 1} adım): " + "  →  ".join(steps))
                else:
                    st.warning("Seçilen iki akademisyen arasında bağlantı yolu bulunamadı.")

        with tab3:
            top_n = st.slider("Gösterilecek kayıt sayısı", 3, 20, 5)
            c1, c2 = st.columns(2)
            ac_deg = sorted(
                [(f"{ac.title} {ac.name}", ac.university, af_graph.degree(ac.id)) for ac in academics],
                key=lambda x: -x[2],
            )[:top_n]
            c1.markdown("**En Çok Alanda Çalışan Akademisyenler**")
            c1.dataframe(
                [{"Akademisyen": a, "Üniversite": u, "Alan Sayısı": d} for a, u, d in ac_deg],
                use_container_width=True,
                hide_index=True,
            )

            f_deg = sorted([(f, af_graph.degree(f)) for f in all_fields], key=lambda x: -x[1])[:top_n]
            c2.markdown("**En Popüler Çalışma Alanları**")
            c2.dataframe(
                [{"Çalışma Alanı": f, "Akademisyen Sayısı": d} for f, d in f_deg],
                use_container_width=True,
                hide_index=True,
            )

        with tab4:
            visited_comp: set[str] = set()
            components_list: list[list[str]] = []
            for node in sim_graph.nodes():
                if node not in visited_comp:
                    comp = []
                    q = deque([node])
                    visited_comp.add(node)
                    while q:
                        curr = q.popleft()
                        comp.append(curr)
                        for nxt in sim_graph.get_neighbors(curr):
                            if nxt not in visited_comp:
                                visited_comp.add(nxt)
                                q.append(nxt)
                    components_list.append(comp)
            components_list.sort(key=len, reverse=True)

            m1, m2, m3 = st.columns(3)
            m1.metric("Toplam Bileşen Sayısı", len(components_list))
            m2.metric("Kopuk Grup Var mı?", "Evet" if len(components_list) > 1 else "Hayır")
            m3.metric("En Büyük Bileşen", f"{len(components_list[0]) if components_list else 0} kişi")

        with tab5:
            ref_id = st.selectbox(
                "Referans Akademisyen",
                list(id_to_label.keys()),
                format_func=lambda x: id_to_label[x],
                key="sim_ref",
            )
            ref_ac = ac_by_id[ref_id]
            scored = []
            for nid, w in sim_graph.get_neighbors(ref_id).items():
                if nid in ac_by_id:
                    other = ac_by_id[nid]
                    score = float(w) if w > 0 else compute_jaccard_similarity(ref_ac.fields, other.fields)
                    scored.append((other, score))
            scored.sort(key=lambda x: -x[1])

            if scored:
                st.dataframe(
                    [
                        {
                            "Akademisyen": f"{o.title} {o.name}",
                            "Üniversite": o.university,
                            "Jaccard Skoru": round(s, 4),
                            "Ortak Alanlar": ", ".join(sorted(ref_ac.fields & o.fields)),
                        }
                        for o, s in scored[:5]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("Ortak çalışma alanı bulunan başka akademisyen yok.")

    # ==================== 3. SORGU 6 - 10 ====================
    elif section == "3. İleri Analizler & Danışman Önerisi (Sorgu 6–10)":
        st.title("İleri Düzey Ağ Analizleri (Sorgu 6 – Sorgu 10)")
        tab6, tab7, tab8, tab9, tab10 = st.tabs(
            [
                "Sorgu 6: Güçlü Alanlar",
                "Sorgu 7: Benzer Üniversiteler",
                "Sorgu 8: İşbirliği Önerisi",
                "Sorgu 9: Nadir Alanlar",
                "Sorgu 10: Danışman Önerisi",
            ]
        )

        with tab6:
            uni_choice = st.selectbox("Üniversite Seçin", ["Tümü"] + all_universities)
            target_u = None if uni_choice == "Tümü" else uni_choice
            top_fields = get_university_top_fields(uni_field_graph, academics, university_name=target_u, top_k=5)
            rows = [
                {
                    "Üniversite": u,
                    "En Güçlü 5 Alan": ", ".join(f"{fld} ({cnt})" for fld, cnt in flist),
                }
                for u, flist in top_fields.items()
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)

        with tab7:
            k_uni = st.slider("Listelenecek üniversite çifti sayısı", 3, 25, 10)
            uni_pairs = get_similar_universities(uni_field_graph, academics, top_k=k_uni)
            st.dataframe(
                [
                    {
                        "Üniversite 1": u1,
                        "Üniversite 2": u2,
                        "Kosinüs Benzerliği": sim,
                        "Ortak Alan Sayısı": len(common),
                        "Ortak Alanlar": ", ".join(common[:6]),
                    }
                    for u1, u2, sim, common in uni_pairs
                ],
                use_container_width=True,
                hide_index=True,
            )

        with tab8:
            k_col = st.slider("Listelenecek işbirliği önerisi sayısı", 3, 25, 10)
            collabs = get_inter_university_collaborations(academics, sim_graph, top_k=k_col)
            st.dataframe(
                [
                    {
                        "Akademisyen 1": f"{a1.title} {a1.name} ({a1.university})",
                        "Akademisyen 2": f"{a2.title} {a2.name} ({a2.university})",
                        "Jaccard Skoru": score,
                        "Ortak Alanlar": ", ".join(shared),
                    }
                    for a1, a2, score, shared in collabs
                ],
                use_container_width=True,
                hide_index=True,
            )

        with tab9:
            rare = get_rare_fields(uni_field_graph, academics, max_universities=2)
            st.write(f"Yalnızca 1 veya 2 üniversitede çalışılan **{len(rare)}** nadir alan tespit edildi:")
            st.dataframe(
                [
                    {
                        "Nadir Çalışma Alanı": fld,
                        "Üniversite Sayısı": u_cnt,
                        "Üniversite Dağılımı": ", ".join(f"{u} ({c})" for u, c in brk),
                    }
                    for fld, u_cnt, brk in rare
                ],
                use_container_width=True,
                hide_index=True,
            )

        with tab10:
            st.subheader("İlgi Alanlarına Göre Danışman Önerisi")
            selected_interests = st.multiselect(
                "İlgi alanlarınızı seçin:", options=all_fields, default=all_fields[:2]
            )
            custom_interest = st.text_input("Veya listede olmayan alanları virgülle yazın (isteğe bağlı):")
            uni_opt = st.selectbox("Üniversite Filtresi:", ["Tüm Üniversiteler"] + all_universities)

            use_hierarchy = False
            if hierarchy_fn is not None:
                use_hierarchy = st.checkbox(
                    "Bonus 4: Alan Hiyerarşisi Benzerliğini Kullan (AI → ML → DL)", value=True
                )

            if st.button("Danışman Önerilerini Getir", type="primary"):
                query_set = set(selected_interests)
                if custom_interest.strip():
                    query_set.update(f.strip() for f in custom_interest.split(",") if f.strip())

                if not query_set:
                    st.warning("Lütfen en az bir ilgi alanı seçin veya yazın.")
                else:
                    uni_f = None if uni_opt == "Tüm Üniversiteler" else uni_opt
                    sim_callable = hierarchy_fn if (use_hierarchy and hierarchy_fn) else None
                    recs = recommend_advisors(
                        academics,
                        query_fields=query_set,
                        university_filter=uni_f,
                        similarity_fn=sim_callable,
                        top_k=10,
                    )
                    if recs:
                        st.dataframe(
                            [
                                {
                                    "Sıra": idx,
                                    "Akademisyen": f"{ac.title} {ac.name}",
                                    "Üniversite": ac.university,
                                    "Benzerlik Skoru": score,
                                    "Çalışma Alanları": ", ".join(sorted(ac.fields)),
                                }
                                for idx, (ac, score) in enumerate(recs, 1)
                            ],
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.info("Seçilen kriterlere uygun danışman bulunamadı.")

    # ==================== 4. PERFORMANS KIYASLAMASI ====================
    elif section == "4. Performans Kıyaslaması (Benchmark)":
        st.title("Algoritma Performans Kıyaslaması: All-Pairs O(N²) vs. Inverted Index")
        include_scaling = st.checkbox(
            "Sentetik ölçek testlerini (N = 100, 300, 600, 1000) dahil et", value=True
        )
        if st.button("Performans Testini Çalıştır", type="primary"):
            with st.spinner("Süreler time.perf_counter() ile ölçülüyor..."):
                if include_scaling:
                    records = run_scaling_benchmark(real_academics=academics)
                else:
                    records = [run_single_benchmark(academics, dataset_label="Aktif Veri Seti")]

            st.dataframe(
                [
                    {
                        "Veri Seti": r.dataset_label,
                        "N": r.academic_count,
                        "All-Pairs Karşılaştırma": r.all_pairs_comparisons,
                        "Inverted Index Aday Çift": r.inverted_index_candidates,
                        "All-Pairs Süre (ms)": r.all_pairs_ms,
                        "Inverted Index Süre (ms)": r.inverted_index_ms,
                        "Hızlanma (x)": f"{r.speedup_ratio:.2f}x",
                        "Sonuçlar Eşit mi?": "Evet" if r.results_identical else "Hayır",
                    }
                    for r in records
                ],
                use_container_width=True,
                hide_index=True,
            )

    # ==================== 5. GÖRSELLEŞTİRME & PYVIS ====================
    elif section == "5. Görselleştirme & Etkileşimli Ağ (Pyvis)":
        st.title("Ağ Görselleştirme ve Etkileşimli Pyvis Haritası")
        viz_mode = st.radio(
            "Görselleştirme Türü:",
            [
                "Etkileşimli Genel Ağ (Pyvis HTML)",
                "Etkileşimli Alt Graf (Pyvis HTML)",
                "Genel Ağ Görünümü (Statik Matplotlib PNG)",
                "Alt Graf (Subgraph) Çizimi (Statik Matplotlib PNG)",
            ],
        )

        if viz_mode == "Etkileşimli Genel Ağ (Pyvis HTML)":
            graph_choice = st.selectbox(
                "Etkileşimli Graf Seçin:",
                ["Akademisyen Benzerlik Grafı", "Alan İlişki Grafı", "Üniversite-Alan Grafı"],
            )
            if graph_choice == "Akademisyen Benzerlik Grafı":
                html_path = export_interactive_graph(
                    sim_graph,
                    output_path="outputs/interactive/st_benzerlik_agi.html",
                    node_labels=id_to_short,
                    node_details=node_details,
                )
            elif graph_choice == "Alan İlişki Grafı":
                html_path = export_interactive_graph(
                    field_graph, output_path="outputs/interactive/st_alan_agi.html"
                )
            else:
                html_path = export_interactive_graph(
                    uni_field_graph, output_path="outputs/interactive/st_uni_alan_agi.html"
                )

            with open(html_path, encoding="utf-8") as f:
                components.html(f.read(), height=740, scrolling=True)

        elif viz_mode == "Etkileşimli Alt Graf (Pyvis HTML)":
            focus_type = st.selectbox("Odak Düğüm Türü:", ["Akademisyen", "Çalışma Alanı", "Üniversite"])
            if focus_type == "Akademisyen":
                sel_id = st.selectbox(
                    "Akademisyen Seçin:",
                    list(id_to_label.keys()),
                    format_func=lambda x: id_to_label[x],
                )
                html_path = export_interactive_subgraph(
                    sim_graph,
                    center_node=sel_id,
                    radius=1,
                    node_labels=id_to_short,
                    node_details=node_details,
                )
            elif focus_type == "Çalışma Alanı":
                sel_f = st.selectbox("Alan Seçin:", all_fields)
                html_path = export_interactive_subgraph(field_graph, center_node=sel_f, radius=1)
            else:
                sel_u = st.selectbox("Üniversite Seçin:", all_universities)
                html_path = export_interactive_subgraph(uni_field_graph, center_node=sel_u, radius=1)

            with open(html_path, encoding="utf-8") as f:
                components.html(f.read(), height=680, scrolling=True)

        elif viz_mode == "Genel Ağ Görünümü (Statik Matplotlib PNG)":
            g_choice = st.selectbox(
                "Graf Seçin:",
                ["Akademisyen Benzerlik Grafı", "Alan İlişki Grafı", "Üniversite-Alan Grafı"],
            )
            if g_choice == "Akademisyen Benzerlik Grafı":
                img_path = plot_full_graph(
                    sim_graph,
                    title="Akademisyen Benzerlik Ağı",
                    output_path="outputs/figures/st_genel_benzerlik.png",
                    node_labels=id_to_short,
                )
            elif g_choice == "Alan İlişki Grafı":
                img_path = plot_full_graph(
                    field_graph,
                    title="Çalışma Alanları İlişki Ağı",
                    output_path="outputs/figures/st_genel_alan.png",
                )
            else:
                img_path = plot_full_graph(
                    uni_field_graph,
                    title="Üniversite-Alan Uzmanlık Ağı",
                    output_path="outputs/figures/st_genel_uni_alan.png",
                )
            st.image(img_path, use_container_width=True)

        else:
            focus_type = st.selectbox("Odak Düğüm Türü:", ["Akademisyen", "Çalışma Alanı", "Üniversite"])
            if focus_type == "Akademisyen":
                sel_id = st.selectbox(
                    "Akademisyen Seçin:",
                    list(id_to_label.keys()),
                    format_func=lambda x: id_to_label[x],
                )
                img_path = plot_subgraph(
                    sim_graph, center_node=sel_id, radius=1, node_labels=id_to_short
                )
            elif focus_type == "Çalışma Alanı":
                sel_f = st.selectbox("Alan Seçin:", all_fields)
                img_path = plot_subgraph(field_graph, center_node=sel_f, radius=1)
            else:
                sel_u = st.selectbox("Üniversite Seçin:", all_universities)
                img_path = plot_subgraph(uni_field_graph, center_node=sel_u, radius=1)
            st.image(img_path, use_container_width=True)


if __name__ == "__main__":
    main()