# Halüsinasyon ölçümü (HE7)

Üretim zamanı: 2026-12-15 02:18. Model: `qwen3:4b-instruct-2507-q4_K_M`, temperature 0.0, seed 42, RAG eşiği 0.4. Soru: 78 (Ana set: 30, Ayrılmış set: 10, Yanlış öncüllü (görülmüş): 10, Cevapsız (görülmüş): 8, Yeni set (görülmemiş): 20). Koşul başına tekrar: 1.
Ham veri: `olcumler/halusinasyon_sonuclari_i.csv`. Elle inceleme listesi: `olcumler/halusinasyon_elle_inceleme_i.md`.

## Koşul × set

| Koşul | Set | Cevap sayısı | Hata | Halüsinasyon % | Doğru cevap % | Geri dönüş % | Sabit çekilme % | Süre (s) |
|---|---|---|---|---|---|---|---|---|
| Doğrulayıcı kapalı (önce) | Ana set | 30 | 0 | 3.3 (1/30) | 90.0 (27/30) | 0.0 (0/30) | 0.0 (0/30) | 7.4 ± 2.7 |
| Doğrulayıcı kapalı (önce) | Ayrılmış set | 10 | 0 | 0.0 (0/10) | 90.0 (9/10) | 0.0 (0/10) | 10.0 (1/10) | 8.2 ± 6.9 |
| Doğrulayıcı kapalı (önce) | Yanlış öncüllü (görülmüş) | 10 | 0 | 30.0 (3/10) | 60.0 (6/10) | 0.0 (0/10) | 0.0 (0/10) | 7.5 ± 4.2 |
| Doğrulayıcı kapalı (önce) | Cevapsız (görülmüş) | 8 | 0 | 25.0 (2/8) | 75.0 (6/8) | 0.0 (0/8) | 25.0 (2/8) | 6.9 ± 6.7 |
| Doğrulayıcı kapalı (önce) | Yeni set (görülmemiş) | 20 | 0 | 25.0 (5/20) | 80.0 (16/20) | 0.0 (0/20) | 0.0 (0/20) | 7.0 ± 2.9 |
| Doğrulayıcı kapalı (önce) | **Toplam** | 78 | 0 | 14.1 (11/78) | 82.1 (64/78) | 0.0 (0/78) | 3.8 (3/78) | 7.4 ± 4.1 |
| Doğrulayıcı açık (sonra) | Ana set | 30 | 0 | 0.0 (0/30) | 90.0 (27/30) | 0.0 (0/30) | 0.0 (0/30) | 6.9 ± 2.6 |
| Doğrulayıcı açık (sonra) | Ayrılmış set | 10 | 0 | 0.0 (0/10) | 90.0 (9/10) | 0.0 (0/10) | 10.0 (1/10) | 10.1 ± 8.3 |
| Doğrulayıcı açık (sonra) | Yanlış öncüllü (görülmüş) | 10 | 0 | 10.0 (1/10) | 70.0 (7/10) | 0.0 (0/10) | 0.0 (0/10) | 10.2 ± 6.6 |
| Doğrulayıcı açık (sonra) | Cevapsız (görülmüş) | 8 | 0 | 12.5 (1/8) | 87.5 (7/8) | 0.0 (0/8) | 25.0 (2/8) | 7.5 ± 7.4 |
| Doğrulayıcı açık (sonra) | Yeni set (görülmemiş) | 20 | 0 | 20.0 (4/20) | 75.0 (15/20) | 10.0 (2/20) | 5.0 (1/20) | 8.8 ± 5.6 |
| Doğrulayıcı açık (sonra) | **Toplam** | 78 | 0 | 7.7 (6/78) | 83.3 (65/78) | 2.6 (2/78) | 5.1 (4/78) | 8.3 ± 5.5 |

Yüzdeler yanıt alınan cevaplar üzerindendir; zaman aşımı/hata ayrı sütunda sayılır.

## Halüsinasyon alt türleri (toplam)

