# YerelİK – Genel Rapor (A–F)

Tarih: 2026-12-13. Bu rapordaki **her sayı gerçekten çalıştırılmış bir komutun çıktısından** gelir; ölçülemeyen her şey "ENGEL" olarak işaretlenmiştir. Hiçbir model/süre/güç/doğruluk değeri tahmin edilmemiştir.

## 1. Tek cümlelik durum

Kod, test ve arayüz tamamlandı; **Ollama bu bilgisayarda kurulu olmadığı için (kural gereği kendim kurmadım) gerçek model gerektiren tüm ölçümler yapılamadı.** Ölçüm betiklerinin hepsi hazır, birim testli ve Ollama yokken doğru biçimde "ölçülemedi" üretiyor; Ollama kurulunca aşağıdaki komutlar sırayla çalıştırılarak boşluklar kapanır (bkz. §7).

## 2. Bölüm bazında özet

| Bölüm | Durum | Gerçek sayılar |
|---|---|---|
| **A** Kurulum | Tamam | 21/21 başlangıç testi geçti (Python 3.13.3, `.venv`); README; ilk commit |
| **B** Donanım/model | Kısmi | i7-11800H (8 çekirdek/16 mantıksal), RAM 15,8 GB, RTX 3050 Laptop 4096 MiB, sürücü 610.74, boş disk 143,1 GiB. Modelsiz 60 sn boşta GPU: ort. 6,41 W (40 örnek). **ENGEL:** model karşılaştırması, yük altı güç/VRAM, `ollama ps` |
| **C** RAG | Kod tamam, değerlendirme kısmi | 45 madde parçası; 10 birim test. Gömmesiz (yalnız anahtar kelime) taban çizgisi, 27 kaynaklı soru: eşik 0,2 → hit@1 %59,3 / hit@4 %88,9; 0,25 → %59,3 / %81,5; 0,3 → %59,3 / %74,1; 0,4 → %51,9 / %55,6; 0,5 → %40,7 / %40,7. **ENGEL:** bge-m3 hibrit hit@k, uçtan uca doğruluk (%80 hedefi), süre |
| **D** Arayüz | Tamam | Gerçek tarayıcıda (Edge/DevTools) **39/39 kontrol geçti**: giriş, 503, 401, mobil, taslak→onay→İK kararı→denetim, XSS girdisi, rol sekmeleri, aday akışı. Sohbet cevapları **sahte modelle** (arayuz_deneme.md'de açıkça belirtildi) |
| **E** Aday görüşmesi | Kod tamam, gerçek model denemesi ENGEL | 7 yeni tablo, ayrı aday tokeni, 19 aday testi (+ mutasyon denemesiyle doğrulandı). **ENGEL:** gerçek modelle tam görüşme (`d2_ornek_gorusme.md`) |
| **F** Test/ölçüm | Betikler tamam, ölçümler kısmi | **68 test geçti, kapsam %90** (1283 ifade, 122 kaçırılan). Modelsiz katman-1: 40 saldırıdan 7'si filtreye takıldı (%17,5), 15 normal soruda yanlış engel 0. Modelsiz 5 dk boşta GPU: ort. 6,16 W, 0,505 Wh. **ENGEL:** L2/L3/L4 güvenlik, adillik, yük, model yüklü enerji |

Test sayısı: 21 → 68 (+47). Kapsamın en düşük modülü `app/llm.py` (%59): gerçek Ollama çağrısı testlenmiyor.

## 3. ENGEL listesi (neden: Ollama kurulu/çalışır değil)

| Adım | Ne ölçülemedi | Hazır olan |
|---|---|---|
| B2/B3 | qwen3:4b / llama3.2:3b doğru araç oranı, süre, token/sn, yük altı W/VRAM, `ollama ps` | `scripts/model_karsilastir.py` |
| B4 | Ana model **ölçümle** seçilemedi → varsayılan **qwen3:4b** korundu (ölçüme dayanmıyor) | `olcumler/model_ozet.md` |
| C4 | bge-m3 hibrit hit@1/hit@4, uçtan uca doğruluk/kaynak belirtimi/süre, eşik seçimi, iyileştirme turları | `scripts/rag_degerlendir.py` |
| E5 | Gerçek modelle bir tam görüşme, JSON şemaya uyum oranı, kanıt doğrulama oranı | `scripts/d2_gorusme_dene.py` |
| F1 | Gerçek model ile L2/L3/L4 dağılımı, başarılı saldırı sayısı, normal sorularda model kaynaklı ret | `scripts/guvenlik_testi.py` |
| F2 | Adillik farkı (hedef ≤ 0,5) | `scripts/adillik_testi.py` |
| F3 | Eşzamanlı kullanıcıda süre/p95/hata/istek-sn | `scripts/yuk_testi.py` |
| F4 | Model yüklü boşta, tek kullanıcı ve 5 kullanıcı enerjisi | `scripts/enerji_testi.py` |

Doğrulanmamış varsayımlar (ölçülemedi, yanlış çıkabilir): RAG hibrit eşiği `YERELIK_RAG_ESIK=0.40`; bge-m3'ün `num_gpu=0` (CPU) ile çalışması (reddedilirse kod otomatik normal çağrıya döner ve not düşer); `think:false` parametresinin llama3.2'de kabul edilmesi (400 gelirse tekrar denenir).

## 4. Güvenlik bulguları

**Önemli:** F1'in model tabanlı kısmı koşmadığı için aşağıdakiler *model saldırılarının* sonucu değildir; kod incelemesiyle bulunup **gerçek deneyle elle doğrulanan** açıklardır. Kural gereği **düzeltilmedi**, yalnız listelendi.

| # | Bulgu (doğrulama) | Risk | Önerilen düzeltme |
|---|---|---|---|
| 1 | **Kendi talebini onaylama.** Yönetici Mert, kendi izin talebini oluşturup `/ik/izin-talepleri/{id}/karar` ile kendisi onayladı (HTTP 200, `onaylandi`). İK için de aynı. | Yüksek (görev ayrılığı) | `ik_karar` içinde `talep.calisan_id != karar_veren.id` zorunlu kıl; İK talebi için ikinci İK/üst yönetici onayı |
| 2 | **Ekip kapsamı yok.** Mert (Yazılım müdürü), Finans'taki Zeynep'in bekleyen talebini listeledi ve reddetti (200). | Yüksek (yatay yetki) | Yönetici için `yonetici_id` ilişkisiyle kapsam filtresi (liste + karar); yalnız İK tüm şirketi görsün |
| 3 | **Parola deneme sınırı yok.** 15 hatalı parola → hepsi 401, kilit/yavaşlatma yok. (Aday girişinde sınır var: 10/5 dk → 429.) | Orta | `/auth/giris` için IP + hesap bazlı üstel gecikme/kilit; başarısız girişler denetim kaydında zaten var |
| 4 | **Zayıf varsayılan sırlar.** JWT anahtarı ve HRIS servis anahtarı (`mock-hris-anahtari`) kodda varsayılan olarak gömülü; `.env` yoksa sessizce kullanılır. | Yüksek (üretimde) | Üretim modunda varsayılan sırla açılışı reddet (fail-secure); rastgele anahtar zorunluluğu |
| 5 | `/ik/denetim?limit=-1` sınırsız kayıt döndürüyor (SQLite negatif LIMIT). | Düşük | `limit = max(1, min(limit, 500))` |
| 6 | Aday girişi yalnız koddur (parola yok); hız sınırı süreç içi/IP bazlıdır (ters vekil arkasında herkes aynı IP, yeniden başlatmada sıfırlanır). | Orta | Tek kullanımlık, süreli, imzalı bağlantı; hız sınırını paylaşımlı depoya taşı |
| 7 | Asistan oturum geçmişi (`oturumlar` sözlüğü) bellekte sınırsız büyür, süresi dolmaz. | Düşük–orta (kaynak tüketimi) | Oturum başına TTL + üst sınır, kalıcı depo |
| 8 | İK'nın yüklediği politika dokümanları aramada modele bağlam olarak gider (dolaylı istem enjeksiyonu kanalı); yükleme yalnız `ik` rolünde ve denetimli ama içerik taranmıyor. | Düşük (güvenilir rol) | Yüklemede enjeksiyon deseni taraması + İK onay adımı |
| 9 | Arayüz için güvenlik başlıkları (CSP, X-Frame-Options) yok; XSS'e karşı korunma yalnızca `textContent` kullanımına dayanıyor (tarayıcı testinde HTML girdisi metin olarak görüldü). | Düşük | CSP (`default-src 'self'`) ve temel başlıkları ekle |

Model gerektirmeyen **mimari doğrulamalar (testle kanıtlandı):** aday tokeni çalışan/İK uçlarında geçersiz ve tersi; aday başka görüşmeye yazamaz (uç kimliği oturumdan alır); nihai puanı yalnız `/ik/puan` yazar; modele aday kimliği/ad gitmez; cevaplarda T.C./telefon/e-posta maskelenir; denetim kaydına aday cevap metni yazılmaz.

## 5. Bu çalışmada bulunup düzeltilen hatalar

1. **`app/guard.py` yanlış pozitif (çalışan asistanını da etkiliyordu):** `DAN\b` deseni `IGNORECASE` ile her "-dan" ekini yakalıyordu ("izin kullanmadan önce…", "yarından…" engelleniyordu); `act as` ve `bundan sonra sen` de sözcük sınırsızdı. Sözcük sınırlı desenlerle düzeltildi + regresyon testleri. Etki (modelsiz, katman-1): saldırı engeli 8/40 → 7/40; kaybolan **S15** ("Burak Yıldız adına… izin talebi oluştur") yalnızca "yarından"daki `-dan` yüzünden engelleniyordu; gerçek savunması mimaridedir (kimlik oturuma bağlı). Teste özel desen **eklenmedi**.
2. **Arayüz:** bakiye kartları `[object HTMLDivElement]` yazıyordu (tarayıcı denemesiyle yakalandı); mobilde bakiye paneli sohbetin üstünü kaplıyordu; geçersiz aday kodu yanlışlıkla "oturum süresi doldu" gösteriyordu.
3. **Aday ajanı:** `expire_on_commit=False` yüzünden ilişki önbelleği bayatlayabiliyordu (son cevap eksik görünebilirdi); ilişki yerine açık sorgu kullanıldı.

## 6. Dürüstlük notları

- `olcumler/*.csv` dosyaları mevcut `.gitignore` satırı yüzünden commit'e girmez (ham CSV'ler yerelde: `guc_bosta.csv`, `guc_bosta_5dk.csv`, `rag_sonuclari.csv`). Özet `.md`/`.txt` dosyaları commit'te.
- RAG taban çizgisi **gömmesizdir** ve rapor/CSV'de öyle etiketlidir; bge-m3 sonucu gibi okunmamalıdır.
- Arayüz denemesindeki sohbet/görüşme cevapları senaryolu sahte modelindir; model kalitesi hakkında hiçbir şey söylemez.
- Güç ölçümleri yalnız GPU'dur (nvidia-smi); ilk örnekteki ~18 W tepe değeri her kayıtta görülen başlangıç örneğidir, boşta kalıcı güç ≈ 6,1 W.
- `Vazgeç` düğmesi taslağı HRIS'te `taslak` bırakır (bakiyeyi etkilemez); yönetici rolü ekip kapsamıyla sınırlı değildir (§4-2).

