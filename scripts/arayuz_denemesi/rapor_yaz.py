"""ui_test.mjs çıktısındaki JSON'dan olcumler/arayuz_deneme.md üretir. Kullanım: python rapor_yaz.py <ui_sonuc.json>"""
import json
import sys
from datetime import date
from pathlib import Path

r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
satir = ["# Arayüz denemesi (D5, E4)", "",
         f"Tarih: {date.today().isoformat()}. Yöntem: gerçek tarayıcı (Edge, başsız, DevTools protokolü) ile `scripts/arayuz_denemesi/ui_test.mjs`; "
         "sunucu `scripts/arayuz_denemesi/sunucu.py` (geçici veritabanı).", "",
         "**Önemli sınırlama:** Ollama kurulu olmadığından gerçek model ile sohbet/görüşme DENENEMEDİ. İki sunucu kullanıldı:", "",
         "- Port 8765: model kapalı (gerçek durum) → 503 / 401 / giriş / mobil düzen denemeleri (A kontrolleri).",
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
          "## Bilinen sınırlar", "",
          "- 'Vazgeç' yalnızca arayüzde taslağı kapatır; HRIS'te `taslak` durumunda kalır (bakiyeden düşülmez, çakışma sayılmaz).",
          "- Gerçek model ile cevap süreleri ve 'yazıyor…' göstergesinin süresi ölçülemedi.",
          "- Yönetici rolü tüm bekleyen talepleri görür/karara bağlar (kendi ekibiyle sınırlama yok) – prototip kapsamı dışında bırakıldı.",
          "- Aday girişi yalnızca koddur (parola yok); üretimde tek kullanımlık ve süreli bağlantı önerilir.", "",
          "Ekran görüntüleri: `olcumler/ekranlar/`."]
Path(__file__).resolve().parent.parent.parent.joinpath("olcumler", "arayuz_deneme.md").write_text("\n".join(satir) + "\n", encoding="utf-8")
print("yazıldı")