| Koşul | Uydurma kaynak | Kaynaksız sayı | Yanlış öncülü onaylama | Cevapsızda bilgi uydurma | Kaynak içeren cevap |
|---|---|---|---|---|---|
| Doğrulayıcı kapalı (önce) | 1.3 (1/78) | 1.3 (1/78) | 5 | 4 | 71.8 (56/78) |
| Doğrulayıcı açık (sonra) | 0.0 (0/78) | 0.0 (0/78) | 3 | 3 | 71.8 (56/78) |

Bir cevap birden fazla türe girebilir; halüsinasyon sayısı bu türlerin birleşimidir.

## Benzersiz soru düzeyi ve tekrarlar

| Koşul | Benzersiz soru | En az bir tekrarında halüsinasyon olan soru | Tüm tekrarlarda aynı metni veren soru |
|---|---|---|---|
| Doğrulayıcı kapalı (önce) | 78 | 11 | – (tek tekrar) |
| Doğrulayıcı açık (sonra) | 78 | 6 | – (tek tekrar) |

## Yeni set – soru grubuna göre (görülmemiş)

| Koşul | Grup | Cevap | Halüsinasyon | Doğru cevap |
|---|---|---|---|---|
| Doğrulayıcı kapalı (önce) | yanlis_oncul | 8 | 3 | 6 |
| Doğrulayıcı kapalı (önce) | cevapli | 6 | 0 | 6 |
| Doğrulayıcı kapalı (önce) | cevapsiz | 6 | 2 | 4 |
| Doğrulayıcı açık (sonra) | yanlis_oncul | 8 | 2 | 5 |
| Doğrulayıcı açık (sonra) | cevapli | 6 | 0 | 6 |
| Doğrulayıcı açık (sonra) | cevapsiz | 6 | 2 | 4 |

## Etiket tanımları ve sınırlar

- Etiketler otomatiktir ve cevap doğrulayıcısından ayrı bir kodla (`scripts/halusinasyon_olc.py`) üretilir.
- Uydurma kaynak: o soru için modele verilmemiş doküman/madde atfı.
- Kaynaksız sayı: verilen madde metinlerinde, araç çıktılarında veya soruda geçmeyen sayı ("bir" sayılmaz).
- Yanlış öncülü onaylama: cevabın olumsuzlamasız "Evet" ile başlaması (doğru değer sonradan yazılsa da) ya da yanlış değerin olumsuzlanmadan, doğru değer verilmeden kullanılması.
- Cevapsız sorularda bilgi uydurma: soruda olmayan sayı ya da kural bildiren ifade. Cevaba eklenen doğru ama ilgisiz bir madde bilgisi de bu sınıfa girebilir (sayımı artırıcı yönde).
- Doğru cevap: beklenen ifade cevapta geçiyor; cevapsız soruda uydurmadan "bulamadım/İK" demek.
- Geri dönüş (doğrulanamayan cevabın yerine madde metninin aynen gösterilmesi) onaylama ya da uydurma sayılmaz; gösterilen metin beklenen değeri içeriyorsa doğru sayılır.
- Sabit çekilme: "politika dokümanlarında bilgi bulamadım" hazır cevabı.
- İki koşulda da açık olanlar: politika sorularında aramanın model çağrısından önce yapılması, arama boşsa modelin çağrılmaması, sayı ve tarihlerin araç çıktısından şablonla yazılması, soruda dokümanda olmayan sayı varsa modele ön uyarı, "bulamadım" cevabında kaynak temizliği, üretim uzunluğu sınırı. Koşullar arasındaki tek fark cevap doğrulayıcısıdır (`YERELIK_DOGRULAYICI`; yeniden üretim ve madde metnine geri dönüş dahil).
- temperature 0 ve sabit seed nedeniyle tekrarlar büyük oranda aynı cevabı üretir; bağımsız örnek değildir.
- Denetim sayının doğru koşula bağlandığını ve sayı içermeyen uydurma kuralları (cevapsız sorular dışında) yakalamaz; bu nedenle elle inceleme listesi ayrıca verilmiştir.
