"""
Akademisyen veri sınıfı ve projenin tek Jaccard benzerlik tanımı.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

from dataclasses import dataclass, field


def jaccard_similarity(fields_a: set[str], fields_b: set[str]) -> float:
    """İki alan kümesinin Jaccard benzerliğini döndürür: |A ∩ B| / |A ∪ B|."""
    union = fields_a | fields_b
    # İki küme de boşsa sıfıra bölmemek için 0.0 dönüyoruz
    if len(union) == 0:
        return 0.0
    common = fields_a & fields_b
    return len(common) / len(union)


# eq=False: dataclass'ın ürettiği __eq__ tüm alanları karşılaştırır ve sınıfı
# hash'lenemez yapar. Biz eşitliği ve hash'i id üzerinden kendimiz yazıyoruz.
@dataclass(eq=False)
class Academic:
    id: str
    name: str
    title: str
    university: str
    department: str
    fields: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.id = str(self.id or "").strip()
        self.name = str(self.name or "").strip()
        self.title = str(self.title or "").strip()
        self.university = str(self.university or "").strip()
        self.department = str(self.department or "").strip()

        # fields list, tuple veya set gelebilir; boş elemanları atıp set yapıyoruz
        clean_fields = set()
        for item in self.fields or []:
            text = str(item).strip()
            if text != "":
                clean_fields.add(text)
        self.fields = clean_fields

        if self.id == "":
            raise ValueError("Akademisyen id'si boş olamaz.")
        if self.name == "":
            raise ValueError(f"Akademisyen adı boş olamaz (id={self.id}).")

    @property
    def full_name(self) -> str:
        """Unvan ile birlikte ad, ör. "Prof. Dr. Ayşe Yılmaz"."""
        if self.title == "":
            return self.name
        # Ad zaten unvanla başlıyorsa unvanı ikinci kez eklemiyoruz
        if self.name.startswith(self.title):
            return self.name
        return self.title + " " + self.name

    def common_fields(self, other: Academic) -> set[str]:
        return self.fields & other.fields

    def similarity_to(self, other: Academic) -> float:
        return jaccard_similarity(self.fields, other.fields)

    def to_dict(self) -> dict:
        """JSON'a yazılabilir sözlük; fields sıralı liste olur."""
        return {
            "id": self.id,
            "name": self.name,
            "title": self.title,
            "university": self.university,
            "department": self.department,
            "fields": sorted(self.fields),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Academic:
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            title=data.get("title", ""),
            university=data.get("university", ""),
            department=data.get("department", ""),
            fields=data.get("fields", []),
        )

    def __eq__(self, other) -> bool:
        if not isinstance(other, Academic):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.university})"
