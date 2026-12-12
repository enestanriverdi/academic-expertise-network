# 1. Üye: İnternetli Makinede Yapılacaklar (Runbook)

Bu adımlar ağ erişimi gerektirir (kendi bilgisayarınız veya Google Colab). Her adım bağımsızdır;
hangisini tamamlarsanız raporda ona dayanarak "tamamlandı" diyebilirsiniz.

## 0. Hazırlık

```bash
git clone <repo> && cd <repo> && git checkout dev      # veya kendi dalınız
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Colab'da: hücrede `!git clone ...`, `%cd repo`, `!pip install -r requirements.txt`.
İsteğe bağlı: `export OPENALEX_MAILTO=siz@ornek.com` (nazik havuz, daha hızlı yanıt).

## 1. OpenAlex kurum eşleşmesini doğrula (canlı denetim)

```bash
python -m scraper.pipeline --verify-openalex
```

Çıktı: `data/openalex_institution_audit.json`. `failures: 0` hedeflenir. Başarısız kurum varsa
`scraper/universities_config.py` içinde `openalex_id=` değerini düzeltin. Dosyayı repoya ekleyin.

## 2. Unvan ve alan bilgisini ekle (iki yol, birlikte de kullanılabilir)

### 2a. Seçici bulma yardımcısı + crawler (otomatik)

1. Bölümün akademik kadro sayfasını açın. Sayfayı "Farklı Kaydet -> Yalnızca HTML" ile kaydedin
   ya da doğrudan adresi verin:

   ```bash
   python -m scraper.selector_finder --file kadro.html --uni "Gazi Üniversitesi"
   python -m scraper.selector_finder --url https://.../kadro --uni "Gazi Üniversitesi"
   python -m scraper.selector_finder --url https://.../kadro --dynamic --uni "..."   # JS ile yüklenen sayfa
   ```

2. Çıktıdaki örnek kişileri gözle doğrulayın (ad, unvan doğru mu? e-posta var mı?). Aday doğruysa
   yazdırılan `University(...)` bloğunu `scraper/universities_config.py` içindeki ilgili satırın
   yerine koyun; `<OpenAlex adı>` yerine mevcut satırdaki `openalex_name` ve `openalex_id` değerlerini
   koruyun. Örnek (ODTÜ girişi şablondur).
3. Canlı deneyin:

   ```bash
   python -m scraper.pipeline --check-crawler        # data/crawler_audit.json
   ```

   Hedef: her yapılandırılmış üniversitede `people > 0`, unvan oranı yüksek.
4. Veriyi yeniden üretin (OpenAlex önbelleği korunur, ağ yalnızca crawler için kullanılır):

   ```bash
   python -m scraper.pipeline --use-crawler
   ```

Bir "hibrit" kanıtı için 3-5 üniversite yeterlidir: en az bir statik (BeautifulSoup) ve mümkünse
bir dinamik (Selenium, `dynamic=True`, Chrome gerekir) sayfa.
`robots.txt` yasaklıyorsa o sitede crawler çalışmaz; 2b'yi kullanın.

### 2b. Elle (yarı otomatik) CSV içe aktarma

```bash
python -m scraper.pipeline --write-import-template          # data/manual_import_template.csv
```

Sütunlar: `university, name, title, fields`. Takım arkadaşları kadro sayfalarından
ad ve unvanı (varsa alanları) kopyalar. E-posta/telefon/foto sütunu EKLEMEYİN; eklense bile okunmaz.

```bash
python -m scraper.pipeline --import-csv data/manual_import.csv
```

- Ad, OpenAlex kaydıyla eşleşirse (aksan/büyük harf farkı yok sayılır) unvan o kayda işlenir.
- Eşleşme yoksa ve en az bir alan verilmişse kişi yeni kayıt olur; alan yoksa elenir.
- Sonuç: `data/manual_import_report.txt` (reddedilen satırlar ve nedenleri).
- Kaynak kökeni `data/record_provenance.json` içinde `manual_csv` olarak görünür.
  Raporda bu bölümün elle derlendiğini açıkça belirtin.

NOT: Kayıt ID'leri üniversite/ada göre sıralanarak yeniden atanır; yeni kişi eklenince sonraki
`AC_xxx` numaraları kayabilir. ID'lere dışarıdan sabit referans vermeyin.

## 3. Çıktıları tazele ve doğrula

```bash
python -m scraper.report_stats          # outputs/rapor_1_uye.md
python -m unittest discover             # tüm testler
python main.py                          # uygulama yeni veriyle açılıyor mu?
```

## Neden `title` boş kalabilir?

OpenAlex akademik unvan vermez. YÖK Akademik'in kullanım koşulları otomatik kazımayı kısıtlar ve
projenin gizlilik çizgisi için risklidir; Wikidata'da Türk akademisyenler için unvan çok seyrektir.
Bu yüzden güvenilir kaynaklar yalnızca bölümlerin kendi kadro sayfalarıdır (2a / 2b). Unvanın
boş kalması veri sözleşmesini bozmaz (`title` zorunlu alan değil).
