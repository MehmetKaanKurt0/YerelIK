# Güvenlik düzeltmeleri (GENEL_RAPOR §4)

Tarih: 2026-12-13. Her açık için önce açığı gösteren test yazılıp çalıştırıldı (başarısız), sonra düzeltme yapıldı ve
test geçti. "Önce" çıktıları ham pytest çıktısıdır (`guvenlik_once_<no>.txt`; yalnız oturum belirteçleri gizlendi).
Testler: `tests/test_guvenlik.py`.

| # | Bulgu | Test | Önce | Düzeltme | Sonra |
|---|---|---|---|---|---|
| 1 | Yönetici/İK kendi izin talebini onaylayabiliyordu (200) | kendi talebine karar → 403; başka İK/yönetici karar verebilir | 2 kaldı, 2 geçti | HRIS karar ucunda talep sahibi ≠ karar veren | geçti |
| 2 | Yönetici ekibi dışındaki talepleri görüp reddedebiliyordu | liste ve karar `yonetici_id` kapsamında; İK tümünü görür; kapsam parametresiz liste reddedilir | 3 kaldı | Kapsam kuralı HRIS'te; liste ucunda `goren_sicil` zorunlu | geçti |
| 3 | Parola deneme sınırı yoktu | 5 hata → 429; IP sınırı; 5 dk sonra açılır; eşzamanlı istekler sınırı aşamaz | 4 kaldı, 1 geçti | `app/giris_siniri.py` (hesap 5, IP 20, 5 dk); kilit denetim kaydında (IP'nin son bloğu gizli) | geçti |
| 4 | Varsayılan sırlarla sessizce açılıyordu | uygulama ayrı süreçte açılır: üretimde zayıf sır → açılmaz; güçlü sır → açılır; geliştirmede uyarı | 5 kaldı, 1 geçti | `YERELIK_ORTAM` + açılışta sır denetimi; README'de anahtar üretme komutu | geçti |
| 5 | `/ik/denetim?limit=-1` sınırsız kayıt döndürüyordu | limit −1, 0, 3, 500, 10000 | 2 kaldı, 3 geçti | `max(1, min(limit, 500))` | geçti |
| 9 | Güvenlik başlıkları yoktu | başlıklar her yanıtta; arayüzde satır içi stil/betik yok | 8 kaldı | CSP `default-src 'self'`, X-Frame-Options, nosniff, no-referrer; `style:` nitelikleri CSS sınıflarına | geçti; tarayıcıda 42/42 kontrol (CSP ihlali yok, ihlal denetleyicisi ayrıca doğrulandı) |

## Düzeltilmeyen bulgular (bilinen sınırlılık / gelecek çalışma)

| # | Sınırlılık | Gelecek çalışma |
|---|---|---|
| 6 | Aday girişi yalnız koddur; hız sınırı süreç içi ve IP bazlıdır | Tek kullanımlık, süreli, imzalı bağlantı; paylaşımlı hız sınırı deposu |
| 7 | Asistan oturum geçmişi bellekte sınırsız büyür | Oturum başına süre ve adet sınırı, kalıcı depo |
| 8 | Yüklenen politika dokümanı içeriği enjeksiyon için taranmadan modele bağlam olur | Yüklemede desen taraması ve ikinci İK onayı |

## Düzeltmelerin sınırları

- Giriş kilidi süreç içidir (yeniden başlatmada sıfırlanır). Hesap bazlı kilit, bir saldırganın başkasının hesabını
  5 dakikalığına kilitlemesine imkân verir. Ters vekil arkasında tüm kullanıcılar aynı IP'den görünür.
- CSP, `/docs` ve `/redoc` sayfalarında uygulanmaz (dış kaynak ve satır içi betik kullanırlar).
- Demo veride tek İK uzmanı vardır ve üst yöneticisi tanımlı değildir; İK uzmanının kendi izin talebi ikinci bir İK
  uzmanı tanımlanana kadar beklemede kalır.
