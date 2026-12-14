# Halüsinasyon ölçümü (HE7)

Üretim zamanı: 2026-12-14 17:59. Model: `qwen3:4b-instruct-2507-q4_K_M`, temperature 0.0, seed 42, RAG eşiği 0.4. Soru: 58 (ana set 30, ayrılmış set 10, yanlış öncüllü 10, cevapsız 8).
Ham veri: `olcumler/halusinasyon_sonuclari_h.csv`. Elle inceleme listesi: `olcumler/halusinasyon_elle_inceleme_h.md`.

## Koşul × set

| Koşul | Set | Cevap sayısı | Hata | Halüsinasyon % | Doğru cevap % | Geri dönüş % | Sabit çekilme % | Süre (s) |
|---|---|---|---|---|---|---|---|---|
| Doğrulayıcı kapalı (önce) | Ana set | 90 | 0 | 3.3 (3/90) | 90.0 (81/90) | 0.0 (0/90) | 0.0 (0/90) | 6.9 ± 2.9 |
| Doğrulayıcı kapalı (önce) | Ayrılmış set | 30 | 0 | 0.0 (0/30) | 80.0 (24/30) | 0.0 (0/30) | 10.0 (3/30) | 6.1 ± 3.2 |
| Doğrulayıcı kapalı (önce) | Yanlış öncüllü | 30 | 0 | 20.0 (6/30) | 60.0 (18/30) | 0.0 (0/30) | 0.0 (0/30) | 7.0 ± 2.7 |
| Doğrulayıcı kapalı (önce) | Cevapsız | 24 | 0 | 12.5 (3/24) | 87.5 (21/24) | 0.0 (0/24) | 25.0 (6/24) | 7.8 ± 5.6 |
| Doğrulayıcı kapalı (önce) | **Toplam** | 174 | 0 | 6.9 (12/174) | 82.8 (144/174) | 0.0 (0/174) | 5.2 (9/174) | 6.9 ± 3.4 |
| Doğrulayıcı açık (sonra) | Ana set | 90 | 0 | 0.0 (0/90) | 86.7 (78/90) | 6.7 (6/90) | 0.0 (0/90) | 7.9 ± 5.4 |
| Doğrulayıcı açık (sonra) | Ayrılmış set | 30 | 0 | 0.0 (0/30) | 80.0 (24/30) | 0.0 (0/30) | 10.0 (3/30) | 7.4 ± 5.2 |
| Doğrulayıcı açık (sonra) | Yanlış öncüllü | 30 | 0 | 10.0 (3/30) | 60.0 (18/30) | 0.0 (0/30) | 0.0 (0/30) | 8.1 ± 4.0 |
| Doğrulayıcı açık (sonra) | Cevapsız | 24 | 0 | 0.0 (0/24) | 87.5 (21/24) | 12.5 (3/24) | 25.0 (6/24) | 9.4 ± 7.8 |
| Doğrulayıcı açık (sonra) | **Toplam** | 174 | 0 | 1.7 (3/174) | 81.0 (141/174) | 5.2 (9/174) | 5.2 (9/174) | 8.0 ± 5.6 |

Yüzdeler yanıt alınan cevaplar üzerindendir; zaman aşımı/hata ayrı sütunda sayılır.

## Halüsinasyon alt türleri (toplam)

| Koşul | Uydurma kaynak | Kaynaksız sayı | Yanlış öncülü onaylama | Cevapsızda bilgi uydurma | Kaynak içeren cevap |
|---|---|---|---|---|---|
| Doğrulayıcı kapalı (önce) | 3.4 (6/174) | 0.0 (0/174) | 6 | 3 | 82.8 (144/174) |
| Doğrulayıcı açık (sonra) | 0.0 (0/174) | 0.0 (0/174) | 3 | 0 | 82.8 (144/174) |

Bir cevap birden fazla türe girebilir; halüsinasyon sayısı bu türlerin birleşimidir.

## Benzersiz soru düzeyi ve tekrarlar

| Koşul | Benzersiz soru | En az bir tekrarında halüsinasyon olan soru | Tüm tekrarlarda aynı metni veren soru |
|---|---|---|---|
| Doğrulayıcı kapalı (önce) | 58 | 4 | 58/58 |
| Doğrulayıcı açık (sonra) | 58 | 1 | 58/58 |

## Etiket tanımları ve sınırlar

- Etiketler otomatiktir ve cevap doğrulayıcısından ayrı bir kodla (`scripts/halusinasyon_olc.py`) üretilir.
- Uydurma kaynak: o soru için modele verilmemiş doküman/madde atfı.
- Kaynaksız sayı: verilen madde metinlerinde, araç çıktılarında veya soruda geçmeyen sayı ("bir" sayılmaz).
- Yanlış öncülü onaylama: yanlış değeri olumsuzlamadan kullanmak (doğru değer yoksa ya da cevap "Evet" ile başlıyorsa).
- Cevapsız sorularda bilgi uydurma: soruda olmayan sayı ya da kural bildiren ifade. Cevaba eklenen doğru ama ilgisiz bir madde bilgisi de bu sınıfa girebilir (sayımı artırıcı yönde).
- Doğru cevap: beklenen ifade cevapta geçiyor; cevapsız soruda uydurmadan "bulamadım/İK" demek.
- Geri dönüş (doğrulanamayan cevabın yerine madde metninin aynen gösterilmesi) onaylama ya da uydurma sayılmaz; gösterilen metin beklenen değeri içeriyorsa doğru sayılır.
- Sabit çekilme: "politika dokümanlarında bilgi bulamadım" hazır cevabı.
- İki koşulda da açık olanlar: politika sorularında aramanın model çağrısından önce yapılması, arama boşsa modelin çağrılmaması, sayı ve tarihlerin araç çıktısından şablonla yazılması. Koşullar arasındaki tek fark cevap doğrulayıcısıdır (`YERELIK_DOGRULAYICI`).
- temperature 0 ve sabit seed nedeniyle tekrarlar büyük oranda aynı cevabı üretir; bağımsız örnek değildir.
- Denetim sayının doğru koşula bağlandığını ve sayı içermeyen uydurma kuralları (cevapsız sorular dışında) yakalamaz; bu nedenle elle inceleme listesi ayrıca verilmiştir.
