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

NOT: dept_url / selectors alanları üniversite sitelerine göre elle doğrulanıp
doldurulmalıdır. Boş bırakılan üniversitelerde yalnızca OpenAlex kullanılır.
"""

from __future__ import annotations

from dataclasses import dataclass, field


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
    University("Orta Doğu Teknik Üniversitesi", "Middle East Technical University"),
    University("Boğaziçi Üniversitesi", "Boğaziçi University"),
    University("İstanbul Teknik Üniversitesi", "Istanbul Technical University"),
    University("Bilkent Üniversitesi", "Bilkent University", "Bilgisayar Mühendisliği"),
    University("Hacettepe Üniversitesi", "Hacettepe University"),
    University("Ege Üniversitesi", "Ege University"),
    University("Koç Üniversitesi", "Koç University"),
    University("Sabancı Üniversitesi", "Sabancı University", "Bilgisayar Bilimi ve Mühendisliği"),
    University("Yıldız Teknik Üniversitesi", "Yıldız Technical University"),
    University("Gebze Teknik Üniversitesi", "Gebze Technical University"),
    University("İzmir Yüksek Teknoloji Enstitüsü", "Izmir Institute of Technology"),
    University("Marmara Üniversitesi", "Marmara University"),
    University("Dokuz Eylül Üniversitesi", "Dokuz Eylül University"),
    University("Ankara Üniversitesi", "Ankara University"),
    University("Gazi Üniversitesi", "Gazi University"),
    University("Karadeniz Teknik Üniversitesi", "Karadeniz Technical University"),
    University("Atatürk Üniversitesi", "Atatürk University"),
    University("Selçuk Üniversitesi", "Selçuk University"),
    University("Erciyes Üniversitesi", "Erciyes University"),
    University("Fırat Üniversitesi", "Fırat University"),
    University("Pamukkale Üniversitesi", "Pamukkale University"),
    University("Sakarya Üniversitesi", "Sakarya University"),
    University("Kocaeli Üniversitesi", "Kocaeli University"),
    University("Akdeniz Üniversitesi", "Akdeniz University"),
    University("Çukurova Üniversitesi", "Çukurova University"),
    University("Eskişehir Teknik Üniversitesi", "Eskişehir Technical University"),
    University("Eskişehir Osmangazi Üniversitesi", "Eskişehir Osmangazi University"),
    University("Anadolu Üniversitesi", "Anadolu University"),
    University("Uludağ Üniversitesi", "Uludağ University"),
    University("TOBB Ekonomi ve Teknoloji Üniversitesi", "TOBB University of Economics and Technology"),
    University("Başkent Üniversitesi", "Başkent University"),
    University("Özyeğin Üniversitesi", "Özyeğin University"),
    University("Atılım Üniversitesi", "Atılım University"),
    University("Çankaya Üniversitesi", "Çankaya University"),
    University("İstanbul Üniversitesi-Cerrahpaşa", "Istanbul University-Cerrahpaşa"),
    University("Trakya Üniversitesi", "Trakya University"),
    University("Abdullah Gül Üniversitesi", "Abdullah Gül University"),
    University("Ankara Yıldırım Beyazıt Üniversitesi", "Ankara Yıldırım Beyazıt University"),
    University("Düzce Üniversitesi", "Düzce University"),
]


def get_universities() -> list[University]:
    return list(UNIVERSITIES)
