# Akademik Uzmanlık Ağı (Academic Expertise Network)

Bursa Teknik Üniversitesi Bilgisayar Mühendisliği Python Programlama dönem projesi.

Bu depo; akademisyenlerin kamuya açık çalışma alanlarını OpenAlex ve yapılandırılmış resmî bölüm sayfalarından toplamayı, veriyi normalize edip JSON/CSV olarak kaydetmeyi ve analiz arayüzüne aktarmayı amaçlar.

## Kurulum

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

OpenAlex temel sayfalama ile küçük/orta ölçekli sorgular API anahtarı olmadan çalışabilir. İsteğe bağlı olarak `OPENALEX_API_KEY` ve `OPENALEX_MAILTO` ortam değişkenleri tanımlanabilir. Ayrıntılar için `scraper/README.md` dosyasına bakın.

## Veri toplama

```bash
python -m scraper.pipeline --limit-universities 2 --max-per-uni 10 -v
python -m scraper.pipeline
```

Üretilen ana dosyalar:

- `data/academics.json`
- `data/academics.csv`
- `data/validation_report.txt`
- `data/cleaning_stats.json`

Ham API önbelleği `data/raw/` altında tutulur ve Git'e eklenmez.

## Uygulamayı çalıştırma

```bash
python main.py
```

Web arayüzü iki parçadan oluşur: FastAPI backend ve Next.js frontend. İki ayrı terminalde çalıştırılır.

Backend (proje kök dizininde, sanal ortam aktifken):

```bash
uvicorn api.server:app --reload --port 8000
```

Frontend (Node.js gerekir):

```bash
cd frontend
npm install
npm run dev
```

Arayüz `http://localhost:3000` adresinde açılır, veriyi `http://localhost:8000` adresindeki API'den alır.

| Sayfa | İçerik |
|---|---|
| `/` | Genel arama, topluluk haritası, en çok çalışılan alanlar |
| `/ag` | Bir üniversitenin etkileşimli benzerlik ağı |
| `/topluluklar` | Louvain toplulukları ve bağlantılı bileşenler |
| `/akademisyenler` | Akademisyen dizini, filtreler, CSV indirme |
| `/akademisyen?id=...` | Profil ve benzer akademisyenler |
| `/alanlar` | Alanlar, o alanda çalışanlar, nadir alanlar |
| `/universiteler` | Öne çıkan alanlar, benzer üniversiteler, olası iş birlikleri |
| `/danisman` | İlgi alanlarına göre danışman önerisi |
| `/yol` | İki akademisyen arasındaki en kısa yol (BFS) |
| `/performans` | O(N²) ve inverted index karşılaştırması |

Ortak renk ve bileşenler `frontend/app/globals.css` ile `frontend/components/` içindedir.

## API endpoint'leri

Tüm endpoint'ler `GET` isteğidir ve `api/server.py` içindedir.

| Endpoint | Açıklama |
|---|---|
| `/api/health` | Sunucu durumu |
| `/api/overview` | Genel özet: sayılar, üniversite/alan listeleri, akademisyenler |
| `/api/queries/basic?mode=field&value=...` | Alana, akademisyen id'sine veya üniversiteye göre arama (`mode`: `field`, `academic`, `university`) |
| `/api/queries/shortest-path?start_id=...&end_id=...` | İki akademisyen arasındaki en kısa yol |
| `/api/queries/centrality?top_n=10` | En yüksek dereceli akademisyenler ve alanlar |
| `/api/queries/components` | Benzerlik grafının bağlı bileşenleri |
| `/api/queries/similar-academics?academic_id=...&top_n=8` | Bir akademisyene en benzer kişiler (Jaccard) |
| `/api/queries/university-top-fields?university=...&top_n=10` | Üniversitenin en çok çalışılan alanları |
| `/api/queries/similar-universities?university=...&top_n=10` | Seçilen üniversiteye alan profili en benzer üniversiteler |
| `/api/queries/collaborations?top_n=15` | Üniversiteler arası ortak alan ilişkileri |
| `/api/queries/rare-fields?max_count=2` | Az sayıda akademisyenin çalıştığı alanlar |
| `/api/queries/recommend-advisors?fields=...&top_n=10` | Verilen alanlara göre danışman önerisi |
| `/api/network?university=ALL&limit=75` | Ağ görselleştirmesi için düğüm/kenar verisi |
| `/api/benchmark?mode=single` | Performans ölçümü (`mode=scaling`: sentetik ölçek testi) |
| `/api/bonus/communities?min_size=3` | Benzerlik grafında Louvain topluluk tespiti (`summary` + `communities` döner) |

