# Arayüz denemesi (D5, E4)

Tarih: 2026-12-13. Yöntem: gerçek tarayıcı (Edge, başsız, DevTools protokolü) ile `scripts/arayuz_denemesi/ui_test.mjs`; sunucu `scripts/arayuz_denemesi/sunucu.py` (geçici veritabanı).

**Kapsam:** bu deneme arayüzü sınar, gerçek model kullanmaz (sonuçlar tekrarlanabilir olsun diye). İki sunucu kullanıldı:

- Port 8765: model sunucusu erişilemez (kapalı porta bağlı) → 503 / 401 / giriş / mobil düzen denemeleri (A kontrolleri).
- Port 8766: **senaryolu SAHTE model** (önceden yazılmış yanıtlar). Arayüzün taslak kartı, onay, kaynak rozeti, İK akışı ve aday görüşmesi gerçek HRIS API'si, gerçek veritabanı ve gerçek (gömmesiz, anahtar kelime) politika indeksi üzerinden sınandı (B ve C kontrolleri). Buradaki 'cevap/puan metinleri' modelin değil senaryonun çıktısıdır; model kalitesi hakkında sonuç içermez.

## Akışlar

1. Elif: giriş → bakiye paneli → 'Kaç gün iznim kaldı?' → 'Gelecek pazartesiden itibaren 2 gün…' → taslak kartı → **Onayla** → *beklemede*; bakiye 'Onay bekleyen: 2'.
2. Ayşe (İK): Bekleyen izin talepleri → **Onayla** → denetim kaydında `izin_talebi_gonderildi` + `izin_karari`.
3. Mert (yönetici): yalnız 'Asistan' ve 'Bekleyen izin talepleri' sekmeleri.
4. Aday ADY-001: kodla giriş → bilgilendirme + onay kutusu → kısa cevap → TEK takip sorusu → diğer sorular → tamamlandı (puan gösterilmez).
5. Ayşe (İK): Aday görüşmeleri → detay → kriter kartları (öneri, kanıt, doğrulandı/doğrulanamadı rozeti) → öneriyi kabul; gerekçesiz değiştirme reddedilir; gerekçeli değiştirme kaydedilir.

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
| B1b yıllık bakiye çubuğu 6/14 oranında dolu (CSP altında) | GEÇTİ | 0.429 |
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
| C0 aday giriş formu + üst bant | GEÇTİ |  |
| C1 geçersiz kod → hata (oturum mesajı değil) | GEÇTİ |  |
| C2 aday girişi → bilgilendirme + onay kutusu | GEÇTİ |  |
| C2b onay verilmeden 'başla' kapalı | GEÇTİ |  |
| C3 görüşme başladı: Soru 1 / 5 | GEÇTİ |  |
| C4 kısa cevap → TEK takip sorusu | GEÇTİ |  |
| C5 takip cevabından sonra Soru 2 / 5 (ikinci takip yok) | GEÇTİ |  |
| C6 görüşme tamamlandı ekranı (puan gösterilmez) | GEÇTİ |  |
| C7 İK listesinde aday KODU görünür, ad yok | GEÇTİ | ADY-001Junior Yazılım GeliştiriciTamamlandı13.12.2026 22:24:310/4 İncele |
| C8 detay: özet + 4 kriter kartı | GEÇTİ |  |
| C9 kanıt rozetleri: 1 doğrulandı, 3 bulunamadı | GEÇTİ | 1/3 |
| C9b yapay zekâ önerisi uyarısı | GEÇTİ |  |
| C10 öneriyi kabul → nihai puan yazılır | GEÇTİ |  |
| C11 gerekçesiz değiştirme reddedilir | GEÇTİ |  |
| C12 gerekçeli değiştirme kabul edilir | GEÇTİ |  |
| Konsolda JS hatası yok | GEÇTİ |  |
| CSP ihlali yok | GEÇTİ |  |
| CSP gerçekten uygulanıyor (bilerek üretilen ihlal yakalandı) | GEÇTİ |  |

Toplam: 42 kontrol, 42 geçti.

## Bulunan ve düzeltilen hatalar

- İlk çalıştırmada bakiye kartları dizi olarak DOM'a verildiğinden panelde `[object HTMLDivElement]` yazıyordu; `app/static/app.js` içinde diziler yayılarak düzeltildi.
- Mobilde bakiye paneli sohbetin üstünü kaplıyordu; sıra değiştirildi (sohbet önce).
- Aday giriş formunda geçersiz kodun 'oturum süresi doldu' mesajına yol açmaması için `/aday/giris` 401 yönlendirmesinden muaf tutuldu.

## Güvenlik başlıkları

Arayüz `Content-Security-Policy: default-src 'self'` altında sınanır; satır içi stiller `style.css` sınıflarına taşınmış, dinamik genişlikler CSSOM ile verilmiştir. İhlal denetleyicisinin çalıştığı, bilerek üretilen bir ihlalle doğrulanır.

## Bilinen sınırlar

- 'Vazgeç' yalnızca arayüzde taslağı kapatır; HRIS'te `taslak` durumunda kalır (bakiyeden düşülmez, çakışma sayılmaz).
- Gerçek modelle süreler bu denemenin konusu değildir (bkz. `model_ozet.md`, `yuk_ozet.md`).
- Demo veride tek İK uzmanı vardır; İK uzmanının kendi izin talebi ikinci bir İK uzmanı olmadan karara bağlanamaz.
- Aday girişi yalnızca koddur (parola yok); üretimde tek kullanımlık ve süreli bağlantı önerilir.

Ekran görüntüleri: `olcumler/ekranlar/`.
