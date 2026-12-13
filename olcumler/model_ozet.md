# Model karşılaştırma özeti (P1)

Üretim zamanı: 2026-12-13 19:01. Ham veri: `olcumler/model_karsilastirma_<model>.csv`.
Yöntem: 10 sabit Türkçe soru × 3 tekrar (her model için 1 ısınma isteği ayrı), Ollama /api/chat, stream=false, think=false, temperature 0,2. Tek turluk ölçüm: modelin ilk yanıtındaki araç çağrısı değerlendirilir, araçlar çalıştırılmaz. ± değerleri standart sapmadır (n = tüm ölçümler).

## Sonuç

**ENGEL – ölçülemedi:** hiçbir model için ölçüm verisi yok (Ollama kurulu/çalışır değil). Aşağıdaki karar yalnızca varsayılandır, ölçüme dayanmaz.

## Ana model kararı

Seçim: **qwen3:4b** (varsayılan; KARAR KURALLARI gereği başka model ancak ölçümle ≥10 puan üstünlük ve <1,5× süre kanıtlarsa seçilir).

## Modelsiz boşta GPU ölçümü (nvidia-smi, 60 sn, model yüklü değil)

```
örnek=40 süre=58s ort=6.41W maks=18.35W min=6.10W enerji=0.100Wh maksVRAM=0MiB ortKullanım=0.0%
```
Ham veri: `olcumler/guc_bosta.csv`.
