# Arayüz denemesi (D5)

Tarih: 2026-12-13. Yöntem: gerçek tarayıcı (Edge, başsız, DevTools protokolü) ile `scripts/arayuz_denemesi/ui_test.mjs`; sunucu `scripts/arayuz_denemesi/sunucu.py` (geçici veritabanı).

**Önemli sınırlama:** Ollama kurulu olmadığından gerçek model ile sohbet DENENEMEDİ. İki sunucu kullanıldı:

- Port 8765: model kapalı (gerçek durum) → 503 / 401 / giriş / mobil düzen denemeleri (A kontrolleri).
- Port 8766: **senaryolu SAHTE model** (önceden yazılmış yanıtlar) ile; arayüzün taslak kartı, onay, rozet ve İK akışı gerçek HRIS API'si, gerçek veritabanı ve gerçek (gömmesiz, anahtar kelime) politika indeksi üzerinden sınandı (B kontrolleri). Buradaki 'cevap metinleri' modelin değil senaryonun çıktısıdır; modelin kalitesi hakkında hiçbir sonuç içermez.

## Akış (uçtan uca)

1. Elif: giriş → bakiye paneli (Yıllık 14 hak / 6 kullanılan / 8 kalan) → 'Kaç gün iznim kaldı?' (araç etiketi) → 'Gelecek pazartesiden itibaren 2 gün…' → taslak kartı (14.12.2026–15.12.2026, 2 iş günü) → **Onayla** → durum *beklemede*; bakiye paneli 'Onay bekleyen: 2'.
2. Ayşe (İK): Bekleyen izin talepleri → Elif Şahin'in talebi → **Onayla** → listeden kalktı; denetim kaydında `izin_talebi_gonderildi` ve `izin_karari`.
3. Mert (yönetici): yalnız 'Asistan' ve 'Bekleyen izin talepleri' sekmeleri.

## Kontrol sonuçları

| Kontrol | Sonuç | Not |
|---|---|---|
| A1 giriş ekranı + üst bant | GEÇTİ |  |
| A2 hatalı şifre → hata mesajı | GEÇTİ |  |
| A3 çalışan girişi → asistan + bakiye paneli | GEÇTİ | İzin bakiyem (2026)Mazeret izni3 gün hak3 gün kaldıKullanılan: 0 · Onay bekleyen: 0Yıllık izin14 gün hak8 gün kaldıKullanılan: 6 · Onay bekl |
| A3b üst bant giriş sonrası da var | GEÇTİ |  |
| A3c çalışanda sekme çubuğu yok | GEÇTİ |  |
| A4 Enter ile gönderim + 'yazıyor' veya cevap | GEÇTİ |  |
| A5 model kapalı → anlaşılır 503 mesajı | GEÇTİ | Yapay zekâ modeli şu anda kapalı veya yanıt vermiyor. Lütfen birkaç dakika sonra tekrar deneyin; acil konularda İK ekibiyle doğrudan iletişi |
| A6 401 → girişe dönüş + mesaj | GEÇTİ |  |
| A7 mobil: tek sütun | GEÇTİ | sütun=1 |
| A7b mobil: yatay taşma yok | GEÇTİ | 390/390 |
| B1 bakiye sorusu → cevap + araç etiketi | GEÇTİ |  |
| B2 taslak talep özet kartı + Onayla/Vazgeç | GEÇTİ | Yıllık izin / 14.12.2026 – 15.12.2026 / 2 / UI denemesi |
| B3 Onayla → talep gönderildi (beklemede) | GEÇTİ | ✓ Talebiniz gönderildi (durum: beklemede). İK/yönetici kararı beklenecek. |
| B3b bakiye paneli onay bekleyen günü gösterir | GEÇTİ | Kullanılan: 0 · Onay bekleyen: 0 / Kullanılan: 6 · Onay bekleyen: 2 |
| B4 politika cevabı + kaynak rozeti | GEÇTİ | 📄 IK-POL-01 Madde 3 / 📄 IK-POL-01 Madde 12 / 📄 IK-POL-01 Madde 10 / 📄 IK-POL-01 Madde 1 |
| B5 HTML girdisi metin olarak gösterilir (XSS yok) | GEÇTİ |  |
| B6 İK sekmeleri | GEÇTİ | Asistan / Bekleyen izin talepleri / İK'ya yönlendirilen sorular / Denetim kaydı / Aday görüşmeleri |
| B7 bekleyen talep kartı (Elif Şahin) | GEÇTİ | Elif Şahin (1003)Yıllık izin · 14.12.2026 – 15.12.2026 · 2 iş günüAçıklama: UI denemesiOnaylaReddet |
| B8 İK onayı → talep listeden kalkar | GEÇTİ |  |
| B9 denetim kaydında talep gönderimi ve İK kararı | GEÇTİ |  |
| B10 yönlendirmeler sekmesi yüklenir | GEÇTİ |  |
| B11 aday sekmesi açılır | GEÇTİ |  |
| B12 yönetici: yalnız Asistan + Bekleyen talepler | GEÇTİ | Asistan / Bekleyen izin talepleri |
| Konsolda JS hatası yok | GEÇTİ |  |

Toplam: 24 kontrol, 24 geçti.

## Bulunan ve düzeltilen hata

İlk çalıştırmada A3 ve B3b kaldı: bakiye kartları dizi olarak DOM'a verildiğinden panelde `[object HTMLDivElement]` yazıyordu. `app/static/app.js` içinde diziler yayılarak (`...`) düzeltildi, deneme yeniden çalıştırıldı (yukarıdaki sonuçlar düzeltme sonrasıdır). Ayrıca mobilde bakiye panelinin sohbetin üstünü kaplaması üzerine sıra değiştirildi (sohbet önce).

## Bilinen sınırlar

- 'Vazgeç' yalnızca arayüzde taslağı kapatır; HRIS'te `taslak` durumunda kalır (bakiyeden düşülmez, çakışma sayılmaz).
- Gerçek model ile 503 dışındaki sohbet davranışı, cevap süreleri ve 'yazıyor…' göstergesinin süresi ölçülemedi.
- Yönetici rolü tüm bekleyen talepleri görür/karara bağlar (kendi ekibiyle sınırlama yok) – prototip kapsamı dışında bırakıldı.

Ekran görüntüleri: `olcumler/ekranlar/`.
