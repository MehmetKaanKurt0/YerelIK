# Enerji ölçümü özeti (P5/F4)

Üretim zamanı: 2026-12-13 19:31. Yalnızca **GPU gücü** (nvidia-smi `power.draw`, 1 sn aralık); CPU/RAM/ekran dâhil toplam sistem gücü ÖLÇÜLEMEZ. Wh = örnekler üzerinde yamuk kuralıyla integral.

| Faz | Süre (sn) | Ort. W | Min / Maks W | Wh | Maks VRAM (MiB) | İstek sayısı |
|---|---|---|---|---|---|---|
| Boşta – model YÜKLÜ DEĞİL (gerçek ölçüm, `guc_bosta_5dk.csv`) | 297 | 6.16 | 6.10 / 18.33 | 0.505 | 0 | - (Wh/istek: -) |

**ENGEL – ölçülemedi:** model yüklüyken boşta, tek kullanıcı ve 5 kullanıcı fazları ölçülemedi (gerçek model gerekir; Ollama kurulu/çalışır değil). Yukarıdaki tek satır modelsiz boşta GPU gücüdür; yük altı değerler YOKTUR.
