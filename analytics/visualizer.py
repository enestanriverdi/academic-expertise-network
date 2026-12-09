"""
Graf Görselleştirme Modülü (Madde 4.5)
Sorumlu: 3. Üye (feature/analytics-ui)
"""

from __future__ import annotations

import os
import re
from collections import deque

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from analytics.advanced_queries import GraphProtocol


def _sanitize_filename(name: str) -> str:
    """Dosya adlarında geçersiz karakterleri temizler."""
    cleaned = re.sub(r"[^\w\s-]", "", name.strip().lower())
    return re.sub(r"[-\s]+", "_", cleaned) or "graf"


def to_networkx_graph(graph: GraphProtocol) -> nx.Graph:
    """Özel Graph nesnesini yalnızca çizim amacıyla yönsüz NetworkX grafına aktarır."""
    nx_graph = nx.Graph()
    for node in graph.nodes():
        nx_graph.add_node(node)
        for neighbor, weight in graph.get_neighbors(node).items():
            if not nx_graph.has_edge(node, neighbor):
                nx_graph.add_edge(node, neighbor, weight=float(weight))
    return nx_graph


def plot_full_graph(
    graph: GraphProtocol,
    title: str = "Akademik Uzmanlık Ağı - Genel Görünüm",
    output_path: str = "outputs/figures/genel_ag.png",
    node_labels: dict[str, str] | None = None,
    top_label_count: int = 25,
    seed: int = 42,
) -> str:
    """Tüm ağın genel görünümünü düğüm boyutları dereceye orantılı olacak şekilde çizer."""
    nx_graph = to_networkx_graph(graph)
    if nx_graph.number_of_nodes() == 0:
        raise ValueError("Görselleştirilecek graf boş; hiç düğüm bulunamadı.")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    degrees = dict(nx_graph.degree())
    max_deg = max(degrees.values()) if degrees else 1
    min_deg = min(degrees.values()) if degrees else 0

    node_sizes = []
    node_colors = []
    for node in nx_graph.nodes():
        deg = degrees[node]
        ratio = (deg - min_deg) / (max_deg - min_deg) if max_deg > min_deg else 0.5
        node_sizes.append(180 + ratio * 1420)
        node_colors.append(deg)

    weights = [data.get("weight", 1.0) for _, _, data in nx_graph.edges(data=True)]
    max_w = max(weights) if weights else 1.0
    edge_widths = [0.6 + (w / max_w) * 2.2 for w in weights]

    sorted_by_deg = sorted(degrees.items(), key=lambda x: (-x[1], str(x[0])))
    top_nodes = {node for node, _ in sorted_by_deg[:top_label_count]}
    labels = {}
    for node in top_nodes:
        raw_label = node_labels.get(node, str(node)) if node_labels else str(node)
        labels[node] = raw_label if len(raw_label) <= 28 else f"{raw_label[:25]}..."

    fig, ax = plt.subplots(figsize=(14, 10), dpi=180)
    k_val = 1.8 / (nx_graph.number_of_nodes() ** 0.5)
    pos = nx.spring_layout(nx_graph, k=k_val, iterations=60, seed=seed)

    nx.draw_networkx_edges(
        nx_graph, pos, ax=ax, width=edge_widths, edge_color="#94A3B8", alpha=0.45
    )
    nodes_artist = nx.draw_networkx_nodes(
        nx_graph,
        pos,
        ax=ax,
        node_size=node_sizes,
        node_color=node_colors,
        cmap=plt.cm.YlGnBu,
        edgecolors="#1E293B",
        linewidths=0.8,
        alpha=0.92,
    )
    nx.draw_networkx_labels(
        nx_graph,
        pos,
        labels=labels,
        ax=ax,
        font_size=8,
        font_weight="bold",
        font_color="#0F172A",
    )

    cbar = plt.colorbar(nodes_artist, ax=ax, shrink=0.75, pad=0.02)
    cbar.set_label("Düğüm Derecesi (Degree)", fontsize=9)

    ax.set_title(
        f"{title}\n(Düğüm: {nx_graph.number_of_nodes()} | Kenar: {nx_graph.number_of_edges()})",
        fontsize=13,
        fontweight="bold",
        color="#1B365D",
        pad=14,
    )
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight")
    plt.close(fig)

    return output_path


def _extract_ego_nodes(
    graph: GraphProtocol,
    center_node: str,
    radius: int = 1,
    max_nodes: int = 35,
) -> set[str]:
    """Merkez düğümden itibaren BFS ile `radius` adım komşuluğundaki düğümleri toplar."""
    visited = {center_node}
    queue: deque[tuple[str, int]] = deque([(center_node, 0)])

    while queue and len(visited) < max_nodes:
        current, dist = queue.popleft()
        if dist >= radius:
            continue

        neighbors = sorted(
            graph.get_neighbors(current).items(),
            key=lambda item: (-item[1], str(item[0])),
        )
        for neighbor, _ in neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, dist + 1))
                if len(visited) >= max_nodes:
                    break

    return visited


