"""
Alan (anahtar kelime) normalizasyonu (1. Üye).

"ML", "machine learning", "Makine Öğrenmesi" -> "Machine Learning"
Aynı kavramın farklı yazımlarını tek standart etikete indirger.
"""

from __future__ import annotations

import re
import unicodedata

# anahtar (sadeleştirilmiş küçük harf) -> standart etiket
ALIASES: dict[str, str] = {
    # Yapay zekâ
    "ai": "Artificial Intelligence", "artificial intelligence": "Artificial Intelligence",
    "yapay zeka": "Artificial Intelligence",
    "ml": "Machine Learning", "machine learning": "Machine Learning",
    "makine ogrenmesi": "Machine Learning", "makine ogrenimi": "Machine Learning",
    "machine learning algorithms": "Machine Learning",
    "dl": "Deep Learning", "deep learning": "Deep Learning", "derin ogrenme": "Deep Learning",
    "deep neural networks": "Deep Learning", "neural networks": "Neural Networks",
    "yapay sinir aglari": "Neural Networks", "artificial neural networks": "Neural Networks",
    "nlp": "Natural Language Processing", "natural language processing": "Natural Language Processing",
    "dogal dil isleme": "Natural Language Processing", "text mining": "Text Mining",
    "cv": "Computer Vision", "computer vision": "Computer Vision", "bilgisayarli goru": "Computer Vision",
    "bilgisayarla goru": "Computer Vision", "image processing": "Image Processing",
    "goruntu isleme": "Image Processing", "digital image processing": "Image Processing",
    "reinforcement learning": "Reinforcement Learning", "pekistirmeli ogrenme": "Reinforcement Learning",
    "data mining": "Data Mining", "veri madenciligi": "Data Mining",
    "big data": "Big Data", "buyuk veri": "Big Data",
    "data science": "Data Science", "veri bilimi": "Data Science",
    "recommender systems": "Recommender Systems", "recommendation systems": "Recommender Systems",
    "oneri sistemleri": "Recommender Systems",
    "information retrieval": "Information Retrieval", "bilgi erisimi": "Information Retrieval",
    "speech recognition": "Speech Recognition", "konusma tanima": "Speech Recognition",
    "fuzzy logic": "Fuzzy Logic", "bulanik mantik": "Fuzzy Logic",
    "evolutionary computation": "Evolutionary Computation", "genetic algorithms": "Evolutionary Computation",
    "genetik algoritmalar": "Evolutionary Computation", "metaheuristics": "Metaheuristics",
    "optimization": "Optimization", "optimizasyon": "Optimization", "eniyileme": "Optimization",
    # Sistem / ağ / güvenlik
    "robotics": "Robotics", "robotik": "Robotics",
    "iot": "Internet of Things", "internet of things": "Internet of Things", "nesnelerin interneti": "Internet of Things",
    "cyber security": "Cybersecurity", "cybersecurity": "Cybersecurity", "siber guvenlik": "Cybersecurity",
    "information security": "Cybersecurity", "bilgi guvenligi": "Cybersecurity", "network security": "Network Security",
    "ag guvenligi": "Network Security", "cryptography": "Cryptography", "kriptografi": "Cryptography",
    "computer networks": "Computer Networks", "bilgisayar aglari": "Computer Networks", "networking": "Computer Networks",
    "wireless sensor networks": "Wireless Sensor Networks", "wsn": "Wireless Sensor Networks",
    "kablosuz algilayici aglar": "Wireless Sensor Networks",
    "distributed systems": "Distributed Systems", "dagitik sistemler": "Distributed Systems",
    "cloud computing": "Cloud Computing", "bulut bilisim": "Cloud Computing",
    "parallel computing": "Parallel Computing", "paralel hesaplama": "Parallel Computing",
    "high performance computing": "High Performance Computing", "hpc": "High Performance Computing",
    "operating systems": "Operating Systems", "isletim sistemleri": "Operating Systems",
    "embedded systems": "Embedded Systems", "gomulu sistemler": "Embedded Systems",
    "computer architecture": "Computer Architecture", "bilgisayar mimarisi": "Computer Architecture",
    "blockchain": "Blockchain", "blokzincir": "Blockchain",
    # Yazılım / veri
    "software engineering": "Software Engineering", "yazilim muhendisligi": "Software Engineering",
    "databases": "Databases", "database systems": "Databases", "veritabani": "Databases",
    "veri tabani sistemleri": "Databases", "programming languages": "Programming Languages",
    "programlama dilleri": "Programming Languages", "formal methods": "Formal Methods",
    "hci": "Human-Computer Interaction", "human computer interaction": "Human-Computer Interaction",
    "human-computer interaction": "Human-Computer Interaction", "insan bilgisayar etkilesimi": "Human-Computer Interaction",
    "semantic web": "Semantic Web", "anlamsal web": "Semantic Web",
    "bioinformatics": "Bioinformatics", "biyoinformatik": "Bioinformatics",
    "computer graphics": "Computer Graphics", "bilgisayar grafigi": "Computer Graphics",
    "game development": "Game Development", "oyun gelistirme": "Game Development",
    "quantum computing": "Quantum Computing", "kuantum hesaplama": "Quantum Computing",
    "algorithms": "Algorithms", "algoritmalar": "Algorithms", "graph theory": "Graph Theory",
    "cizge kurami": "Graph Theory", "social network analysis": "Social Network Analysis",
    "sosyal ag analizi": "Social Network Analysis", "e-learning": "E-Learning", "e-ogrenme": "E-Learning",
    "medical image analysis": "Medical Image Analysis", "tibbi goruntu isleme": "Medical Image Analysis",
}

