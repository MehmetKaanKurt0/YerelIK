# Enerji ölçümü özeti (P5/F4)

Üretim zamanı: 2026-12-14 20:58. Yalnızca **GPU gücü** (nvidia-smi `power.draw`, 1 sn aralık); CPU/RAM/ekran dâhil toplam sistem gücü ÖLÇÜLEMEZ. Wh = örnekler üzerinde yamuk kuralıyla integral.

| Faz | Süre (sn) | Ort. W | Min / Maks W | Wh | Maks VRAM (MiB) | İstek sayısı |
|---|---|---|---|---|---|---|
| Boşta – model YÜKLÜ DEĞİL (gerçek ölçüm, `guc_bosta_5dk.csv`) | 297 | 6.16 | 6.10 / 18.33 | 0.505 | 0 | - (Wh/istek: -) |
| Boşta (model yüklü) | 299 | 8.24 | 6.10 / 14.30 | 0.683 | 2361 | 0 (Wh/istek: -) |
| Tek kullanıcı sürekli | 301 | 29.54 | 8.90 / 89.66 | 2.478 | 2361 | 38 (Wh/istek: 0.0652) |
| 5 kullanıcı sürekli | 313 | 31.10 | 11.98 / 74.73 | 2.702 | 2361 | 44 (Wh/istek: 0.0614) |

## Özet

- Minimum güç: 6.10 W · Maksimum güç: 89.66 W (tüm kayıt)
- Boşta (model yüklü) ortalama: 8.24 W
- Aktif (yük altı) fazların ortalaması: 30.32 W
