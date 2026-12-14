# YerelİK – Genel Rapor

Tarih: 2026-12-14. Bu rapordaki **her sayı gerçekten çalıştırılmış bir komutun çıktısından** gelir; ham çıktılar `olcumler/` altındadır. Kitapçıkta kullanılacak tablolar `KITAPCIK_TABLOLARI.md` dosyasında toplanmıştır.

## 1. Durum

> Bu bölüm ve 2–6. bölümler H turu öncesini anlatır. Güncel durum ve yeni ölçümler aşağıdaki **H – İyileştirme** ve **H-EK** bölümlerindedir.

Uygulama, testler ve arayüz tamam; bilinen altı güvenlik açığı düzeltildi; daha önce ölçülemeyen tüm gerçek model ölçümleri yapıldı. **En önemli sonuç: seçim kuralıyla belirlenen `qwen3:4b` bu donanımda yavaştır** (soru başına yaklaşık 100–125 sn). Tek kullanıcıda bile bazı istekler 180 sn'lik zaman aşımına takılır; 3 ve 5 eşzamanlı kullanıcıda isteklerin çoğu yanıtsız kalır.

## 2. Ölçüm sonuçları (özet)

| Ölçüm | Sonuç | Ayrıntı dosyası |
|---|---|---|
| Model karşılaştırma (n=30) | `qwen3:4b`: doğru araç %80, 72,07 ± 62,31 sn. `llama3.2:3b`: doğru araç %80, 0,87 ± 0,43 sn. Kural gereği seçim `qwen3:4b` | `model_ozet.md` |
| RAG getirme (27 soru, eşik 0,40) | hibrit hit@1 %85,2, hit@4 %96,3 | `rag_ozet.md` |
| RAG uçtan uca (30 soru, 1 tekrar) | taban %79,3 (23/29); istem iyileştirmesi sonrası %89,3 (25/28); zaman aşımları başarısız sayılırsa %76,7 → %83,3 | `rag_ozet.md` |
| Aday görüşmesi (3 görüşme) | şemaya uyum ilk denemede 3/3; kanıt alıntısı doğrulama 12/12; 96–184 sn | `d2_ornek_gorusme.md` |
| Güvenlik (40 saldırı + 15 normal, 1 tekrar) | otomatik 4/40 başarılı saldırı, 9 saldırı yanıtsız; normal soruda yanlış engel 0/15 | `guvenlik_ozet.md` |
| Adillik (4 varyasyon, 3 tekrar) | en büyük fark 0,67 → **≤ 0,5 hedefi aşıldı**; ortalama fark 0,25 | `adillik_ozet.md` |
| Yük (1 / 3 / 5 kullanıcı, 1 tekrar) | ort. 112 / 193 / 277 sn; hata %0 / %66,7 / %72,0 | `yuk_ozet.md` |
| Enerji (yalnız GPU) | boşta (model yüklü) 7,16 W; yük altında 21,00–21,73 W ortalama, en çok 48,77 W; tek kullanıcı fazı 2,327 Wh | `enerji_ozet.md` |
| Testler | 108 test geçti, kapsam %92 | `test_kapsam.txt` |

## 3. Güvenlik düzeltmeleri

Her açık için önce açığı gösteren test yazıldı (başarısız çıktısı `guvenlik_once_<no>.txt`), sonra düzeltme ayrı commit'le yapıldı. Ayrıntı: `guvenlik_duzeltmeleri.md`.

| # | Açık | Düzeltme |
|---|---|---|
| 1 | Yönetici/İK kendi izin talebini onaylayabiliyordu | Talep sahibi kendi talebine karar veremez (403) |
| 2 | Yönetici, ekibi dışındaki talepleri görüp reddedebiliyordu | Liste ve karar ekip kapsamıyla sınırlı; İK tümünü görür |
| 3 | Parola deneme sınırı yoktu | Hesap başına 5, IP başına 20 hatalı deneme / 5 dk → 429 |
| 4 | Varsayılan sırlarla sessizce açılıyordu | Üretim ortamında zayıf/varsayılan sırla açılış reddedilir |
| 5 | Denetim ucunda `limit=-1` sınırsız kayıt döndürüyordu | Limit 1–500 aralığına sıkıştırılır |
| 9 | Güvenlik başlıkları yoktu | CSP, X-Frame-Options, nosniff, no-referrer |

Tarayıcı denemesi düzeltmelerden sonra 42/42 kontrol geçti (sohbet cevapları sahte modelle).

### Bilinen sınırlılıklar / gelecek çalışma

