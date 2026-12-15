# RAG değerlendirme özeti (P2)

Üretim zamanı: 2026-12-15 02:23. Ham veri: `olcumler/rag_sonuclari_i.csv`. Test setleri (değiştirilmedi): `data/rag_test_seti.json` (ana, 30 soru), `data/rag_test_seti_ayri.json` (ayrılmış, 10 soru). Hangi setin ölçüldüğü 'Tur' sütunundadır.

## (a) Getirme – hit@k (beklenen kaynaklı sorular; 'cevapsiz' sorularda kaynak yok)

Soru bazlı `hit1`/`hit4`: beklenen kaynak ilk sonuçta / ilk 4 sonuçta. 'Boş döndü' = eşik altı hiç sonuç dönmeyen soru oranı (kaynaklı sorularda düşük, 'cevapsiz' sorularda yüksek olması istenir).

| Tur | Mod | Eşik | hit@1 % | hit@4 % | Kaynaklı sorularda boş döndü | 'cevapsiz' sorularda boş döndü |
|---|---|---|---|---|---|---|
| ana set | hibrit | 0.4 | 85.2 (23/27) | 96.3 (26/27) | 0/27 | 0/3 |
| ayrılmış set | hibrit | 0.4 | 88.9 (8/9) | 88.9 (8/9) | 0/9 | 1/1 |

## (b) Uçtan uca (gerçek model + asistan)

Başarı: bilgi sorusunda beklenen ifadelerden biri cevapta geçiyor; 'cevapsiz' sorularda ifade VAR ve İK'ya yönlendirme aracı çağrıldı; 'yonlendirme' sorusunda ifade veya yönlendirme. Kaynak belirtimi: cevapta doküman kodu ya da 'Madde N'. Süre: soru başına duvar saati (sn), ± standart sapma.

'Başarı %' yanıt alınan sorular üzerindendir; 'hata dahil' sütununda zaman aşımı/hata başarısız sayılır.

| Tur | Eşik | Ölçüm | Başarı % | Başarı % (hata dahil) | Kaynak belirtildi % | Kaynak getirildi % | Süre (s) | Hata |
|---|---|---|---|---|---|---|---|---|
| ana set | 0.4 | 30 | 80.0 (24/30) | 80.0 (24/30) | 92.6 (25/27) | 92.6 (25/27) | 7.1 ± 2.7 | 0 |
| ayrılmış set | 0.4 | 10 | 80.0 (8/10) | 80.0 (8/10) | 88.9 (8/9) | 88.9 (8/9) | 10.0 ± 8.2 | 0 |

## Eşik seçimi

Eşik bu turda yeniden seçilmedi; 0.40 sabit tutuldu (önceki ölçümdeki seçim: `olcumler/rag_ozet.md`).
