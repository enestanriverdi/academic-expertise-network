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

Streamlit arayüzü:

```bash
streamlit run ui/streamlit_app.py
```

## Testler

```bash
python -m compileall -q scraper models tests
python -m unittest discover -v
```

## Ekip sorumlulukları ve entegrasyon

- 1. üye (Mehmet Özay - 22360859062): `scraper/`, `models/data_loader.py`, veri dosyaları ve veri katmanı testleri.
- 2. üye (Özgür Özcan - 23360859040): `models/academic.py`, `models/graph.py`, `builders/graph_factory.py` ve temel graf algoritmaları.
- 3. üye (Enes Tanrıverdi - 24360859046): `analytics/advanced_queries.py`, `analytics/benchmark.py`, `analytics/visualizer.py`, `ui/`, `main.py`.

Arşivde 2. üyenin graf çekirdeği henüz bulunmadığından `main.py` içindeki `_DefaultGraph` yalnızca geçici geliştirme yedeğidir. Gerçek entegrasyonda 2. üyenin `GraphFactory` sınıfı kullanılmalıdır.

**Önemli:** `data/sample_academics.json` kurgusal test verisidir; gerçek akademisyen verisi değildir. Ayrıca üniversite resmî kadro sayfalarının URL ve CSS seçicileri henüz yapılandırılmadığı için `--use-crawler` seçeneği şu an gerçek web kazıması yapmaz. Bu sınırlamalar `CODE_REVIEW_AND_CHANGES.md` içinde açıklanmıştır.
