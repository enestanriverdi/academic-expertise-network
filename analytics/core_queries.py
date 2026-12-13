"""
Temel graf sorguları (Sorgu 1 - Sorgu 5). Fonksiyonlar yazdırmaz, sonuç döndürür.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

from collections import deque
from typing import Iterable

from models.academic import Academic
from models.graph import Graph


def index_by_id(academics: list[Academic]) -> dict[str, Academic]:
    """Akademisyenleri id'ye göre sözlüğe koyar."""
    academics_by_id = {}
    for academic in academics:
        academics_by_id[academic.id] = academic
    return academics_by_id


# Sorgu 1

def find_academics_by_field(af_graph: Graph, academics_by_id: dict[str, Academic], field: str) -> list[Academic]:
    """Verilen alanda çalışan akademisyenleri isme göre sıralı döndürür."""
    wanted = field.strip().casefold()
    field_node = None
    for node in af_graph.nodes():
        # Akademisyen düğümlerini atlıyoruz, sadece alan düğümlerine bakıyoruz
        if node not in academics_by_id and node.casefold() == wanted:
            field_node = node
            break
    if field_node is None:
        raise ValueError(f"'{field}' alanı bulunamadı.")

    result = []
    for neighbor in af_graph.get_neighbors(field_node):
        if neighbor in academics_by_id:
            result.append(academics_by_id[neighbor])
    result.sort(key=lambda academic: academic.name)
    return result


def get_fields_of_academic(af_graph: Graph, academic_id: str) -> list[str]:
    """Akademisyenin çalışma alanlarını alfabetik sırayla döndürür."""
    if not af_graph.has_node(academic_id):
        raise ValueError(f"'{academic_id}' id'li akademisyen bulunamadı.")
    return sorted(af_graph.get_neighbors(academic_id))


def find_academics_by_university(academics: list[Academic], university: str) -> list[Academic]:
    """Verilen üniversitedeki akademisyenleri isme göre sıralı döndürür."""
    wanted = university.strip().casefold()
    result = []
    for academic in academics:
        if academic.university.casefold() == wanted:
            result.append(academic)
    if not result:
        raise ValueError(f"'{university}' üniversitesinde akademisyen bulunamadı.")
    result.sort(key=lambda academic: academic.name)
    return result


# Sorgu 2

def bfs_shortest_path(graph: Graph, start: str, goal: str) -> list[str] | None:
    """BFS ile iki düğüm arasındaki en kısa yolu bulur, yol yoksa None döner."""
    if not graph.has_node(start):
        raise ValueError(f"'{start}' düğümü grafta yok.")
    if not graph.has_node(goal):
        raise ValueError(f"'{goal}' düğümü grafta yok.")
    if start == goal:
        return [start]

    # Her düğüme hangi düğümden gelindiğini tutuyoruz, yolu en sonda kuruyoruz
    parent = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if current == goal:
            break
        for neighbor in graph.get_neighbors(current):
            if neighbor not in parent:
                parent[neighbor] = current
                queue.append(neighbor)

    if goal not in parent:
        return None

    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


# Sorgu 3

def rank_by_degree(graph: Graph, nodes: Iterable[str], top_n: int = 5) -> list[tuple[str, int]]:
    """Düğümleri dereceye göre sıralar, eşitlikte isme bakar; ilk top_n tanesini döndürür."""
    if top_n <= 0:
        raise ValueError("top_n pozitif bir sayı olmalı.")
    ranking = []
    for node in nodes:
        ranking.append((node, graph.degree(node)))
    ranking.sort(key=lambda item: (-item[1], item[0]))
    return ranking[:top_n]


def top_academics_by_degree(af_graph: Graph, academics: list[Academic], top_n: int = 5) -> list[tuple[Academic, int]]:
    """En çok alanda çalışan akademisyenleri döndürür."""
    if top_n <= 0:
        raise ValueError("top_n pozitif bir sayı olmalı.")
    ranking = []
    for academic in academics:
        ranking.append((academic, af_graph.degree(academic.id)))
    ranking.sort(key=lambda item: (-item[1], item[0].name))
    return ranking[:top_n]


def top_fields_by_degree(af_graph: Graph, fields: Iterable[str], top_n: int = 5) -> list[tuple[str, int]]:
    """En çok akademisyenin çalıştığı alanları döndürür."""
    return rank_by_degree(af_graph, fields, top_n)


# Sorgu 4

def connected_components(graph: Graph) -> list[list[str]]:
    """Bağlı bileşenleri büyükten küçüğe döndürür."""
    visited = set()
    components = []
    # Özyinelemeli DFS büyük grafta recursion limit'e takılabilir, bu yüzden kuyrukla BFS
    for node in sorted(graph.nodes()):
        if node in visited:
            continue
        component = []
        visited.add(node)
        queue = deque([node])
        while queue:
            current = queue.popleft()
            component.append(current)
            for neighbor in graph.get_neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        components.append(component)

    components.sort(key=lambda component: (-len(component), component[0]))
    return components


def component_summary(graph: Graph) -> dict:
    """Bileşen sayısı, en büyük bileşen boyu ve izole düğüm sayısını döndürür."""
    components = connected_components(graph)
    sizes = []
    isolated_count = 0
    for component in components:
        sizes.append(len(component))
        if len(component) == 1:
            isolated_count += 1

    largest_size = 0
    if sizes:
        largest_size = sizes[0]

    return {
        "count": len(components),
        "largest_size": largest_size,
        "isolated_count": isolated_count,
        "sizes": sizes,
    }


# Sorgu 5

def top_similar_academics(sim_graph: Graph, academic_id: str, top_n: int = 5,
                          academics_by_id: dict[str, Academic] | None = None) -> list[tuple[str, float]]:
    """Benzerlik grafındaki komşuları Jaccard skoruna göre sıralar."""
    if not sim_graph.has_node(academic_id):
        raise ValueError(f"'{academic_id}' id'li akademisyen bulunamadı.")
    if top_n <= 0:
        raise ValueError("top_n pozitif bir sayı olmalı.")

    # Kenar ağırlıkları zaten Jaccard benzerliği, yeniden hesaplamıyoruz
    scores = []
    neighbors = sim_graph.get_neighbors(academic_id)
    for other_id in neighbors:
        scores.append((other_id, neighbors[other_id]))

    # Eşit skorda kullanıcı isim gördüğü için isme, isim de aynıysa id'ye göre sıralıyoruz
    if academics_by_id is None:
        scores.sort(key=lambda item: (-item[1], item[0]))
    else:
        scores.sort(key=lambda item: (-item[1], academics_by_id[item[0]].name, item[0]))
    return scores[:top_n]