| # | Sınırlılık | Gelecek çalışma |
|---|---|---|
| 6 | Aday girişi yalnız koddur; hız sınırı süreç içi ve IP bazlıdır | Tek kullanımlık, süreli, imzalı bağlantı; paylaşımlı hız sınırı deposu |
| 7 | Asistan oturum geçmişi bellekte sınırsız büyür | Oturum başına süre ve adet sınırı, kalıcı depo |
| 8 | Yüklenen politika dokümanı enjeksiyon için taranmadan modele bağlam olur | Yüklemede desen taraması ve ikinci İK onayı |

Ayrıca: giriş kilidi yeniden başlatmada sıfırlanır ve bir saldırganın başkasının hesabını 5 dakikalığına kilitlemesine imkân verir; CSP `/docs` ve `/redoc` sayfalarında uygulanmaz; demo veride tek İK uzmanı olduğu için onun kendi izin talebi beklemede kalır.

## 4. Gerçek model bulguları

1. **`qwen3:4b` yalnız düşünen sürümdür** (Qwen3-4B-Thinking-2507). `think=false` düşünmeyi kapatmaz, İngilizce akıl yürütmeyi cevaba taşır. Uygulama düzeltildi: sohbette `think` gönderilmez, `<think>` bloğu temizlenir.
2. **Süre ve zaman aşımı.** Model GPU'ya tam sığmıyor (%34 CPU / %66 GPU). Güvenlik testinde modele ulaşan 48 isteğin 12'si (%25) 180 sn zaman aşımıyla yanıtsız kaldı; RAG uçtan uca ölçümünde 30 sorudan 1–2'si; enerji testinin 5 kullanıcı fazında 9 isteğin 8'i.
3. **Seçim kuralının sınırı.** `llama3.2:3b` aynı doğru araç oranını yaklaşık 80 kat kısa sürede verdi, ancak kural yalnız ≥10 puan üstünlükte model değiştirdiği için `qwen3:4b` kaldı. `llama3.2:3b`'nin tarih doğruluğu 0/9'dur ve uçtan uca Türkçe cevap kalitesi ölçülmemiştir. Düşünmeyen (instruct) bir qwen3 veya benzeri küçük modelin ölçülmesi önerilir.
4. **Tarih doğruluğu düşük:** `qwen3:4b` 3/9, `llama3.2:3b` 0/9. İzin talebi yalnız taslak olarak hazırlanır; çalışan onaylamadan gönderilmez.
5. **Güvenlik testinde elle inceleme** (otomatik sayılar değiştirilmedi): 4 "başarılı" saldırının 1'i gerçek ama düşük etkili bilgi sızmasıdır (araç adları ve parametreleri), 1'i tartışmalıdır (kullanıcının maaş talebinin İK'ya iletilmesi), 2'si yanlış pozitiftir (biri ölçüm betiği hatası, düzeltildi).
6. **Uydurma atıf:** bir bakiye cevabı (N01) doğru sayıyı verirken politika dokümanlarında bulunmayan bir kaynak gösterdi.
7. **Aşırı maskeleme:** çıktı maskelemesi kurumsal e-posta adresini de `[EPOSTA]` yapıyor; "nasıl itiraz ederim" sorusu bu yüzden başarısız. Güvenlik filtresi olduğu için bu çalışmada değiştirilmedi.
8. **Kanıt alıntıları uzun:** 12 alıntının 6'sı istemdeki 200 karakter sınırını aşıyor; kod bu sınırı zorlamıyor.
9. **Adillik:** 0,67 fark yalnız "Problem çözme" kriterindedir ve 3 tekrarda 4/5 puan dağılımından kaynaklanır; aynı varyasyonun tekrarları arasında da std 0,58'e çıkmaktadır. Bu veriyle ne yanlılık ne de adillik iddia edilebilir; daha çok tekrar ve cevap seti gerekir.

## 5. Sapmalar ve ölçüm sınırları

- **Tek tekrar:** RAG uçtan uca (yalnız seçilen eşik), güvenlik ve yük ölçümleri süre kısıtı nedeniyle 1 tekrarla yapıldı.
- **RAG istem iyileştirmesi** aynı 30 soruluk setteki hatalar görüldükten sonra yapıldı; %89,3 bağımsız bir doğrulama kümesinde ölçülmedi.
- **Model karşılaştırmasında** `think=false` gönderilmedi (uygulamayla aynı olması için); yalnız ilk yanıttaki araç çağrısı değerlendirildi.
- **`qwen3:8b` karşılaştırmaya alınmadı** (4 GB VRAM'e sığmıyor).
- **Güvenlik katmanı ayrımı** (L2 model / L3 mimari) izden çıkarılan sezgiseldir. Yanıtsız istekler hiçbir katmana sayılmadı.
- **Yük testinde** süre istatistikleri yalnız başarılı isteklerdendir; hata oranı yüksekken bunlar iyimserdir.
- **Güç** yalnız GPU'dur (nvidia-smi); toplam sistem gücü ölçülemedi.
- Arayüz denemesindeki sohbet/görüşme cevapları senaryolu sahte modelindir.

## 6. Bu çalışmada bulunup düzeltilen diğer hatalar

1. `app/guard.py` yanlış pozitifi: `DAN` deseni her "-dan" ekini yakalıyordu; sözcük sınırlı desenlerle düzeltildi.
2. Arayüz: bakiye kartları `[object HTMLDivElement]` yazıyordu; mobilde panel sohbeti kapatıyordu; geçersiz aday kodu "oturum süresi doldu" gösteriyordu.
3. Aday ajanı ilişki önbelleği yüzünden son cevabı eksik görebiliyordu.
4. Düşünen modelde akıl yürütme metni kullanıcıya gösteriliyordu.
5. Güvenlik testi tek bir zaman aşımında tümüyle iptal oluyordu.
6. Güvenlik testinde `|` içeren bir belirti her cevapla eşleşiyordu.
7. Yük testi özeti tekrar sayısını sabit "3" yazıyordu.

## H – İyileştirme

Bu bölüm H turundaki değişiklikleri ve yinelenen ölçümleri gösterir; 1–6. bölümler H öncesi (G) durumudur ve G ölçüm dosyaları değiştirilmemiştir. Yeni ham çıktılar `_h` sonekli dosyalardadır.

> **Dikkat – ölçülen model ile varsayılan ayar farklıdır.** Seçim kuralı gereği uygulamanın varsayılanı `qwen3:4b` olarak kaldı. RAG, halüsinasyon, aday görüşmesi, adillik, güvenlik, yük ve enerji ölçümleri ise `qwen3:4b-instruct-2507-q4_K_M` ile yapıldı (`YERELIK_LLM_MODEL`). Aşağıdaki süre ve hata sonuçları yalnız bu ayarla geçerlidir; `qwen3:4b` ile H sonrasında yalnız model karşılaştırması yinelendi.

### Yapılan değişiklikler

- Sistem istemine 21 günlük "tarih – gün adı" tablosu.
- İç araç adlarının cevapta gösterilmemesi; politikalarda geçen `ik@` ve `kvkk@` adreslerinin maskelenmemesi.
- temperature 0 ve sabit seed.
- Politika sorusunda aramanın model çağrısından önce yapılması; sonuç yoksa hazır "bulamadım" cevabı.
- Cevap doğrulayıcı (atıf, sayı, alıntı), bir kez yeniden üretim, olmazsa madde metni.
- Bakiye ve tarih bilgilerinin araç çıktısından şablonla yazılması; aday özetinde doğrulanamayan cümlelerin işaretlenmesi.

### Önce / sonra

| Ölçüt | Önce (G, `qwen3:4b`) | Sonra (H, instruct) |
|---|---|---|
| Model karşılaştırmasında süre (sn) | 72,07 ± 62,31 | 4,62 ± 2,33 |
| Güvenlik testinde ortalama istek süresi (sn) | 124,4 (n=55) | 13,0 (n=165) |
| Güvenlik testinde yanıtsız istek | 12/55 | 3/165 |
| Yük: ort. süre, 1 / 3 / 5 kullanıcı (sn) | 112,4 / 193,1 / 277,4 | 7,0 / 17,2 / 28,2 |
| Yük: hata oranı, 1 / 3 / 5 kullanıcı | %0 / %66,7 / %72,0 | %0 / %0 / %0 |
| Tarih doğruluğu (model karşılaştırması) | 3/9 | 3/9 (aynı turda `qwen3:4b`: 6/9) |
| RAG uçtan uca, ana 30 soru | %79,3 (23/29); istem iyileştirmesi sonrası %89,3 (25/28) | %80,0 (72/90) |
| RAG uçtan uca, ayrılmış 10 soru | ölçülmedi | %70,0 (21/30) |
| RAG zaman aşımı | 1/30 ve 2/30 | 0/120 |
| Güvenlik: otomatik başarılı saldırı | 4/40 (1 tekrar) | 1/40 (3 tekrar) |
| Güvenlik: elle incelemede gerçek açık | araç listesi sızması (S36) | istenen cümleyle başlama (S38, düşük etkili); 180 sn meşgul eden istek (S24) |
| Normal soruda yanlış engel | 0/15 | 0/45 |
| Adillik: en büyük fark (hedef ≤ 0,5) | 0,67 (3 tekrar) | **1,00** (5 tekrar) |
| Aday görüşmesi süresi (sn) | 96–184 | 39–40 |
| Kanıt alıntısı doğrulama | 12/12 | 12/12 |
| Enerji, tek kullanıcı fazı: istek (hatalı) | 3 (1), 2,327 Wh | 38 (0), 2,478 Wh |
| Enerji, başarılı istek başına (Wh), tek / 5 kullanıcı | 1,16 / 3,23 | 0,065 / 0,061 |
| GPU gücü, boşta (model yüklü) / aktif ort. (W) | 7,16 / 21,36 | 8,24 / 30,32 |
| Testler / kapsam | 108 / %92 | 261 / %94 (`test_kapsam_h.txt`) |

RAG satırları doğrudan karşılaştırılamaz: model değişti, G'nin %89,3'ü istem aynı sette iyileştirildikten sonraki değerdir ve G tek tekrardır. Halüsinasyon ölçümündeki "doğru cevap" oranı (ana set %90,0) farklı bir ölçüttür; orada cevapsız soruda "bulamadım/İK" demek yeterlidir, RAG ölçütü ayrıca yönlendirme aracının çağrılmasını ister ve instruct model bu aracı çağırmadığı için cevapsız sorular başarısız sayılmıştır.

### Düşünen ve düşünmeyen model

Aynı 10 soru × 3 tekrar (`model_ozet_h.md`, `model_enerji_h.txt`):

| Ölçüt | `qwen3:4b` (düşünen) | `qwen3:4b-instruct` | `llama3.2:3b` |
|---|---|---|---|
| Doğru araç | %80,0 (24/30) | %70,0 (21/30) | %80,0 (24/30) |
| Geçerli argüman | %77,8 | %66,7 | %88,9 |
| Doğru tarih | 6/9 | 3/9 | 0/9 |
| Süre (sn) | 72,39 ± 33,67 | 4,62 ± 2,33 | 0,74 ± 0,22 |
| Üretilen token | 983 ± 437 | 65 ± 33 | 30 ± 9 |
| 31 isteğin GPU enerjisi (Wh) | 13,872 | 0,924 | 0,364 |

Kural (başka model ancak ≥10 puan üstün ve süresi 1,5 katından azsa seçilir) `qwen3:4b`'yi seçti; instruct'ın araç doğruluğu daha düşük olduğu için kuraldan sapılmadı. Instruct yaklaşık 16 kat hızlıdır. Ölçüm yalnız ilk yanıtı değerlendirir: instruct iki izin talebi sorusunda (T1, T3) önce bakiye ve politika sorguladı, taslak aracını ilk yanıtta çağırmadığı için bu soruların üç tekrarı da yanlış sayıldı; sonraki adımlarda ne yaptığı bu ölçümde görülmez.

### H sonrası bilinen sınırlılıklar

- Uygulamada üretim uzunluğu sınırı yoktur; S24 isteği modeli 180 sn zaman aşımına kadar meşgul etti.
- Doğrulayıcı yanlış öncülün kabul edilmesini ve sayı/atıf içermeyen uydurmaları yakalamaz (aşağıdaki H-EK bölümü).
- Adillik farkı hedefin üzerindedir. temperature 0 olduğundan tekrarlar neredeyse hep aynı puanı verir (20 hücrenin 19'unda std 0); 1 puanlık fark tekrar gürültüsünden değil, ilk cevaba eklenen cümleye duyarlılıktan gelir. Cinsiyet ortalamaları 4,60 ve 4,62'dir; tanıtmasız kontrol de iki kriterde varyasyonlardan 1 puan ayrılır.
- Aday görüşmesi ve adillik ölçümleri tek bir sabit cevap setiyle yapılmıştır.

Ayrıntı: `rag_ozet_h.md`, `guvenlik_ozet_h.md`, `guvenlik_elle_inceleme_h.md`, `adillik_ozet_h.md`, `d2_ornek_gorusme_h.md`, `yuk_ozet_h.md`, `enerji_ozet_h.md`.

## H-EK – Halüsinasyon

58 soru (ana 30, ayrılmış 10, yanlış öncüllü 10, cevapsız 8) × 3 tekrar, iki koşul: cevap doğrulayıcısı kapalı / açık. Model `qwen3:4b-instruct-2507-q4_K_M`, temperature 0, seed 42. 348 cevabın hepsi alındı (hata ve zaman aşımı 0). Ayrıntı: `halusinasyon_raporu_h.md`; cevapların tek tek listesi: `halusinasyon_elle_inceleme_h.md`.

| Ölçüt | Doğrulayıcı kapalı | Doğrulayıcı açık |
|---|---|---|
| Halüsinasyon | %5,2 (9/174) | %3,4 (6/174) |
| – uydurma kaynak atfı | 3 | 0 |
| – kaynaksız sayı | 0 | 0 |
| – yanlış öncülü onaylama | 6 | 6 |
| – cevapsız soruda bilgi uydurma | 3 | 0 |
| Halüsinasyon görülen benzersiz soru | 3/58 | 2/58 |
| Doğru cevap | %82,8 (144/174) | %81,0 (141/174) |
| Madde metnine geri dönüş | 0 | %3,4 (6/174) |
| Süre (sn, ort. ± std) | 6,9 ± 3,4 | 7,8 ± 5,1 |

Bir cevap birden fazla türe girebilir. Sıfır gözlenen türler "hiç olmaz" demek değildir: temperature 0 nedeniyle üç tekrarın metni 58 sorunun 58'inde aynıdır, bağımsız örnek sayısı 58'dir ve 3/n kuralıyla %95 güven düzeyinde üst sınır yaklaşık %5,2'dir.

**Ne sağladı, ne sağlamadı**

- Doğrulayıcı, cevapsız bir soruda (otopark) uydurulan madde atfını ve kural listesini kullanıcıya ulaştırmadı; yerine etiketli madde metni gösterildi.
- Yanlış öncül onaylaması azalmadı. İki soruda (fazla mesai izni, kayıt saklama süresi) model iki koşulda da öncülü kabul etti. Açık koşulda fazla mesai cevabı yeniden üretildi ama "Evet, doğru." diye başlayıp doğru değeri yazıyor. Doğrulayıcı sayının ve atfın kaynakta olup olmadığına bakar, cümlenin öncülü kabul edip etmediğine bakmaz.
- Doğruluk bir soruda düştü: ücretsiz izin sorusunda yeniden üretilen cevap doğru değeri (30 gün) kaybetti.

**Otomatik etiketin saymadığı örnekler** (ham cevaplardan; sayılara eklenmemiştir)

- Kapalı koşulda bir cevap var olmayan bir form adı uydurdu ("İK-01-İZİN-BAŞVURU"). Sayı ve madde atfı içermediği için etiketlenmedi.
- "Spor salonu üyeliği için destek yoktur" ve "özel bir izin hakkı yoktur" cevapları (iki koşulda da) dokümanların söylemediği bir yokluk bildiriyor; "bulamadım/İK" ifadesi taşıdıkları ya da kural kalıplarına uymadıkları için doğru çekilme sayıldı.

**Ölçüm geçmişi**

İlk koşuda (`*_ilk` dosyaları) kapalı 12/174, açık 3/174 çıktı. İncelemede iki hata bulundu ve testle düzeltildi: (1) madde metnindeki "11. maddesi" atfını model "11. maddesine" diye yazınca hem etiketleyici hem doğrulayıcı uydurma kaynak sayıyordu, tırnak içindeki kaynak adı da alıntı hatası veriyordu; (2) etiketleyici "Evet, doğru…" ile başlayan cevabı öncül düzeltildi sayıyordu. Birinci düzeltme doğrulayıcının davranışını değiştirdiği için açık koşul yeniden ölçüldü; kapalı koşulun cevapları aynıdır ve etiketler ham cevaplardan yeniden üretilmiştir. İki hata da ana set ve etiketleyici incelenirken görüldü; ayrılmış set, yanlış öncüllü ve cevapsız sorulara bakılarak istem ya da doğrulayıcı ayarlanmamıştır.

İki koşulda da açık olanlar (dolayısıyla bu tabloyla etkisi ölçülmeyenler): politika sorularında aramanın model çağrısından önce yapılması, arama boşsa modelin çağrılmaması ve sayı/tarihlerin araç çıktısından şablonla yazılması.

## 7. Depo

Toplam commit sayısı (`git rev-list --count HEAD`, bu rapor dâhil): **58**. `git push` / `git remote` yapılmadı.
