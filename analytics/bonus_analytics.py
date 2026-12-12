"""
Bonus analizler: alan hiyerarşisi ile danışman önerisi ve topluluk tespiti.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

from dataclasses import dataclass

from models.academic import Academic
from models.graph import Graph

EXACT_MATCH = 1.0
PARENT_CHILD_MATCH = 0.5
SIBLING_MATCH = 0.25

# Üst alan -> alt alanlar. Alt alan isimleri veri setinde birebir geçen isimlerdir.
DEFAULT_HIERARCHY: dict[str, list[str]] = {
    "Artificial Intelligence": [
        "Machine Learning", "Computer Vision", "Natural Language Processing",
        "Artificial Intelligence Applications", "Explainable Artificial Intelligence",
        "Ethics and Social Impacts of AI", "Multi-Agent Systems and Negotiation",
        "Ai-Based Problem Solving and Planning", "Fuzzy Logic and Control Systems",
    ],
    "Machine Learning": [
        "Machine Learning and Algorithms", "Machine Learning and Data Classification",
        "Data Mining and Machine Learning Applications", "Advanced Neural Network Applications",
        "Neural Networks and Applications", "Domain Adaptation and Few-Shot Learning",
        "Imbalanced Data Classification Techniques", "Adversarial Robustness in Machine Learning",
        "Machine Learning in Healthcare", "Advanced Graph Neural Networks",
        "Reinforcement Learning in Robotics",
    ],
    "Computer Vision": [
        "Medical Image Segmentation Techniques", "Face and Expression Recognition",
        "Face Recognition and Analysis", "Image and Object Detection Techniques",
        "Human Pose and Action Recognition", "Video Surveillance and Tracking Methods",
        "Remote-Sensing Image Classification", "Advanced Image Processing Techniques",
    ],
    "Natural Language Processing": [
        "Natural Language Processing Techniques", "Topic Modeling",
        "Sentiment Analysis and Opinion Mining", "Text and Document Classification Technologies",
        "Speech Recognition and Synthesis", "Hate Speech and Cyberbullying Detection",
        "Advanced Text Analysis Techniques",
    ],
    "Cybersecurity": [
        "Network Security and Intrusion Detection", "Cryptography and Data Security",
        "Advanced Malware Detection Techniques", "Spam and Phishing Detection",
        "Web Application Security Vulnerabilities", "Information and Cyber Security",
        "Digital and Cyber Forensics", "Privacy-Preserving Technologies in Data",
        "User Authentication and Security Systems",
    ],
    "Computer Networks": [
        "Wireless Networks and Protocols", "Software-Defined Networks and 5G",
        "Mobile Ad Hoc Networks", "Energy Efficient Wireless Sensor Networks",
        "Network Traffic and Congestion Control", "Iot and Edge/fog Computing",
        "Peer-To-Peer Network Technologies",
    ],
    "Software Engineering": [
        "Software Engineering Research", "Software Testing and Debugging Techniques",
        "Model-Driven Software Engineering Techniques", "Software Reliability and Analysis Research",
        "Formal Methods in Verification", "Open Source Software Innovations",
    ],
    "Optimization": [
        "Metaheuristic Optimization Algorithms Research", "Evolutionary Algorithms and Applications",
        "Advanced Multi-Objective Optimization Algorithms", "Stochastic Gradient Optimization Techniques",
    ],
    "Educational Technology": [
        "Educational Technology and E-Learning", "Intelligent Tutoring Systems and Adaptive Learning",
        "Mobile Learning in Education", "Teaching and Learning Programming", "Online Learning and Analytics",
    ],
}


class FieldHierarchy:
    """Alanlar arasındaki üst/alt ilişkisini tutar ve kısmi eşleşme puanı verir."""

    def __init__(self, hierarchy_map: dict[str, list[str]]) -> None:
        # Bir alanın birden fazla üstü olabilir, bu yüzden küme tutuyoruz
        self._parents: dict[str, set[str]] = {}
        self._children: dict[str, set[str]] = {}
        for parent, children in hierarchy_map.items():
            for child in children:
                if child == parent:
                    raise ValueError(f"'{parent}' alanı kendi kendisinin üst alanı olamaz.")
                if parent not in self._children:
                    self._children[parent] = set()
                self._children[parent].add(child)
                if child not in self._parents:
                    self._parents[child] = set()
                self._parents[child].add(parent)

    def parents_of(self, field: str) -> set[str]:
        return set(self._parents.get(field, set()))

    def children_of(self, field: str) -> set[str]:
        return set(self._children.get(field, set()))

    def match_score(self, field_a: str, field_b: str) -> float:
        """Aynı alan 1.0, doğrudan üst/alt 0.5, kardeş 0.25, aksi halde 0.0."""
        if field_a == field_b:
            return EXACT_MATCH
        parents_a = self.parents_of(field_a)
        parents_b = self.parents_of(field_b)
        if field_b in parents_a or field_a in parents_b:
            return PARENT_CHILD_MATCH
        if len(parents_a & parents_b) > 0:
            return SIBLING_MATCH
        return 0.0

    def hierarchical_similarity(self, query_fields: set[str], academic_fields: set[str]) -> float:
        """Yumuşak Jaccard: S / (|Q| + |A| - S). Hiyerarşi boşsa normal Jaccard'a eşittir."""
        if len(query_fields) == 0 or len(academic_fields) == 0:
            return 0.0

        # Her sorgu alanı için akademisyenin en iyi eşleşen alanının puanını topluyoruz
        total_score = 0.0
        for query_field in query_fields:
            best_score = 0.0
            for academic_field in academic_fields:
                score = self.match_score(query_field, academic_field)
                if score > best_score:
                    best_score = score
            total_score += best_score

        denominator = len(query_fields) + len(academic_fields) - total_score
        if denominator <= 0:
            return 0.0
        result = total_score / denominator
        if result < 0.0:
            result = 0.0
        if result > 1.0:
            result = 1.0
        return result


