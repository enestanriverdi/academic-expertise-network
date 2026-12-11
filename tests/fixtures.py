"""
Testlerin ortak kullandığı, elle hesaplanabilir 6 kişilik küçük veri.
Sorumlu: 2. Üye (feature/graph-core)
"""

from __future__ import annotations

from models.academic import Academic


def make_academic_dicts() -> list[dict]:
    return [
        {
            "id": "AC_1",
            "name": "Ayşe Yılmaz",
            "title": "Prof. Dr.",
            "university": "BTÜ",
            "department": "Bilgisayar Mühendisliği",
            "fields": ["ML", "CV"],
        },
        {
            "id": "AC_2",
            "name": "Mehmet Kaya",
            "title": "Doç. Dr.",
            "university": "BTÜ",
            "department": "Bilgisayar Mühendisliği",
            "fields": ["ML", "NLP"],
        },
        {
            "id": "AC_3",
            "name": "Zeynep Çelik",
            "title": "Prof. Dr.",
            "university": "İTÜ",
            "department": "Bilgisayar Mühendisliği",
            "fields": ["ML", "CV", "NLP"],
        },
        {
            "id": "AC_4",
            "name": "Can Demir",
            "title": "Dr. Öğr. Üyesi",
            "university": "ODTÜ",
            "department": "Elektrik-Elektronik Mühendisliği",
            "fields": ["Robotics", "CV"],
        },
        {
            "id": "AC_5",
            "name": "Elif Arslan",
            "title": "Doç. Dr.",
            "university": "ODTÜ",
            "department": "Makine Mühendisliği",
            "fields": ["Robotics"],
        },
        {
            "id": "AC_6",
            "name": "Burak Şahin",
            "title": "Prof. Dr.",
            "university": "Bilkent",
            "department": "Fizik",
            "fields": ["Quantum"],
        },
    ]


def make_academics() -> list[Academic]:
    academics = []
    for data in make_academic_dicts():
        academics.append(Academic.from_dict(data))
    return academics
