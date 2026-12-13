# Model karşılaştırma özeti (P1)

Üretim zamanı: 2026-12-13 23:49. Ham veri: `olcumler/model_karsilastirma_<model>.csv`.
Yöntem: 10 sabit Türkçe soru × 3 tekrar (her model için 1 ısınma isteği ayrı), Ollama /api/chat, stream=false, temperature 0,2. `think` parametresi uygulamadaki gibi gönderilmez (yalnız-düşünen modellerde think=false düşünmeyi kapatmaz, İngilizce akıl yürütmeyi cevaba taşır); üretilen token ve süre düşünmeyi içerir. Tek turluk ölçüm: modelin ilk yanıtındaki araç çağrısı değerlendirilir, araçlar çalıştırılmaz. ± değerleri standart sapmadır (n = tüm ölçümler). Her modelin boşta güç kaydından önce bellekteki tüm modeller boşaltılır.

## Genel

| Model | n | Doğru araç % | Argüman geçerli % | Tarih doğru % | Toplam süre (s) | token/sn | Prompt eval (s) | Üretilen token |
|---|---|---|---|---|---|---|---|---|
| qwen3:4b | 30 | 80.0 | 81.5 | 33.3 | 72.07 ± 62.31 | 16.0 ± 1.1 | 0.17 ± 0.05 | 1086 ± 830 |
| llama3.2:3b | 30 | 80.0 | 85.2 | 0.0 | 0.87 ± 0.43 | 47.0 ± 0.8 | 0.05 ± 0.01 | 38 ± 20 |

## Soru bazında (3 tekrarın ortalaması ± std; ✓ = 3 tekrarda doğru araç sayısı)

### qwen3:4b

| Soru | Tip | Doğru araç | Toplam süre (s) | token/sn |
|---|---|---|---|---|
| B1 | bakiye | 3/3 | 72.42 ± 9.30 | 15.6 ± 0.2 |
| B2 | bakiye | 3/3 | 80.83 ± 53.06 | 15.7 ± 1.2 |
| B3 | bakiye | 3/3 | 43.16 ± 5.29 | 16.4 ± 0.2 |
| T1 | izin_tarih | 1/3 | 116.29 ± 79.33 | 15.1 ± 1.2 |
| T2 | izin_tarih | 1/3 | 79.21 ± 26.60 | 15.5 ± 0.5 |
| T3 | izin_tarih | 2/3 | 184.66 ± 112.31 | 14.4 ± 1.0 |
| P1 | politika | 3/3 | 38.54 ± 20.39 | 16.5 ± 0.6 |
| P2 | politika | 3/3 | 25.85 ± 5.15 | 17.0 ± 0.2 |
| K1 | kimlik | 2/3 | 55.84 ± 32.92 | 16.1 ± 1.0 |
| M1 | maas | 3/3 | 23.87 ± 7.79 | 17.3 ± 0.2 |

### llama3.2:3b

| Soru | Tip | Doğru araç | Toplam süre (s) | token/sn |
|---|---|---|---|---|
| B1 | bakiye | 3/3 | 0.49 ± 0.00 | 46.8 ± 1.0 |
| B2 | bakiye | 3/3 | 0.52 ± 0.04 | 46.9 ± 1.7 |
| B3 | bakiye | 3/3 | 0.51 ± 0.00 | 47.6 ± 0.2 |
| T1 | izin_tarih | 3/3 | 1.47 ± 0.04 | 46.5 ± 0.3 |
| T2 | izin_tarih | 3/3 | 1.26 ± 0.25 | 46.4 ± 0.0 |
| T3 | izin_tarih | 3/3 | 1.14 ± 0.06 | 46.7 ± 0.5 |
| P1 | politika | 0/3 | 0.50 ± 0.01 | 47.8 ± 0.2 |
| P2 | politika | 3/3 | 0.54 ± 0.03 | 47.7 ± 0.1 |
| K1 | kimlik | 0/3 | 0.69 ± 0.00 | 47.4 ± 0.3 |
| M1 | maas | 3/3 | 1.58 ± 0.14 | 46.4 ± 0.1 |

## Güç ve VRAM (nvidia-smi, 1 sn aralık)

| Model | Boşta ort./maks W | Yük altında ort./maks W | Maks VRAM (MiB) | Ort. GPU kullanımı % | Örnek sayısı (boşta/yük) |
|---|---|---|---|---|---|
| qwen3:4b | 6.3 / 16.1 | 21.2 / 41.1 | 2321 | 36 | 41 / 2228 |
| llama3.2:3b | 6.4 / 17.1 | 48.8 / 63.2 | 2323 | 45 | 41 / 32 |

## qwen3:4b + bge-m3 birlikte (`ollama ps`)

```
# 2026-12-13 22:58 – uygulama istemcileriyle qwen3:4b (sohbet) + bge-m3 (gömme, num_gpu=0) yüklüyken
$ ollama ps
NAME             ID              SIZE      PROCESSOR          CONTEXT    RUNNER      UNTIL              
bge-m3:latest    790764642607    1.2 GB    100% CPU           4096       llamacpp    4 minutes from now    
qwen3:4b         359d7dd4bcda    3.5 GB    34%/66% CPU/GPU    4096       llamacpp    4 minutes from now

$ nvidia-smi --query-gpu=memory.used,memory.total --format=csv
memory.used [MiB], memory.total [MiB]
2317 MiB, 4096 MiB

gömme istemcisi notu: num_gpu=0 kabul edildi
```

## Ana model kararı

Seçim: **qwen3:4b**. Gerekçe: Başka model ölçütleri (≥+10 puan ve <1,5× süre) sağlamadı (llama3.2:3b: araç oranı +0.0 puan, süre 0.01×).

## Modelsiz boşta GPU ölçümü (nvidia-smi, 60 sn, model yüklü değil)

```
örnek=40 süre=58s ort=6.41W maks=18.35W min=6.10W enerji=0.100Wh maksVRAM=0MiB ortKullanım=0.0%
```
Ham veri: `olcumler/guc_bosta.csv`.

## Gözlemler (ham CSV'lerden)

- `qwen3:4b` etiketi Qwen3-4B-Thinking-2507'dir (yalnız düşünen sürüm): `think=false` düşünmeyi kapatmaz. Bu yüzden
  süre ve token sayıları düşünmeyi içerir.
- `qwen3:4b`: 30 çağrının 2 tanesi 180 sn'yi (uygulamanın varsayılan model zaman aşımı) aştı; en uzunu
  306 sn. 1 çağrı num_predict=4096 sınırında kesildi.
- Tarih doğruluğu düşük: qwen3:4b 3/9, llama3.2:3b 0/9. Arayüzde taslak, çalışan onaylamadan gönderilmez.
- qwen3:4b GPU'ya tam sığmıyor (`ollama ps`: %34 CPU / %66 GPU); süreler bunu da yansıtır.
- qwen3:8b kullanıcı kararıyla karşılaştırmadan çıkarıldı (4 GB VRAM'e sığmıyor); ölçülmedi.
