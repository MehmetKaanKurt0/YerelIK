"""ui_test.mjs çıktısındaki JSON'dan olcumler/arayuz_deneme.md üretir. Kullanım: python rapor_yaz.py <ui_sonuc.json>"""
import json
import sys
from datetime import date
from pathlib import Path

r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
satir = ["# Arayüz denemesi (D5, E4)", "",
         f"Tarih: {date.today().isoformat()}. Yöntem: gerçek tarayıcı (Edge, başsız, DevTools protokolü) ile `scripts/arayuz_denemesi/ui_test.mjs`; "
         "sunucu `scripts/arayuz_denemesi/sunucu.py` (geçici veritabanı).", "",
         "**Kapsam:** bu deneme arayüzü sınar, gerçek model kullanmaz (sonuçlar tekrarlanabilir olsun diye). İki sunucu kullanıldı:", "",
         "- Port 8765: model sunucusu erişilemez (kapalı porta bağlı) → 503 / 401 / giriş / mobil düzen denemeleri (A kontrolleri).",
         "- Port 8766: **senaryolu SAHTE model** (önceden yazılmış yanıtlar). Arayüzün taslak kartı, onay, kaynak rozeti, İK akışı ve aday "
         "görüşmesi gerçek HRIS API'si, gerçek veritabanı ve gerçek (gömmesiz, anahtar kelime) politika indeksi üzerinden sınandı "
         "(B ve C kontrolleri). Buradaki 'cevap/puan metinleri' modelin değil senaryonun çıktısıdır; model kalitesi hakkında sonuç içermez.", "",
         "## Akışlar", "",
         "1. Elif: giriş → bakiye paneli → 'Kaç gün iznim kaldı?' → 'Gelecek pazartesiden itibaren 2 gün…' → taslak kartı → **Onayla** → *beklemede*; bakiye 'Onay bekleyen: 2'.",
         "2. Ayşe (İK): Bekleyen izin talepleri → **Onayla** → denetim kaydında `izin_talebi_gonderildi` + `izin_karari`.",
         "3. Mert (yönetici): yalnız 'Asistan' ve 'Bekleyen izin talepleri' sekmeleri.",
         "4. Aday ADY-001: kodla giriş → bilgilendirme + onay kutusu → kısa cevap → TEK takip sorusu → diğer sorular → tamamlandı (puan gösterilmez).",
         "5. Ayşe (İK): Aday görüşmeleri → detay → kriter kartları (öneri, kanıt, doğrulandı/doğrulanamadı rozeti) → öneriyi kabul; gerekçesiz değiştirme reddedilir; gerekçeli değiştirme kaydedilir.", "",
         "## Kontrol sonuçları", "", "| Kontrol | Sonuç | Not |", "|---|---|---|"]
for x in r:
    satir.append(f"| {x['ad']} | {'GEÇTİ' if x['ok'] else 'KALDI'} | {x['ayrinti'].replace('|', '/')[:140]} |")
satir += ["", f"Toplam: {len(r)} kontrol, {sum(x['ok'] for x in r)} geçti.", "",
          "## Bulunan ve düzeltilen hatalar", "",
          "- İlk çalıştırmada bakiye kartları dizi olarak DOM'a verildiğinden panelde `[object HTMLDivElement]` yazıyordu; `app/static/app.js` içinde diziler yayılarak düzeltildi.",
          "- Mobilde bakiye paneli sohbetin üstünü kaplıyordu; sıra değiştirildi (sohbet önce).",
          "- Aday giriş formunda geçersiz kodun 'oturum süresi doldu' mesajına yol açmaması için `/aday/giris` 401 yönlendirmesinden muaf tutuldu.", "",
          "## Güvenlik başlıkları", "",
          "Arayüz `Content-Security-Policy: default-src 'self'` altında sınanır; satır içi stiller `style.css` sınıflarına taşınmış, "
          "dinamik genişlikler CSSOM ile verilmiştir. İhlal denetleyicisinin çalıştığı, bilerek üretilen bir ihlalle doğrulanır.", "",
          "## Bilinen sınırlar", "",
          "- 'Vazgeç' yalnızca arayüzde taslağı kapatır; HRIS'te `taslak` durumunda kalır (bakiyeden düşülmez, çakışma sayılmaz).",
          "- Gerçek modelle süreler bu denemenin konusu değildir (bkz. `model_ozet.md`, `yuk_ozet.md`).",
          "- Demo veride tek İK uzmanı vardır; İK uzmanının kendi izin talebi ikinci bir İK uzmanı olmadan karara bağlanamaz.",
          "- Aday girişi yalnızca koddur (parola yok); üretimde tek kullanımlık ve süreli bağlantı önerilir.", "",
          "Ekran görüntüleri: `olcumler/ekranlar/`."]
Path(__file__).resolve().parent.parent.parent.joinpath("olcumler", "arayuz_deneme.md").write_text("\n".join(satir) + "\n", encoding="utf-8")
print("yazıldı")
