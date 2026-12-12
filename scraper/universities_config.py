"""
30+ üniversitenin yapılandırması (1. Üye).

Her kayıt:
  name          : Veri setinde görünecek Türkçe resmi ad
  openalex_name : OpenAlex'te kurum aramasında kullanılan İngilizce ad
  department    : Birim adı (data contract'taki 'department' alanı)
  dept_url      : (opsiyonel) bölüm akademik kadro sayfası -> uni_crawler.py kullanır
  dynamic       : Sayfa JavaScript ile yükleniyorsa True (Selenium kullanılır)
  selectors     : (opsiyonel) crawler için CSS seçicileri {"card","name","title","fields"}
  openalex_id   : (opsiyonel) Biliniyorsa "I123456789" - boşsa ad ile otomatik çözülür

NOT: OpenAlex ID değerleri OpenAlex kurum kayıtlarıyla eşleştirilmiş olanlarda
sabitlenmiştir; diğerlerinde API üzerinden ad çözümleme yapılır. dept_url / selectors
alanları üniversite sitelerine göre elle doğrulanıp doldurulmalıdır. Boş bırakılan üniversitelerde yalnızca OpenAlex kullanılır.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from urllib.parse import urlparse


@dataclass(frozen=True)
class University:
    name: str
    openalex_name: str
    department: str = "Bilgisayar Mühendisliği"
    dept_url: str | None = None
    dynamic: bool = False
    selectors: dict[str, str] = field(default_factory=dict)
    openalex_id: str | None = None

    @property
    def slug(self) -> str:
        """Ham veri önbellek dosya adı için güvenli kısa ad."""
        table = str.maketrans("çğıöşüÇĞİÖŞÜ ", "cgiosuCGIOSU_")
        return "".join(c for c in self.name.translate(table) if c.isalnum() or c == "_").lower()


UNIVERSITIES: list[University] = [
    University("Bursa Teknik Üniversitesi", "Bursa Technical University"),
    University(
        "Orta Doğu Teknik Üniversitesi",
        "Middle East Technical University",
        dept_url="https://ceng.metu.edu.tr/en/faculty-members",
        selectors={
            "card": ".view-personel-faculty-members .view-content .card",
            "name": ".views-field-title h5",
            "fields": ".views-field-field-research-interests .field-content",
        },
        openalex_id="I201799495",
    ),
    University("Boğaziçi Üniversitesi", "Boğaziçi University", openalex_id="I4405392"),
    University("İstanbul Teknik Üniversitesi", "Istanbul Technical University", openalex_id="I48912391"),
    University("Bilkent Üniversitesi", "Bilkent University", "Bilgisayar Mühendisliği"),
    University("Hacettepe Üniversitesi", "Hacettepe University", openalex_id="I66514158"),
    University("Ege Üniversitesi", "Ege University", openalex_id="I41641357"),
    University("Koç Üniversitesi", "Koç University", openalex_id="I1351752"),
    University("Sabancı Üniversitesi", "Sabancı University", "Bilgisayar Bilimi ve Mühendisliği",
        openalex_id="I134235054"),
    University("Yıldız Teknik Üniversitesi", "Yıldız Technical University", openalex_id="I4101805"),
    University("Gebze Teknik Üniversitesi", "Gebze Technical University", openalex_id="I109297418"),
    University("İzmir Yüksek Teknoloji Enstitüsü", "Izmir Institute of Technology"),
    University("Marmara Üniversitesi", "Marmara University", openalex_id="I74897591"),
    University("Dokuz Eylül Üniversitesi", "Dokuz Eylül University", openalex_id="I193615760"),
    University("Ankara Üniversitesi", "Ankara University", openalex_id="I149218525"),
    University("Gazi Üniversitesi", "Gazi University", openalex_id="I95634034"),
    University("Karadeniz Teknik Üniversitesi", "Karadeniz Technical University", openalex_id="I162720556"),
    University("Atatürk Üniversitesi", "Atatürk University", openalex_id="I64134780"),
    University("Selçuk Üniversitesi", "Selçuk University", openalex_id="I137996928"),
    University("Erciyes Üniversitesi", "Erciyes University", openalex_id="I87673952"),
    University("Fırat Üniversitesi", "Fırat University", openalex_id="I143396566"),
    University("Pamukkale Üniversitesi", "Pamukkale University", openalex_id="I48843708"),
    University("Sakarya Üniversitesi", "Sakarya University", openalex_id="I103703290"),
    University("Kocaeli Üniversitesi", "Kocaeli University", openalex_id="I51826884"),
    University("Akdeniz Üniversitesi", "Akdeniz University", openalex_id="I197907453"),
    University("Çukurova Üniversitesi", "Çukurova University", openalex_id="I55931168"),
    University("Eskişehir Teknik Üniversitesi", "Eskişehir Technical University"),
    University("Eskişehir Osmangazi Üniversitesi", "Eskişehir Osmangazi University", openalex_id="I51209816"),
    University("Anadolu Üniversitesi", "Anadolu University", openalex_id="I133743585"),
    University("Uludağ Üniversitesi", "Bursa Uludağ University", openalex_id="I131835042"),
    University("TOBB Ekonomi ve Teknoloji Üniversitesi", "TOBB University of Economics and Technology"),
    University("Başkent Üniversitesi", "Başkent University"),
    University("Özyeğin Üniversitesi", "Özyeğin University", openalex_id="I44925452"),
    University("Atılım Üniversitesi", "Atılım University"),
    University("Çankaya Üniversitesi", "Çankaya University", openalex_id="I106245021"),
    University("İstanbul Üniversitesi-Cerrahpaşa", "Istanbul University-Cerrahpaşa", openalex_id="I4210112471"),
    University("Trakya Üniversitesi", "Trakya University", openalex_id="I12387023"),
    University("Abdullah Gül Üniversitesi", "Abdullah Gül University", openalex_id="I95293974"),
    University("Ankara Yıldırım Beyazıt Üniversitesi", "Ankara Yıldırım Beyazıt University"),
    University("Düzce Üniversitesi", "Düzce University", openalex_id="I54001450"),
]


def validate_universities(universities: list[University] | None = None) -> list[str]:
    """Konfigürasyon hatalarını döndürür; ağ isteği yapmadan statik denetim sağlar."""
    items = UNIVERSITIES if universities is None else universities
    errors: list[str] = []
    names: set[str] = set()
    openalex_names: set[str] = set()
    slugs: set[str] = set()
    openalex_ids: set[str] = set()
    for index, university in enumerate(items, start=1):
        label = university.name or f"#{index}"
        if not university.name.strip():
            errors.append(f"{label}: Türkçe kurum adı boş.")
        if not university.openalex_name.strip():
            errors.append(f"{label}: OpenAlex kurum adı boş.")
        if not university.department.strip():
            errors.append(f"{label}: department/birim adı boş.")
        if university.openalex_name in openalex_names:
            errors.append(f"{label}: tekrar eden OpenAlex kurum arama adı.")
        openalex_names.add(university.openalex_name)
        if university.name in names:
            errors.append(f"{label}: tekrar eden üniversite adı.")
        names.add(university.name)
        if university.slug in slugs:
            errors.append(f"{label}: tekrar eden önbellek slug değeri ({university.slug}).")
        slugs.add(university.slug)
        if university.openalex_id:
            if not re.fullmatch(r"I\d+", university.openalex_id):
                errors.append(f"{label}: OpenAlex ID 'I' ile başlayan sayısal biçimde olmalı.")
            elif university.openalex_id in openalex_ids:
                errors.append(f"{label}: tekrar eden OpenAlex kurum ID'si ({university.openalex_id}).")
            openalex_ids.add(university.openalex_id)
        if university.dynamic and not university.dept_url:
            errors.append(f"{label}: dynamic=True ancak dept_url boş.")
        unknown_selectors = set(university.selectors) - {"card", "name", "title", "fields"}
        if unknown_selectors:
            errors.append(f"{label}: bilinmeyen CSS seçici anahtarları: {', '.join(sorted(unknown_selectors))}.")
        if university.dept_url:
            parsed = urlparse(university.dept_url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors.append(f"{label}: dept_url geçerli bir HTTP(S) URL değil.")
            if not university.selectors.get("card") or not university.selectors.get("name"):
                errors.append(f"{label}: dept_url tanımlıysa 'card' ve 'name' seçicileri zorunlu.")
        elif university.selectors:
            errors.append(f"{label}: selectors tanımlı ancak dept_url boş.")
    return errors


def get_universities() -> list[University]:
    return list(UNIVERSITIES)
