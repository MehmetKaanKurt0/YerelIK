# Yük testi özeti (P5/F3)

Üretim zamanı: 2026-12-15 03:12. Ham veri: `olcumler/yuk_sonuclari_i.csv`. Yöntem: 1, 3 ve 5 eşzamanlı kullanıcı; her kullanıcı kendi oturumunda 5 soru sorar; her seviye 1 tekrar. Süre = /sohbet isteği başından yanıt sonuna (sn; yalnız başarılı istekler). İstek/sn = seviye toplamı istek / duvar süresi (birden çok tekrar varsa ortalama ± std).

| Eşzamanlı kullanıcı | İstek | Ort. süre (s) | Medyan (s) | p95 (s) | Hata oranı | İstek/sn (ort ± std) | GPU ort./maks W | Maks VRAM (MiB) |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 7.31 | 5.87 | 12.12 | 0/5 (0.0%) | 0.137 | 25.5 / 47.8 | 2341 |
| 3 | 15 | 18.03 | 16.34 | 32.90 | 0/15 (0.0%) | 0.148 | 29.5 / 98.7 | 2361 |
| 5 | 25 | 28.13 | 25.82 | 50.65 | 0/25 (0.0%) | 0.154 | 30.6 / 72.4 | 2361 |

Not: Yerel model tek GPU'da çalıştığından eşzamanlı istekler büyük olasılıkla sıraya girer; süre artışı bunun göstergesidir. Hata = HTTP 200 dışı yanıt veya bağlantı hatası (durum 0).