## Graf Çekirdeği

`models/graph.py` içindeki `Graph` sınıfı NetworkX kullanmadan yazılmıştır. Komşuluk bilgisi sözlük içinde sözlük (`{u: {v: ağırlık}}`) olarak tutulur. Graf yönsüzdür, ağırlıklar her zaman `float` olur. `builders/graph_factory.py` içindeki `GraphFactory` aynı akademisyen listesinden 4 graf kurar:

| Graf | Düğümler | Kenar kuralı | Ağırlık |
|---|---|---|---|
| Akademisyen-Alan | Akademisyenler + alanlar | Akademisyen, çalıştığı her alana bağlanır | `1.0` |
| Benzerlik | Akademisyenler (ortak alanı olmayanlar dahil) | En az bir ortak alanı olan iki akademisyen | Jaccard benzerliği |
| Alan | Alanlar | Aynı akademisyende birlikte görülen iki alan | Birlikte görülme sayısı |
| Üniversite-Alan | Üniversiteler + alanlar | Üniversitede o alanda çalışan en az bir akademisyen varsa | O alandaki akademisyen sayısı |

Gerçek veri (`data/academics.json`, 2374 akademisyen) ile boyutlar:

| Graf | Düğüm | Kenar |
|---|---|---|
| Akademisyen-Alan | 2591 | 5242 |
| Benzerlik | 2374 | 165865 |
| Alan | 217 | 2168 |
| Üniversite-Alan | 257 | 2654 |

Bu tablo şu komutla yeniden üretilebilir:

```bash
python -m builders.graph_factory
```

Örnek kullanım (proje kök dizininden):

```python
from models.data_loader import load_academics
from builders.graph_factory import GraphFactory
from analytics import core_queries

akademisyenler = load_academics("data/academics.json")
graflar = GraphFactory(akademisyenler).build_all()
print(graflar["similarity"])  # Graph(name='Akademisyen Benzerlik', nodes=..., edges=...)

ilk_id = akademisyenler[0].id
print(core_queries.top_similar_academics(graflar["similarity"], ilk_id, top_n=3))
print(core_queries.component_summary(graflar["similarity"]))
```

Graf çekirdeği testleri `tests/test_graph.py`, `tests/test_graph_factory.py` ve `tests/test_core_queries.py`, API testleri `tests/test_api.py` içindedir. Çalıştırma komutları aşağıdaki "Testler" bölümündedir.

## Testler

```bash
python -m compileall -q scraper models tests
python -m unittest discover -s tests -v
```

## Ekip sorumlulukları ve entegrasyon

- 1. üye (Mehmet Özay - 22360859062): `scraper/`, `models/data_loader.py`, veri dosyaları ve veri katmanı testleri.
- 2. üye (Özgür Özcan - 23360859040): `models/academic.py`, `models/graph.py`, `builders/graph_factory.py`, `analytics/core_queries.py` (Sorgu 1-5) ve `analytics/bonus_analytics.py` (alan hiyerarşisi, topluluk tespiti).
- 3. üye (Enes Tanrıverdi - 24360859046): `analytics/advanced_queries.py`, `analytics/benchmark.py`, `analytics/visualizer.py`, `ui/`, `main.py`.

`main.py` grafları 2. üyenin `GraphFactory` sınıfıyla kurar. İçindeki `_DefaultGraph` yalnızca `builders/graph_factory.py` bulunamazsa kullanılan eski bir yedektir.

**Önemli:** `data/sample_academics.json` kurgusal test verisidir; gerçek akademisyen verisi değildir. Ayrıca üniversite resmî kadro sayfalarının URL ve CSS seçicileri henüz yapılandırılmadığı için `--use-crawler` seçeneği şu an gerçek web kazıması yapmaz. Bu sınırlamalar `CODE_REVIEW_AND_CHANGES.md` içinde açıklanmıştır.
