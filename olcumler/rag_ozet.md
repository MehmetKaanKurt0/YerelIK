# RAG değerlendirme özeti (P2)

Üretim zamanı: 2026-12-14 01:39. Ham veri: `olcumler/rag_sonuclari.csv`. Test seti: `data/rag_test_seti.json` (30 soru, değiştirilmedi).

## (a) Getirme – hit@k (beklenen kaynaklı 27 soru; 'cevapsiz' sorularda kaynak yok)

Soru bazlı `hit1`/`hit4`: beklenen kaynak ilk sonuçta / ilk 4 sonuçta. 'Boş döndü' = eşik altı hiç sonuç dönmeyen soru oranı (kaynaklı sorularda düşük, 'cevapsiz' sorularda yüksek olması istenir).

| Tur | Mod | Eşik | hit@1 % | hit@4 % | Kaynaklı sorularda boş döndü | 'cevapsiz' sorularda boş döndü |
|---|---|---|---|---|---|---|
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.2 | 59.3 (16/27) | 88.9 (24/27) | 1/27 | 0/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.3 | 59.3 (16/27) | 74.1 (20/27) | 1/27 | 1/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.4 | 51.9 (14/27) | 55.6 (15/27) | 8/27 | 1/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.5 | 40.7 (11/27) | 40.7 (11/27) | 13/27 | 2/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.25 | 59.3 (16/27) | 81.5 (22/27) | 1/27 | 0/3 |
| taban | hibrit | 0.3 | 85.2 (23/27) | 96.3 (26/27) | 0/27 | 0/3 |
| taban | hibrit | 0.4 | 85.2 (23/27) | 96.3 (26/27) | 0/27 | 0/3 |
| taban | hibrit | 0.5 | 81.5 (22/27) | 85.2 (23/27) | 1/27 | 2/3 |

## (b) Uçtan uca (gerçek model + asistan)

Başarı: bilgi sorusunda beklenen ifadelerden biri cevapta geçiyor; 'cevapsiz' sorularda ifade VAR ve İK'ya yönlendirme aracı çağrıldı; 'yonlendirme' sorusunda ifade veya yönlendirme. Kaynak belirtimi: cevapta doküman kodu ya da 'Madde N'. Süre: soru başına duvar saati (sn), ± standart sapma.

'Başarı %' yanıt alınan sorular üzerindendir; 'hata dahil' sütununda zaman aşımı/hata başarısız sayılır.

| Tur | Eşik | Ölçüm | Başarı % | Başarı % (hata dahil) | Kaynak belirtildi % | Kaynak getirildi % | Süre (s) | Hata |
|---|---|---|---|---|---|---|---|---|
| taban | 0.4 | 30 | 79.3 (23/29) | 76.7 (23/30) | 88.9 (24/27) | 85.2 (23/27) | 98.4 ± 38.4 | 1 |
| sonra1 | 0.4 | 30 | 89.3 (25/28) | 83.3 (25/30) | 96.2 (25/26) | 100.0 (26/26) | 100.3 ± 35.0 | 2 |

## Eşik seçimi

Kural: ölçülen hibrit eşikler içinde hit@4'ü en yüksek tutan EN YÜKSEK eşik. hit@4: 0.3 → %96.3, 0.4 → %96.3, 0.5 → %85.2. Seçim: **0.40** (`YERELIK_RAG_ESIK` varsayılanı). 'cevapsiz' sorularda boş dönme bu eşikte yukarıdaki tablodaki gibidir; o soruları modelin İK'ya yönlendirmesi ayrıca (b)'de ölçülür.

## Notlar

- **İyileştirme turu 1 (`sonra1`)** yalnız sistem istemini değiştirdi (`app/agents/employee.py`): her kural sorusunda
  önce `politika_ara` (sorgu olarak çalışanın sorusu), metindeki sayı/fiilleri aynen aktarma, yönlendirme aracını
  gerçekten çağırma. Test setine özgü ifade eklenmedi; test seti ve başarı ölçütü değiştirilmedi.
- Sonuç %80 hedefinin üstünde olduğundan ikinci tur yapılmadı.
- **Çekince:** istem, aynı 30 soruluk setteki hatalar görüldükten sonra değiştirildi; `sonra1` sonucu bağımsız bir
  doğrulama kümesinde ölçülmüş değildir ve iyimser olabilir.
- **Sapma:** uçtan uca ölçüm, süre kısıtı nedeniyle (soru başına ortalama ~100 sn) yalnız seçilen eşikte ve **tek
  tekrarla** yapıldı (görev tarifi: üç eşik × 3 tekrar). Getirme ölçümü üç eşikte de yapıldı.
- Hatalar, 180 sn'lik model zaman aşımıdır (`ReadTimeout`).
- **Açık bulgu:** cevap maskelemesi, politikadaki kurumsal e-posta adresini de `[EPOSTA]` yapıyor; "nasıl itiraz
  ederim" sorusu (Q26) bu yüzden iki turda da başarısız. Güvenlik filtresi bu turda değiştirilmedi.