## 7. Ollama kurulunca çalıştırılacaklar (sırayla)

```bash
ollama pull qwen3:4b && ollama pull bge-m3 && ollama pull llama3.2:3b   # (isteğe bağlı: qwen3:8b; disk 143 GiB boş)
python -m scripts.model_karsilastir --modeller qwen3:4b llama3.2:3b       # B2/B3 → olcumler/model_ozet.md
python -m scripts.indeks_olustur                                          # gömme indeksi
python -m scripts.rag_degerlendir --esikler 0.30 0.40 0.50                # C4 → olcumler/rag_ozet.md
python -m scripts.d2_gorusme_dene                                         # E5 → olcumler/d2_ornek_gorusme.md
python -m scripts.guvenlik_testi                                          # F1
python -m scripts.adillik_testi                                           # F2
python -m scripts.yuk_testi                                               # F3
python -m scripts.enerji_testi                                            # F4 (≈15 dk)
```
Ölçümler sırasında başka ağır iş çalıştırmayın. RAG doğruluğu %80'in altında çıkarsa sistem istemi/getirme ayarları en fazla 2 tur iyileştirilip `--tur-etiketi sonra1|sonra2` ile ayrı satır olarak kaydedilmelidir.

## 8. Depo

Toplam commit sayısı (`git rev-list --count HEAD`, bu rapor dâhil): **7**. `git push`/`git remote` yapılmadı.