# Her akademisyende bulunan / bilgi taşımayan etiketler elenir
GENERIC = {"computer science", "bilgisayar bilimleri", "research", "general", "other", "engineering",
           "science", "technology", "n/a", "none", "unknown",
           # Bilgi taşımayan, her bölümde bulunabilecek geniş OpenAlex etiketleri
           "computer science and engineering", "engineering and information technology",
           "advanced computational techniques and applications",
           "advanced technologies and applied computing"}

# OpenAlex konu adlarındaki bilinen yazım hataları (anahtar -> doğru etiket)
TYPO_FIXES: dict[str, str] = {
    "edcuational technology systems": "Educational Technology Systems",
}

_SMALL_WORDS = {"and", "of", "in", "for", "the", "to", "on", "with", "a", "an", "vs", "via"}
# Serbest metinde (web sayfası, CSV hücresi) virgül de ayraçtır. OpenAlex konu adları
# ("Logic, programming, and type systems") virgül içerdiği için liste girdilerinde
# virgülden BÖLÜNMEZ; aksi halde "And Type Systems" gibi anlamsız etiketler oluşur.
_SPLIT_RE = re.compile(r"[;,|\n]+")
_LIST_SPLIT_RE = re.compile(r"[;|\n]+")
# Tek etikete indirgenmemesi gereken, birden fazla kavram içeren bilinen ifadeler.
# Otomatik "ve/and" bölme yapılmaz; yalnızca açıkça tanımlanan birleşik ifadeler ayrılır.
COMPOSITE_ALIASES: dict[str, tuple[str, ...]] = {
    "yapay zeka ve makine ogrenmesi": (
        "Artificial Intelligence",
        "Machine Learning",
    ),
    "artificial intelligence and machine learning": (
        "Artificial Intelligence",
        "Machine Learning",
    ),
}
MIN_LEN, MAX_LEN = 2, 80


def _key(text: str) -> str:
    """Büyük/küçük harf, aksan, parantez ve noktalama farklarını yok sayan karşılaştırma anahtarı."""
    text = text.replace("İ", "i").replace("ı", "i")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"\(.*?\)", " ", text)           # "Natural Language Processing (NLP)"
    text = re.sub(r"[^a-z0-9+#\- ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _title_case(text: str) -> str:
    """Tutarlı başlık biçimi (Title Case) üretir; kısaltmaları korur.

    "IoT", "ELM", "CNN" gibi kısaltmalar ve iç büyük harfli sözcükler aynen kalır;
    "and/of/in..." gibi bağlaçlar küçük, "-" ve "/" ile ayrılan parçalar büyük başlar:
    "logic, programming, and type systems" -> "Logic, Programming, and Type Systems",
    "Direction-Of-Arrival" -> "Direction-of-Arrival", "Edge/fog" -> "Edge/Fog".
    """
    text = re.sub(r"\s+", " ", text.strip())
    letters = [c for c in text if c.isalpha()]
    all_upper = bool(letters) and all(c.isupper() for c in letters)
    state = {"first": True}

    def fix(match: re.Match) -> str:
        word = match.group(0)
        is_first, state["first"] = state["first"], False
        if any(c.isupper() for c in word[1:]) and not all_upper:   # IoT, ELM, eXtreme
            return word
        if word.isupper() and 2 <= len(word) <= 5 and not all_upper:
            return word
        if word.lower() in _SMALL_WORDS and not is_first:
            return word.lower()
        return word[:1].upper() + word[1:].lower()

    return re.sub(r"[^\W_]+", fix, text)


def normalize_field(raw: str) -> str | None:
    """Tek bir alan etiketini standartlaştırır; anlamsız/genel ise None döner."""
    if not isinstance(raw, str):
        return None
    key = _key(raw)
    if not key or key in GENERIC or not (MIN_LEN <= len(key) <= MAX_LEN):
        return None
    if key in ALIASES:
        return ALIASES[key]
    if key in TYPO_FIXES:
        return TYPO_FIXES[key]
    # Parantez içi kısaltmayı atıp tekrar dene: "Deep Learning (DL)"
    stripped = _key(re.sub(r"\(.*?\)", "", raw))
    if stripped in ALIASES:
        return ALIASES[stripped]
    if stripped in GENERIC:
        return None
    return _title_case(re.sub(r"\(.*?\)", "", raw))


def split_free_text(values) -> list[str]:
    """Web sayfasından gelen serbest metin parçalarını virgül/noktalı virgülle ayırır."""
    parts: list[str] = []
    for value in values or []:
        if isinstance(value, str):
            parts.extend(p.strip() for p in _SPLIT_RE.split(value) if p.strip())
    return parts


def normalize_fields(raw_fields) -> list[str]:
    """
    Ham alan listesini (veya ';' ',' '|' ile ayrılmış metni) normalize eder.
    Tekrarları kaldırır, ilk görülme sırasını korur.
    """
    if raw_fields is None:
        return []
    items: list[str] = []
    if isinstance(raw_fields, str):
        items = [part for part in _SPLIT_RE.split(raw_fields)]
    elif isinstance(raw_fields, (list, tuple, set)):
        iterable = sorted(raw_fields) if isinstance(raw_fields, set) else raw_fields
        for item in iterable:
            items.extend(_LIST_SPLIT_RE.split(item) if isinstance(item, str) else [])
    else:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        parts = COMPOSITE_ALIASES.get(_key(item), (item,))
        for part in parts:
            norm = normalize_field(part)
            if norm and norm not in seen:
                seen.add(norm)
                result.append(norm)
    return result