@dataclass
class CommunityReport:
    community_id: int
    size: int
    university_count: int
    top_university: str
    top_university_ratio: float
    top_fields: list[str]
    crosses_universities: bool


def _to_networkx(graph: Graph):
    """Kendi Graph sınıfımızı networkx grafına çevirir (sadece topluluk tespiti için)."""
    import networkx as nx

    nx_graph = nx.Graph()
    for node in graph.nodes():
        nx_graph.add_node(node)
    for u, v, weight in graph.edges():
        nx_graph.add_edge(u, v, weight=weight)
    return nx_graph


def detect_communities(sim_graph: Graph, seed: int = 42) -> list[set[str]]:
    """Benzerlik grafında Louvain ile toplulukları bulur. Sabit seed ile sonuç hep aynıdır."""
    # networkx'i burada import ediyoruz; yoksa sadece bu fonksiyon çalışmaz, FieldHierarchy etkilenmez
    import networkx as nx

    nx_graph = _to_networkx(sim_graph)
    communities = nx.community.louvain_communities(nx_graph, weight="weight", seed=seed)
    return list(communities)


def _most_common(counts: dict[str, int], limit: int) -> list[str]:
    """Sayaç sözlüğünden en sık geçen isimleri döner (eşitlikte alfabetik)."""
    items = list(counts.items())
    items.sort(key=lambda item: (-item[1], item[0]))
    names = []
    for name, _ in items[:limit]:
        names.append(name)
    return names


def analyze_communities(
    communities: list[set[str]],
    academics_by_id: dict[str, Academic],
    min_size: int = 3,
) -> list[CommunityReport]:
    """Her topluluğun üniversite ve alan dağılımını çıkarır, büyükten küçüğe sıralar."""
    reports = []
    for community_id, community in enumerate(communities):
        university_counts: dict[str, int] = {}
        field_counts: dict[str, int] = {}
        size = 0
        for academic_id in community:
            if academic_id not in academics_by_id:
                continue
            academic = academics_by_id[academic_id]
            size += 1
            university_counts[academic.university] = university_counts.get(academic.university, 0) + 1
            for field_name in academic.fields:
                field_counts[field_name] = field_counts.get(field_name, 0) + 1

        if size < min_size:
            continue

        top_university = _most_common(university_counts, 1)[0]
        report = CommunityReport(
            community_id=community_id,
            size=size,
            university_count=len(university_counts),
            top_university=top_university,
            top_university_ratio=university_counts[top_university] / size,
            top_fields=_most_common(field_counts, 3),
            crosses_universities=len(university_counts) > 1,
        )
        reports.append(report)

    reports.sort(key=lambda report: (-report.size, report.community_id))
    return reports


def cross_university_summary(reports: list[CommunityReport]) -> dict:
    """Toplulukların ne kadarının üniversite sınırını aştığını özetler."""
    total = len(reports)
    cross_count = 0
    university_total = 0
    for report in reports:
        if report.crosses_universities:
            cross_count += 1
        university_total += report.university_count

    cross_ratio = 0.0
    avg_university_count = 0.0
    if total > 0:
        cross_ratio = cross_count / total
        avg_university_count = university_total / total

    return {
        "total": total,
        "cross_count": cross_count,
        "cross_ratio": cross_ratio,
        "avg_university_count": avg_university_count,
    }
