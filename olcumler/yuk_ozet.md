# Yük testi özeti (P5/F3)

Üretim zamanı: 2026-12-14 04:53. Ham veri: `olcumler/yuk_sonuclari.csv`. Yöntem: 1, 3 ve 5 eşzamanlı kullanıcı; her kullanıcı kendi oturumunda 5 soru sorar; her seviye 1 tekrar. Süre = /sohbet isteği başından yanıt sonuna (sn; yalnız başarılı istekler). İstek/sn = seviye toplamı istek / duvar süresi (birden çok tekrar varsa ortalama ± std).

| Eşzamanlı kullanıcı | İstek | Ort. süre (s) | Medyan (s) | p95 (s) | Hata oranı | İstek/sn (ort ± std) | GPU ort./maks W | Maks VRAM (MiB) |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 112.41 | 123.66 | 126.95 | 0/5 (0.0%) | 0.009 | 21.2 / 72.3 | 2325 |
| 3 | 15 | 193.14 | 206.40 | 239.70 | 10/15 (66.7%) | 0.012 | 21.5 / 79.2 | 2325 |
| 5 | 25 | 277.40 | 326.20 | 347.41 | 18/25 (72.0%) | 0.019 | 21.7 / 67.0 | 2325 |

Not: Yerel model tek GPU'da çalıştığından eşzamanlı istekler büyük olasılıkla sıraya girer; süre artışı bunun göstergesidir. Hata = HTTP 200 dışı yanıt veya bağlantı hatası (durum 0).
