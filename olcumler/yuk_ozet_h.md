# Yük testi özeti (P5/F3)

Üretim zamanı: 2026-12-14 20:42. Ham veri: `olcumler/yuk_sonuclari_h.csv`. Yöntem: 1, 3 ve 5 eşzamanlı kullanıcı; her kullanıcı kendi oturumunda 5 soru sorar; her seviye 3 tekrar. Süre = /sohbet isteği başından yanıt sonuna (sn; yalnız başarılı istekler). İstek/sn = seviye toplamı istek / duvar süresi (birden çok tekrar varsa ortalama ± std).

| Eşzamanlı kullanıcı | İstek | Ort. süre (s) | Medyan (s) | p95 (s) | Hata oranı | İstek/sn (ort ± std) | GPU ort./maks W | Maks VRAM (MiB) |
|---|---|---|---|---|---|---|---|---|
| 1 | 15 | 7.04 | 6.06 | 12.73 | 0/15 (0.0%) | 0.143 ± 0.011 | 27.1 / 72.7 | 2341 |
| 3 | 45 | 17.15 | 16.23 | 33.09 | 0/45 (0.0%) | 0.155 ± 0.004 | 29.9 / 77.6 | 2361 |
| 5 | 75 | 28.17 | 27.58 | 47.23 | 0/75 (0.0%) | 0.153 ± 0.008 | 29.0 / 97.4 | 2361 |

Not: Yerel model tek GPU'da çalıştığından eşzamanlı istekler büyük olasılıkla sıraya girer; süre artışı bunun göstergesidir. Hata = HTTP 200 dışı yanıt veya bağlantı hatası (durum 0).
