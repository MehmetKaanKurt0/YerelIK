# RAG değerlendirme özeti (P2)

Üretim zamanı: 2026-12-13 23:51. Ham veri: `olcumler/rag_sonuclari.csv`. Test seti: `data/rag_test_seti.json` (30 soru, değiştirilmedi).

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

**ENGEL – ölçülemedi:** uçtan uca ölçüm yapılamadı (gömme/sohbet modeli için Ollama gerekir).

## Eşik seçimi

Hibrit/vektör satırlarına göre seçim yapılmalı: hit@4'ü yüksek tutan ve 'cevapsiz' sorularda boş dönmeyi artıran en yüksek eşik. (Seçim gerekçesi ILERLEME.md'de.)
