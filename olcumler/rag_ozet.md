# RAG değerlendirme özeti (P2)

Üretim zamanı: 2026-12-13 19:06. Ham veri: `olcumler/rag_sonuclari.csv`. Test seti: `data/rag_test_seti.json` (30 soru, değiştirilmedi).

## (a) Getirme – hit@k (beklenen kaynaklı 27 soru; 'cevapsiz' sorularda kaynak yok)

Soru bazlı `hit1`/`hit4`: beklenen kaynak ilk sonuçta / ilk 4 sonuçta. 'Boş döndü' = eşik altı hiç sonuç dönmeyen soru oranı (kaynaklı sorularda düşük, 'cevapsiz' sorularda yüksek olması istenir).

| Tur | Mod | Eşik | hit@1 % | hit@4 % | Kaynaklı sorularda boş döndü | 'cevapsiz' sorularda boş döndü |
|---|---|---|---|---|---|---|
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.2 | 59.3 (16/27) | 88.9 (24/27) | 1/27 | 0/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.3 | 59.3 (16/27) | 74.1 (20/27) | 1/27 | 1/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.4 | 51.9 (14/27) | 55.6 (15/27) | 8/27 | 1/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.5 | 40.7 (11/27) | 40.7 (11/27) | 13/27 | 2/3 |
| taban | anahtar (yalnız anahtar kelime, gömme YOK) | 0.25 | 59.3 (16/27) | 81.5 (22/27) | 1/27 | 0/3 |

## (b) Uçtan uca (gerçek model + asistan)

**ENGEL – ölçülemedi:** uçtan uca ölçüm yapılamadı (gömme/sohbet modeli için Ollama gerekir).

## Eşik seçimi

**Hibrit (bge-m3) eşiği ölçülemedi** (Ollama yok); `YERELIK_RAG_ESIK=0.40` varsayılanı ölçümle DOĞRULANMADI. Gömmesiz yedek modun eşiği (`YERELIK_RAG_ESIK_ANAHTAR=0.25`) yukarıdaki taban çizgisi ölçümüne dayanır: 0,2'de hit@4 en yüksek ama 'cevapsiz' sorulara hep sonuç döner; 0,3 ve üstünde kaynaklı sorularda isabet düşer; 0,25 ara değerdir.