def plot_subgraph(
    graph: GraphProtocol,
    center_node: str,
    radius: int = 1,
    max_nodes: int = 35,
    title: str | None = None,
    output_path: str | None = None,
    node_labels: dict[str, str] | None = None,
    show_edge_weights: bool = True,
    seed: int = 42,
) -> str:
    """Seçilen bir akademisyenin, alanın veya üniversitenin yakın çevresini gösteren alt graf çizer."""
    all_nodes = set(graph.nodes())
    if center_node not in all_nodes:
        lower_map = {str(n).lower(): n for n in all_nodes}
        matched = lower_map.get(center_node.strip().lower())
        if matched is None:
            raise ValueError(f"'{center_node}' düğümü graf yapısında bulunamadı.")
        center_node = matched

    sub_nodes = _extract_ego_nodes(graph, center_node, radius=radius, max_nodes=max_nodes)
    full_nx = to_networkx_graph(graph)
    sub_nx = full_nx.subgraph(sub_nodes).copy()

    display_center = (
        node_labels.get(center_node, str(center_node))
        if node_labels
        else str(center_node)
    )
    if output_path is None:
        safe_name = _sanitize_filename(display_center)
        output_path = f"outputs/figures/alt_graf_{safe_name}.png"

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    node_colors = []
    node_sizes = []
    for node in sub_nx.nodes():
        if node == center_node:
            node_colors.append("#DC2626")
            node_sizes.append(1350)
        else:
            node_colors.append("#2B6CB0")
            deg = sub_nx.degree(node)
            node_sizes.append(450 + deg * 90)

    labels = {}
    for node in sub_nx.nodes():
        raw_label = node_labels.get(node, str(node)) if node_labels else str(node)
        labels[node] = raw_label if len(raw_label) <= 30 else f"{raw_label[:27]}..."

    fig, ax = plt.subplots(figsize=(12, 9), dpi=180)
    pos = nx.spring_layout(sub_nx, k=1.1, iterations=70, seed=seed)

    nx.draw_networkx_edges(
        sub_nx, pos, ax=ax, width=1.6, edge_color="#64748B", alpha=0.65
    )
    nx.draw_networkx_nodes(
        sub_nx,
        pos,
        ax=ax,
        node_size=node_sizes,
        node_color=node_colors,
        edgecolors="#0F172A",
        linewidths=1.1,
        alpha=0.95,
    )
    nx.draw_networkx_labels(
        sub_nx,
        pos,
        labels=labels,
        ax=ax,
        font_size=8.5,
        font_weight="bold",
        font_color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.75),
    )

    if show_edge_weights and sub_nx.number_of_edges() <= 60:
        edge_labels = {}
        for u, v, data in sub_nx.edges(data=True):
            w = data.get("weight", 1.0)
            edge_labels[(u, v)] = f"{int(w)}" if float(w).is_integer() else f"{w:.2f}"
        nx.draw_networkx_edge_labels(
            sub_nx,
            pos,
            edge_labels=edge_labels,
            ax=ax,
            font_size=7.5,
            font_color="#334155",
        )

    chart_title = title or f"Alt Graf Görünümü: {display_center} (Yarıçap={radius})"
    ax.set_title(
        f"{chart_title}\n(Alt Graf Düğüm: {sub_nx.number_of_nodes()} | Kenar: {sub_nx.number_of_edges()})",
        fontsize=12.5,
        fontweight="bold",
        color="#1B365D",
        pad=14,
    )
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight")
    plt.close(fig)

    return output_path


if __name__ == "__main__":
    from tests.test_queries import MockGraph

    demo_graph = MockGraph()
    demo_graph.add_edge("AC_1", "AC_2", 0.33)
    demo_graph.add_edge("AC_1", "AC_3", 0.67)
    demo_graph.add_edge("AC_2", "AC_3", 0.25)
    demo_graph.add_edge("AC_3", "AC_4", 0.50)

    demo_labels = {
        "AC_1": "Prof. Dr. Ayşe Yılmaz",
        "AC_2": "Doç. Dr. Ali Kaya",
        "AC_3": "Prof. Dr. Zeynep Demir",
        "AC_4": "Dr. Can Öztürk",
    }

    p1 = plot_full_graph(demo_graph, node_labels=demo_labels)
    p2 = plot_subgraph(demo_graph, center_node="AC_1", radius=1, node_labels=demo_labels)
    print(f"Genel ağ kaydedildi: {p1}")
    print(f"Alt graf kaydedildi: {p2}")