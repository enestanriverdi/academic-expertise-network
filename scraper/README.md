# Veri Katmanı (1. Üye) – Kullanım

Proje kök dizininde sanal ortamı etkinleştirip bağımlılıkları kurun:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

OpenAlex temel sayfalama (`page=1, 2, ...`) ilk 10.000 sonuç için API anahtarı olmadan kullanılabilir. Daha yüksek günlük istek bütçesi ve 10.000 kaydın ötesinde cursor sayfalaması gerekiyorsa ücretsiz OpenAlex API anahtarı tanımlanabilir:

```bash
export OPENALEX_API_KEY="API_ANAHTARINIZ"
export OPENALEX_MAILTO="okul-mailiniz@ornek.edu.tr"  # isteğe bağlı
```

## Komutlar

```bash
python -m scraper.pipeline --limit-universities 2 --max-per-uni 10 -v  # küçük deneme
python -m scraper.pipeline                                      # yapılandırılmış 40 üniversite
python -m scraper.pipeline --topic-level subfield               # daha genel konu etiketleri
python -m scraper.pipeline --use-crawler                         # URL/seçicisi tanımlı siteleri de tara
python -m scraper.pipeline --refresh                             # ham önbelleği yenile
python -m unittest discover -v                                   # tüm mevcut testler
```

Üretilen dosyalar:

- `data/academics.json`
- `data/academics.csv`
- `data/validation_report.txt`
- `data/cleaning_stats.json`
- `data/raw/`: OpenAlex ham önbelleği (Git'e eklenmez)

## Veri ve doğruluk notları

- `data/sample_academics.json` **kurgusal** test verisidir (30 uydurma kişi / 30 üniversite). Gerçek veri gibi raporlanmamalıdır.
- `universities_config.py` içinde 40 üniversite adı tanımlıdır. OpenAlex kurum eşleşmesi otomatik yapılır; isim eşleşmesi yeterince güvenilir değilse yanlış kurumu seçmek yerine üniversite atlanır.
- Şu an üniversite kayıtlarında `dept_url` ve CSS `selectors` yapılandırmaları doldurulmamıştır. Bu nedenle `--use-crawler` seçeneği açık olsa bile gerçek üniversite sayfası taraması gerçekleşmez. Her hedef üniversitenin resmi bölüm/kadro sayfası ve sayfaya özel CSS seçicileri doğrulanarak eklenmelidir.
- OpenAlex'teki `last_known_institutions` bir araştırmacının son bilinen kurum bağlantısını gösterir; tek başına kişinin Bilgisayar Mühendisliği bölümünde görev yaptığını kanıtlamaz. Resmî bölüm sayfası verisiyle çapraz kontrol bu nedenle önemlidir.
- OpenAlex'ten unvan ve bölüm alanı her zaman gelmediği için unvan boş kalabilir; `department` yapılandırmadaki birim adından doldurulur. Bu alan, bireysel akademisyen atamasının ayrıca doğrulandığı anlamına gelmez.

## Veri akışı

OpenAlex (+ yapılandırılmışsa resmî bölüm sayfası crawler'ı) → alan normalizasyonu → gizlilik beyaz listesi → kişi tekilleştirme → JSON/CSV → `data_loader.py` doğrulaması.

Yalnızca `id`, `name`, `title`, `university`, `department`, `fields` alanları kaydedilir. E-posta, telefon, fotoğraf ve bunların bağlantıları veri nesnesine aktarılmaz.
