# OpenAlex kurum kimliği kayıt defteri

Bu dosya, `scraper/universities_config.py` içindeki sabit OpenAlex institution ID değerlerinin izlenebilir kaydıdır. Kimlikler OpenAlex'in kurum kayıt sayfalarından kontrol edilmiştir. Bu liste kurumun OpenAlex'te bulunduğunu gösterir; üniversitenin bölüm kadrosunu veya kişilerin güncel istihdam durumunu kanıtlamaz.

**Kontrol tarihi:** 12 Aralık 2026

| Üniversite | OpenAlex institution ID | Kurum kaydı |
|---|---|---|
| Orta Doğu Teknik Üniversitesi | `I201799495` | https://openalex.org/institutions/I201799495 |
| Boğaziçi Üniversitesi | `I4405392` | https://openalex.org/institutions/I4405392 |
| İstanbul Teknik Üniversitesi | `I48912391` | https://openalex.org/institutions/I48912391 |
| Hacettepe Üniversitesi | `I66514158` | https://openalex.org/institutions/I66514158 |
| Ege Üniversitesi | `I41641357` | https://openalex.org/institutions/I41641357 |
| Koç Üniversitesi | `I1351752` | https://openalex.org/institutions/I1351752 |
| Sabancı Üniversitesi | `I134235054` | https://openalex.org/institutions/I134235054 |
| Yıldız Teknik Üniversitesi | `I4101805` | https://openalex.org/institutions/I4101805 |
| Gebze Teknik Üniversitesi | `I109297418` | https://openalex.org/institutions/I109297418 |
| Marmara Üniversitesi | `I74897591` | https://openalex.org/institutions/I74897591 |
| Dokuz Eylül Üniversitesi | `I193615760` | https://openalex.org/institutions/I193615760 |
| Ankara Üniversitesi | `I149218525` | https://openalex.org/institutions/I149218525 |
| Gazi Üniversitesi | `I95634034` | https://openalex.org/institutions/I95634034 |
| Karadeniz Teknik Üniversitesi | `I162720556` | https://openalex.org/institutions/I162720556 |
| Atatürk Üniversitesi | `I64134780` | https://openalex.org/institutions/I64134780 |
| Selçuk Üniversitesi | `I137996928` | https://openalex.org/institutions/I137996928 |
| Erciyes Üniversitesi | `I87673952` | https://openalex.org/institutions/I87673952 |
| Fırat Üniversitesi | `I143396566` | https://openalex.org/institutions/I143396566 |
| Pamukkale Üniversitesi | `I48843708` | https://openalex.org/institutions/I48843708 |
| Sakarya Üniversitesi | `I103703290` | https://openalex.org/institutions/I103703290 |
| Kocaeli Üniversitesi | `I51826884` | https://openalex.org/institutions/I51826884 |
| Akdeniz Üniversitesi | `I197907453` | https://openalex.org/institutions/I197907453 |
| Çukurova Üniversitesi | `I55931168` | https://openalex.org/institutions/I55931168 |
| Eskişehir Osmangazi Üniversitesi | `I51209816` | https://openalex.org/institutions/I51209816 |
| Anadolu Üniversitesi | `I133743585` | https://openalex.org/institutions/I133743585 |
| Uludağ Üniversitesi | `I131835042` | https://openalex.org/institutions/I131835042 |
| Özyeğin Üniversitesi | `I44925452` | https://openalex.org/institutions/I44925452 |
| Çankaya Üniversitesi | `I106245021` | https://openalex.org/institutions/I106245021 |
| İstanbul Üniversitesi-Cerrahpaşa | `I4210112471` | https://openalex.org/institutions/I4210112471 |
| Trakya Üniversitesi | `I12387023` | https://openalex.org/institutions/I12387023 |
| Abdullah Gül Üniversitesi | `I95293974` | https://openalex.org/institutions/I95293974 |
| Düzce Üniversitesi | `I54001450` | https://openalex.org/institutions/I54001450 |

## Henüz sabit kimliği bulunmayan kurumlar

Aşağıdaki 8 kurumda `openalex_id` bilerek boş bırakılmıştır. Pipeline, çalıştırma sırasında `openalex_name` üzerinden OpenAlex araması yapar. `--verify-openalex` komutu bu kurumların çözümlenip çözümlenmediğini raporlar.

- Bursa Teknik Üniversitesi
- Bilkent Üniversitesi
- İzmir Yüksek Teknoloji Enstitüsü
- Eskişehir Teknik Üniversitesi
- TOBB Ekonomi ve Teknoloji Üniversitesi
- Başkent Üniversitesi
- Atılım Üniversitesi
- Ankara Yıldırım Beyazıt Üniversitesi

OpenAlex arama sonucu kesin ve güvenilir eşleşme vermiyorsa kurum atlanmalıdır; ID tahmini yapılmamalıdır.
