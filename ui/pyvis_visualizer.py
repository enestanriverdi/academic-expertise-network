"""
Etkileşimli Graf Görselleştirme Modülü (Bonus 1 - Pyvis)
Sorumlu: 3. Üye (feature/analytics-ui)

Kapsam:
- Özel Graph yapısını tarayıcıda açılabilen, yakınlaştırılabilen ve düğümlerine
  tıklanabilen etkileşimli HTML ağ görünümüne dönüştürür.
- Hem tüm ağ için genel etkileşimli görünüm hem de seçilen bir düğümün
  yakın çevresi için etkileşimli alt graf üretir.
"""

from __future__ import annotations

import os
from pyvis.network import Network

from analytics.advanced_queries import GraphProtocol
from analytics.visualizer import _extract_ego_nodes, _sanitize_filename


def export_interactive_graph(
    graph: GraphProtocol,
    output_path: str = "outputs/interactive/etkilesimli_ag.html",
    node_labels: dict[str, str] | None = None,
    node_details: dict[str, str] | None = None,
    max_nodes: int = 150,
    height: str = "720px",
) -> str:
    """Grafı yakınlaştırılabilir ve tıklanabilir etkileşimli HTML dosyası olarak kaydeder."""
    all_nodes = list(graph.nodes())
    if not all_nodes:
        raise ValueError("Etkileşimli çizim için graf boş; hiç düğüm bulunamadı.")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    if len(all_nodes) > max_nodes:
        sorted_nodes = sorted(all_nodes, key=lambda n: (-graph.degree(n), str(n)))
        selected_nodes = set(sorted_nodes[:max_nodes])
    else:
        selected_nodes = set(all_nodes)

    degrees = {n: graph.degree(n) for n in selected_nodes}
    max_deg = max(degrees.values()) if degrees else 1
    min_deg = min(degrees.values()) if degrees else 0

    net = Network(
        height=height,
        width="100%",
        bgcolor="#FFFFFF",
        font_color="#1E293B",
        directed=False,
        notebook=False,
    )
    net.barnes_hut(
        gravity=-3200,
        central_gravity=0.25,
        spring_length=140,
        spring_strength=0.04,
        damping=0.09,
    )

    for node in selected_nodes:
        deg = degrees[node]
        ratio = (deg - min_deg) / (max_deg - min_deg) if max_deg > min_deg else 0.5
        size = 14 + ratio * 28

        label = node_labels.get(node, str(node)) if node_labels else str(node)
        detail = (
            node_details.get(node, f"Düğüm: {label}\nBağlantı Sayısı (Derece): {deg}")
            if node_details
            else f"Düğüm: {label}\nBağlantı Sayısı (Derece): {deg}"
        )

        net.add_node(
            str(node),
            label=label,
            title=detail,
            size=size,
            color={
                "background": "#2B6CB0" if ratio < 0.7 else "#1B365D",
                "border": "#0F172A",
                "highlight": {"background": "#DC2626", "border": "#7F1D1D"},
            },
        )

    added_edges: set[tuple[str, str]] = set()
    for u in selected_nodes:
        for v, weight in graph.get_neighbors(u).items():
            if v not in selected_nodes:
                continue
            pair = (min(str(u), str(v)), max(str(u), str(v)))
            if pair in added_edges:
                continue
            added_edges.add(pair)

            w_val = float(weight)
            w_text = f"{int(w_val)}" if w_val.is_integer() else f"{w_val:.3f}"
            net.add_edge(
                str(u),
                str(v),
                value=w_val,
                title=f"Bağlantı Ağırlığı: {w_text}",
                color="#94A3B8",
            )

    net.save_graph(output_path)
    return output_path


def export_interactive_subgraph(
    graph: GraphProtocol,
    center_node: str,
    radius: int = 1,
    max_nodes: int = 40,
    output_path: str | None = None,
    node_labels: dict[str, str] | None = None,
    node_details: dict[str, str] | None = None,
    height: str = "650px",
) -> str:
    """Seçilen merkez düğümün yakın çevresini etkileşimli alt graf (HTML) olarak üretir."""
    all_nodes = set(graph.nodes())
    if center_node not in all_nodes:
        lower_map = {str(n).lower(): n for n in all_nodes}
        matched = lower_map.get(center_node.strip().lower())
        if matched is None:
            raise ValueError(f"'{center_node}' düğümü graf yapısında bulunamadı.")
        center_node = matched

    sub_nodes = _extract_ego_nodes(graph, center_node, radius=radius, max_nodes=max_nodes)
    display_center = (
        node_labels.get(center_node, str(center_node))
        if node_labels
        else str(center_node)
    )

    if output_path is None:
        safe_name = _sanitize_filename(display_center)
        output_path = f"outputs/interactive/etkilesimli_alt_graf_{safe_name}.html"

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    net = Network(
        height=height,
        width="100%",
        bgcolor="#FFFFFF",
        font_color="#1E293B",
        directed=False,
        notebook=False,
    )
    net.force_atlas_2based(gravity=-45, spring_length=130)

    for node in sub_nodes:
        is_center = node == center_node
        label = node_labels.get(node, str(node)) if node_labels else str(node)
        deg = graph.degree(node)
        detail = (
            node_details.get(node, f"Düğüm: {label}\nDerece: {deg}")
            if node_details
            else f"Düğüm: {label}\nDerece: {deg}"
        )

        net.add_node(
            str(node),
            label=label,
            title=detail,
            size=34 if is_center else 20,
            color={
                "background": "#DC2626" if is_center else "#2B6CB0",
                "border": "#0F172A",
                "highlight": {"background": "#F59E0B", "border": "#78350F"},
            },
        )

    added_edges: set[tuple[str, str]] = set()
    for u in sub_nodes:
        for v, weight in graph.get_neighbors(u).items():
            if v not in sub_nodes:
                continue
            pair = (min(str(u), str(v)), max(str(u), str(v)))
            if pair in added_edges:
                continue
            added_edges.add(pair)

            w_val = float(weight)
            w_text = f"{int(w_val)}" if w_val.is_integer() else f"{w_val:.3f}"
            net.add_edge(
                str(u),
                str(v),
                value=w_val,
                label=w_text,
                title=f"Ağırlık: {w_text}",
                color="#64748B",
            )

    net.save_graph(output_path)
    return output_path


if __name__ == "__main__":
    from tests.test_queries import MockGraph

    demo = MockGraph()
    demo.add_edge("AC_1", "AC_2", 0.33)
    demo.add_edge("AC_1", "AC_3", 0.67)
    demo.add_edge("AC_3", "AC_4", 0.50)

    labels = {
        "AC_1": "Prof. Dr. Ayşe Yılmaz",
        "AC_2": "Doç. Dr. Ali Kaya",
        "AC_3": "Prof. Dr. Zeynep Demir",
        "AC_4": "Dr. Can Öztürk",
    }
    html_file = export_interactive_graph(demo, node_labels=labels)
    print(f"Etkileşimli HTML ağ oluşturuldu: {html_file}")