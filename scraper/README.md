# Veri Katmanı – 1. Üye

## Kurulum

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

OpenAlex API anahtarı ve e-posta isteğe bağlıdır:

```bash
export OPENALEX_API_KEY="API_ANAHTARINIZ"
export OPENALEX_MAILTO="okul-mailiniz@ornek.edu.tr"
```

## Komutlar

```bash
python -m scraper.pipeline --check-config
python -m scraper.pipeline --verify-openalex
python -m scraper.pipeline --limit-universities 2 --max-per-uni 10 -v
python -m scraper.pipeline
python -m scraper.pipeline --topic-level subfield --min-works 3
python -m scraper.pipeline --use-crawler
python -m scraper.pipeline --refresh
python -m unittest discover -v
```

## OpenAlex davranışı

- 32 kurumun OpenAlex institution ID’si sabitlenmiştir; kalan 8 kurum `country_code:TR` filtresiyle ad üzerinden çözülür. Ad eşleşmesi güvenilir değilse kurum atlanır. `--verify-openalex` tüm 40 eşleşmeyi canlı denetler ve `data/openalex_institution_audit.json` üretir.
- Yazarlar `last_known_institutions.id` ve minimum yayın sayısı filtresiyle alınır.
- Yalnızca Computer Science alanına bağlı OpenAlex topic kayıtları tutulur.
- Yazarın OpenAlex ID'si ham önbellekte korunur.
- Sayfalama 100 kayıt/sayfa ve temel API'nin 10.000 sonuç sınırı içinde yürür.
- 429/5xx ve ağ hatalarında tekrar deneme; kalıcı 4xx hatalarında tekrar denemeden hata üretme uygulanır.
- Önbellek şeması, kurum ID'si ve `max_authors`, `max_fields`, `min_works`, `topic_level` sorgu ayarlarıyla doğrulanır. Parametre değişirse eski önbellek kullanılmaz.

## Resmî bölüm crawler'ı

- Statik sayfalar `requests` + BeautifulSoup ile, JavaScript sayfaları isteğe bağlı Selenium ile işlenir.
- Her kurum için `dept_url`, `card` ve `name` seçicileri gerekir; `title` ve `fields` seçicileri isteğe bağlıdır.
- `robots.txt` okunur ve varsa `Crawl-delay` kuralı uygulanır. 404 boş kural olarak değerlendirilir; diğer HTTP/ağ hatalarında tarama yapılmaz.
- Selenium modunda görsellerin indirilmesi devre dışıdır. Kayıt şemasına e-posta, telefon veya fotoğraf alanı eklenmez.
- Bu sürümde yalnızca ODTÜ sayfası yapılandırılmıştır. Kalan 39 üniversitenin resmî sayfa URL'leri ve CSS seçicileri ayrıca doğrulanmalıdır.

## Çıktı sözleşmesi

`academics.json` ve `academics.csv` şu alanları taşır:

`id`, `name`, `title`, `university`, `department`, `fields`

Kaynak türleri ve OpenAlex yazar kimlikleri `record_provenance.json` yan dosyasında tutulur; böylece ikinci üyenin `Academic` constructor sözleşmesi değiştirilmez.

`department` zorunludur. OpenAlex'ten unvan gelmeyebileceği için `title` boş olabilir. `fields` en az bir normalize edilmiş araştırma alanı içermelidir.


## Ek araçlar (ağ erişimi olmadan da test edilebilir)

| Araç | Komut | Amaç |
|---|---|---|
| Seçici bulucu | `python -m scraper.selector_finder --file kadro.html` | Kadro sayfasından CSS seçici önerir, `University(...)` satırı üretir |
| Elle içe aktarma | `python -m scraper.pipeline --import-csv dosya.csv` | Unvan/alan ekler, OpenAlex'te olmayan kişiyi ekler |
| CSV şablonu | `python -m scraper.pipeline --write-import-template` | Doldurulacak şablon |
| Crawler denetimi | `python -m scraper.pipeline --check-crawler` | Yapılandırılan crawler'ları canlı dener (internet gerekir) |
| Rapor özeti | `python -m scraper.report_stats` | Üniversite listesi ve istatistikler |

İnternetli makinede izlenecek adımlar: `scraper/ONLINE_RUNBOOK.md`.
