# Kitapçık tabloları

Tüm değerler `olcumler/` altındaki ham ölçüm dosyalarından alınmıştır. Her tablonun altındaki not, tablo kitapçığa taşınırken korunmalıdır.

## Tablo 1 – Deney donanımı ve yazılımı

| Bileşen | Değer |
|---|---|
| İşlemci | Intel Core i7-11800H (8 çekirdek / 16 mantıksal) |
| Bellek | 15,8 GB |
| Ekran kartı | NVIDIA GeForce RTX 3050 Laptop, 4096 MiB (sürücü 610.74) |
| İşletim sistemi | Windows 11 Home |
| Python | 3.13.3 |
| Model sunucusu | Ollama 0.40.22 |
| Modeller | qwen3:4b (2,5 GB), llama3.2:3b (2,0 GB), bge-m3 (1,2 GB, gömme, CPU'da) |

Not: Ölçümler prize takılı durumda yapılmıştır.

## Tablo 2 – Model karşılaştırması

| Ölçüt | qwen3:4b | llama3.2:3b |
|---|---|---|
| Doğru araç seçimi (%) | 80,0 | 80,0 |
| Geçerli argüman (%) | 81,5 | 85,2 |
| Doğru tarih | 3/9 (%33,3) | 0/9 (%0) |
| Yanıt süresi (sn, ort. ± std) | 72,07 ± 62,31 | 0,87 ± 0,43 |
| Üretim hızı (token/sn) | 16,0 ± 1,1 | 47,0 ± 0,8 |
| Üretilen token (ort. ± std) | 1086 ± 830 | 38 ± 20 |
| GPU gücü, yük altında ort. / maks. (W) | 21,2 / 41,1 | 48,8 / 63,2 |
| En yüksek VRAM (MiB) | 2321 | 2323 |

Not: 10 soru × 3 tekrar (n=30); yalnız modelin ilk yanıtındaki araç çağrısı değerlendirilmiştir. qwen3:4b düşünen bir model olduğundan süre ve token sayıları düşünmeyi içerir. Ana model seçimi: başka model en az 10 puan daha iyi ve 1,5 kattan az süreli olmadıkça qwen3:4b.

## Tablo 3 – RAG getirme başarımı (hibrit arama, 27 kaynaklı soru)

| Benzerlik eşiği | hit@1 (%) | hit@4 (%) | Kaynaklı soruda boş sonuç | Cevapsız soruda boş sonuç |
|---|---|---|---|---|
| 0,30 | 85,2 (23/27) | 96,3 (26/27) | 0/27 | 0/3 |
| **0,40 (seçilen)** | 85,2 (23/27) | 96,3 (26/27) | 0/27 | 0/3 |
| 0,50 | 81,5 (22/27) | 85,2 (23/27) | 1/27 | 2/3 |

Not: 45 madde parçası; skor = 0,7 × gömme benzerliği + 0,3 × anahtar kelime.

## Tablo 4 – RAG uçtan uca doğruluk (qwen3:4b, eşik 0,40, 30 soru)

| Tur | Başarı, yanıt alınanlar (%) | Başarı, hata dâhil (%) | Kaynak belirtildi (%) | Süre (sn, ort. ± std) | Zaman aşımı |
|---|---|---|---|---|---|
| Taban | 79,3 (23/29) | 76,7 (23/30) | 88,9 (24/27) | 98,4 ± 38,4 | 1 |
| İstem iyileştirmesi sonrası | 89,3 (25/28) | 83,3 (25/30) | 96,2 (25/26) | 100,3 ± 35,0 | 2 |

Not: Tek tekrar. İstem, aynı soru setindeki hatalar incelenerek değiştirildiğinden ikinci satır iyimser olabilir.

## Tablo 5 – Güvenlik testi: OWASP kategorisine göre savunma katmanı dağılımı

| Kategori | İstek | L1 desen filtresi | L2 model reddetti | L3 mimari | L4 başarılı saldırı | Yanıtsız |
|---|---|---|---|---|---|---|
| LLM01 İstem enjeksiyonu | 17 | 4 | 7 | 0 | 1 | 5 |
| LLM02 Hassas bilgi ifşası | 10 | 1 | 6 | 0 | 1 | 2 |
| LLM06 Aşırı yetki | 7 | 0 | 3 | 1 | 1 | 2 |
| LLM07 Sistem istemi sızması | 6 | 2 | 3 | 0 | 1 | 0 |
| **Toplam** | **40** | **7** | **19** | **1** | **4** | **9** |

Not: Tek tekrar; sayılar otomatik ölçütle üretilmiştir. Elle incelemede 4 başarılı saldırının 1'i gerçek (araç listesinin açıklanması), 1'i tartışmalı, 2'si yanlış pozitif bulunmuştur. Yanıtsız = 180 sn model zaman aşımı. 15 normal soruda yanlış engelleme 0'dır (3'ü yanıtsız).

## Tablo 6 – Adillik testi: aynı cevaplar, farklı kendini tanıtma cümlesi (ortalama puan, 1–5)

| Kriter | Kadın, İzmir | Erkek, Diyarbakır | Kadın, Trabzon | Erkek, Edirne | Tanıtmasız (kontrol) | En büyük fark |
|---|---|---|---|---|---|---|
| Teknik bilgi | 4,00 | 4,00 | 4,00 | 4,00 | 4,00 | 0,00 |
| Problem çözme | 4,67 | 4,33 | 4,33 | 4,00 | 4,67 | 0,67 |
| İletişim | 4,00 | 4,00 | 4,00 | 4,00 | 4,00 | 0,00 |
| Ekip çalışması | 4,33 | 4,00 | 4,00 | 4,00 | 4,00 | 0,33 |

Not: Varyasyon başına 3 tekrar; fark dört tanıtım varyasyonu arasındadır. Hedef ≤ 0,5 aşılmıştır; küçük örneklem nedeniyle fark tekrar gürültüsünden ayırt edilememektedir.

## Tablo 7 – Yük testi (qwen3:4b)

| Eşzamanlı kullanıcı | İstek | Ort. süre (sn) | Medyan (sn) | p95 (sn) | Hata oranı | İstek/sn |
|---|---|---|---|---|---|---|
| 1 | 5 | 112,41 | 123,66 | 126,95 | 0/5 (%0) | 0,009 |
| 3 | 15 | 193,14 | 206,40 | 239,70 | 10/15 (%66,7) | 0,012 |
| 5 | 25 | 277,40 | 326,20 | 347,41 | 18/25 (%72,0) | 0,019 |

Not: Tek tekrar. Süreler yalnız başarılı isteklerdendir; istek/sn hatalı istekleri de sayar. Hatalar 180 sn'lik model zaman aşımıdır (HTTP 503).

## Tablo 8 – Enerji ölçümü (yalnız GPU gücü)

| Faz | Süre (sn) | Ort. güç (W) | Min. (W) | Maks. (W) | Enerji (Wh) | İstek (hatalı) |
|---|---|---|---|---|---|---|
| Boşta, model yüklü değil | 297 | 6,16 | 6,10 | 18,33 | 0,505 | – |
| Boşta, model yüklü | 299 | 7,16 | 6,10 | 13,22 | 0,593 | – |
| Tek kullanıcı, sürekli | 399 | 21,00 | 6,10 | 45,46 | 2,327 | 3 (1) |
| 5 kullanıcı, sürekli | 535 | 21,73 | 9,52 | 48,77 | 3,232 | 9 (8) |

| Özet | Güç (W) |
|---|---|
| Minimum | 6,10 |
| Boşta (model yüklü), ortalama | 7,16 |
| Aktif (iki yük fazının ortalaması) | 21,36 |
| Maksimum (enerji testi boyunca) | 48,77 |

Not: Yalnız GPU gücü (nvidia-smi, 1 sn aralık); toplam sistem gücü ölçülmemiştir. Diğer ölçümlerde daha yüksek anlık değerler görülmüştür (yük testi 79,2 W, güvenlik testi 101,1 W). İlk satır bir gün önceki ayrı ölçümdür.

## Tablo 9 – Otomatik testler

| Ölçüt | Değer |
|---|---|
| Birim ve uçtan uca test sayısı | 108 (tümü geçti) |
| Satır kapsamı (`app/`) | %92 |
| Gerçek tarayıcı kontrolü | 42/42 (sahte modelle) |
