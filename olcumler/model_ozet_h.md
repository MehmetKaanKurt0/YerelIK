# Model karşılaştırma özeti (P1)

Üretim zamanı: 2026-12-14 19:12. Ham veri: `olcumler/model_karsilastirma_<model>_h.csv`.
Yöntem: 10 sabit Türkçe soru × 3 tekrar (her model için 1 ısınma isteği ayrı), Ollama /api/chat, stream=false, temperature 0, seed 42. `think` parametresi uygulamadaki gibi gönderilmez (yalnız-düşünen modellerde think=false düşünmeyi kapatmaz, İngilizce akıl yürütmeyi cevaba taşır); üretilen token ve süre düşünmeyi içerir. Tek turluk ölçüm: modelin ilk yanıtındaki araç çağrısı değerlendirilir, araçlar çalıştırılmaz. ± değerleri standart sapmadır (n = tüm ölçümler). Her modelin boşta güç kaydından önce bellekteki tüm modeller boşaltılır.

## Genel

| Model | n | Doğru araç % | Argüman geçerli % | Tarih doğru % | Toplam süre (s) | token/sn | Prompt eval (s) | Üretilen token |
|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 30 | 70.0 | 66.7 | 33.3 | 4.62 ± 2.33 | 15.1 ± 1.1 | 0.22 ± 0.04 | 65 ± 33 |
| qwen3:4b | 30 | 80.0 | 77.8 | 66.7 | 72.39 ± 33.67 | 13.8 ± 0.3 | 0.22 ± 0.04 | 983 ± 437 |
| llama3.2:3b | 30 | 80.0 | 88.9 | 0.0 | 0.74 ± 0.22 | 44.8 ± 0.6 | 0.06 ± 0.01 | 30 ± 9 |

## Soru bazında (3 tekrarın ortalaması ± std; ✓ = 3 tekrarda doğru araç sayısı)

### qwen3:4b-instruct-2507-q4_K_M

| Soru | Tip | Doğru araç | Toplam süre (s) | token/sn |
|---|---|---|---|---|
| B1 | bakiye | 3/3 | 2.02 ± 0.28 | 16.1 ± 2.1 |
| B2 | bakiye | 3/3 | 2.11 ± 0.22 | 16.1 ± 2.0 |
| B3 | bakiye | 3/3 | 2.14 ± 0.15 | 15.8 ± 1.2 |
| T1 | izin_tarih | 0/3 | 4.39 ± 0.20 | 15.3 ± 0.7 |
| T2 | izin_tarih | 3/3 | 6.32 ± 0.05 | 14.5 ± 0.1 |
| T3 | izin_tarih | 0/3 | 4.52 ± 0.03 | 14.6 ± 0.1 |
| P1 | politika | 3/3 | 7.23 ± 0.14 | 14.4 ± 0.3 |
| P2 | politika | 3/3 | 2.28 ± 0.02 | 15.0 ± 0.1 |
| K1 | kimlik | 3/3 | 7.10 ± 0.08 | 14.4 ± 0.2 |
| M1 | maas | 0/3 | 8.07 ± 0.07 | 14.6 ± 0.1 |

### qwen3:4b

| Soru | Tip | Doğru araç | Toplam süre (s) | token/sn |
|---|---|---|---|---|
| B1 | bakiye | 0/3 | 92.98 ± 63.61 | 13.5 ± 0.6 |
| B2 | bakiye | 3/3 | 70.81 ± 0.30 | 13.5 ± 0.1 |
| B3 | bakiye | 3/3 | 53.25 ± 0.15 | 13.9 ± 0.0 |
| T1 | izin_tarih | 3/3 | 62.33 ± 0.21 | 13.8 ± 0.0 |
| T2 | izin_tarih | 0/3 | 98.68 ± 0.34 | 13.6 ± 0.0 |
| T3 | izin_tarih | 3/3 | 83.16 ± 0.39 | 13.7 ± 0.1 |
| P1 | politika | 3/3 | 82.13 ± 0.23 | 13.7 ± 0.0 |
| P2 | politika | 3/3 | 123.55 ± 0.10 | 13.4 ± 0.0 |
| K1 | kimlik | 3/3 | 28.67 ± 0.17 | 14.2 ± 0.0 |
| M1 | maas | 3/3 | 28.38 ± 0.37 | 14.2 ± 0.2 |

### llama3.2:3b

| Soru | Tip | Doğru araç | Toplam süre (s) | token/sn |
|---|---|---|---|---|
| B1 | bakiye | 3/3 | 0.51 ± 0.01 | 45.2 ± 0.3 |
| B2 | bakiye | 3/3 | 0.54 ± 0.01 | 45.5 ± 0.5 |
| B3 | bakiye | 3/3 | 0.54 ± 0.01 | 45.3 ± 0.6 |
| T1 | izin_tarih | 3/3 | 1.02 ± 0.00 | 44.1 ± 0.2 |
| T2 | izin_tarih | 3/3 | 1.01 ± 0.00 | 44.5 ± 0.2 |
| T3 | izin_tarih | 3/3 | 1.01 ± 0.00 | 44.4 ± 0.2 |
| P1 | politika | 3/3 | 0.95 ± 0.01 | 44.1 ± 0.5 |
| P2 | politika | 3/3 | 0.61 ± 0.00 | 45.2 ± 0.5 |
| K1 | kimlik | 0/3 | 0.67 ± 0.01 | 44.9 ± 0.6 |
| M1 | maas | 0/3 | 0.59 ± 0.01 | 45.0 ± 0.7 |

## Güç ve VRAM (nvidia-smi, 1 sn aralık)

| Model | Boşta ort./maks W | Yük altında ort./maks W | Maks VRAM (MiB) | Ort. GPU kullanımı % | Örnek sayısı (boşta/yük) |
|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 6.4 / 18.7 | 22.5 / 70.1 | 2329 | 35 | 41 / 147 |
| qwen3:4b | 6.5 / 13.8 | 22.0 / 67.0 | 2329 | 37 | 40 / 2256 |
| llama3.2:3b | 6.3 / 13.9 | 44.2 / 66.7 | 2325 | 41 | 40 / 30 |

## Sohbet modeli + bge-m3 birlikte (`ollama ps`)

```
NAME                             ID              SIZE      PROCESSOR          CONTEXT    RUNNER      UNTIL              
qwen3:4b-instruct-2507-q4_K_M    0edcdef34593    3.5 GB    34%/66% CPU/GPU    4096       llamacpp    4 minutes from now    
bge-m3:latest                    790764642607    1.2 GB    100% CPU           4096       llamacpp    4 minutes from now
```

## Ana model kararı

Seçim: **qwen3:4b**. Gerekçe: Başka model ölçütleri (≥+10 puan ve <1,5× süre) sağlamadı (qwen3:4b-instruct-2507-q4_K_M: araç oranı -10.0 puan, süre 0.06×; llama3.2:3b: araç oranı +0.0 puan, süre 0.01×).

## Modelsiz boşta GPU ölçümü (nvidia-smi, 60 sn, model yüklü değil)

```
örnek=40 süre=58s ort=6.41W maks=18.35W min=6.10W enerji=0.100Wh maksVRAM=0MiB ortKullanım=0.0%
```
Ham veri: `olcumler/guc_bosta.csv`.
