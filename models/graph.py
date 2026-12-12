"""
Sıfırdan yazılmış yönsüz ve ağırlıklı graf sınıfı.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations


class Graph:
    """Komşuluk sözlüğü ile tutulan yönsüz, ağırlıklı graf."""

    def __init__(self, name: str = "") -> None:
        self.name = name
        # {düğüm: {komşu: ağırlık}} şeklinde komşuluk listesi
        self._adj: dict[str, dict[str, float]] = {}

    def _to_float(self, weight) -> float:
        try:
            return float(weight)
        except (TypeError, ValueError):
            raise ValueError(f"Ağırlık sayıya çevrilemedi: {weight!r}")

    def add_node(self, node: str) -> None:
        # Düğüm zaten varsa komşularını silmemek için dokunmuyoruz
        if node not in self._adj:
            self._adj[node] = {}

    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        if u == v:
            raise ValueError(f"Kendine kenar eklenemez: {u!r}")
        w = self._to_float(weight)
        self.add_node(u)
        self.add_node(v)
        # Yönsüz graf olduğu için kenarı iki tarafa da yazıyoruz
        self._adj[u][v] = w
        self._adj[v][u] = w

    def increase_weight(self, u: str, v: str, amount: float = 1.0) -> None:
        amount = self._to_float(amount)
        new_weight = self.get_weight(u, v) + amount
        self.add_edge(u, v, new_weight)

    def remove_edge(self, u: str, v: str) -> None:
        if not self.has_edge(u, v):
            raise KeyError(f"Kenar bulunamadı: {u!r} - {v!r}")
        del self._adj[u][v]
        del self._adj[v][u]

    def remove_node(self, node: str) -> None:
        if node not in self._adj:
            raise KeyError(f"Düğüm bulunamadı: {node!r}")
        # Önce komşuların listesinden bu düğümü siliyoruz
        for neighbor in self._adj[node]:
            del self._adj[neighbor][node]
        del self._adj[node]

    def nodes(self) -> list[str]:
        return list(self._adj.keys())

    def get_neighbors(self, node: str) -> dict[str, float]:
        if node not in self._adj:
            return {}
        # Kopya dönüyoruz ki dışarıdan yapılan değişiklik grafı bozmasın
        return dict(self._adj[node])

    def get_weight(self, u: str, v: str) -> float:
        if u not in self._adj:
            return 0.0
        return self._adj[u].get(v, 0.0)

    def degree(self, node: str) -> int:
        if node not in self._adj:
            return 0
        return len(self._adj[node])

    def has_node(self, node: str) -> bool:
        return node in self._adj

    def has_edge(self, u: str, v: str) -> bool:
        if u not in self._adj:
            return False
        return v in self._adj[u]

    def edges(self) -> list[tuple[str, str, float]]:
        edge_list = []
        seen = set()
        for u in self._adj:
            for v, w in self._adj[u].items():
                # Her kenar iki tarafta da kayıtlı, bir kez eklemek için
                if v in seen:
                    continue
                edge_list.append((u, v, w))
            seen.add(u)
        return edge_list

    def weighted_degree(self, node: str) -> float:
        total = 0.0
        for w in self.get_neighbors(node).values():
            total += w
        return total

    def node_count(self) -> int:
        return len(self._adj)

    def edge_count(self) -> int:
        total = 0
        for neighbors in self._adj.values():
            total += len(neighbors)
        # Her kenar iki kez sayıldı
        return total // 2

    def __len__(self) -> int:
        return self.node_count()

    def __contains__(self, node) -> bool:
        return node in self._adj

    def __repr__(self) -> str:
        return f"Graph(name={self.name!r}, nodes={self.node_count()}, edges={self.edge_count()})"
