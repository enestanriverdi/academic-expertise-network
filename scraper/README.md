# Veri Katmanı (1. Üye) – Kullanım

```bash
pip install -r requirements.txt
export OPENALEX_MAILTO="okul-mailiniz@ornek.edu.tr"   # opsiyonel, OpenAlex "polite pool"

python -m scraper.pipeline --limit-universities 2      # önce küçük deneme
python -m scraper.pipeline                              # tüm 40 üniversite
python -m scraper.pipeline --topic-level subfield       # daha genel alan etiketleri (graf daha bağlantılı olur)
python -m scraper.pipeline --use-crawler                # dept_url tanımlı üniversitelerde web sayfası da
python -m unittest tests/test_loader.py                 # testler
```

Üretilenler: `data/academics.json`, `data/academics.csv`, `data/validation_report.txt`, `data/cleaning_stats.json` (rapor istatistikleri).
`data/raw/` altındaki önbellek git'e girmez; `--refresh` ile yeniden çekilir.

`data/sample_academics.json` **kurgusal** test verisidir (30 uydurma kişi) – raporda gerçek veri gibi sunulmamalıdır.

## Akış
OpenAlex (+ crawler) → `normalizer.py` → `privacy.py` (beyaz liste) → tekilleştirme → JSON/CSV → `data_loader.py` ile doğrulama.
