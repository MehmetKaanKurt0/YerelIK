# Enerji ölçümü özeti (P5/F4)

Üretim zamanı: 2026-12-14 05:14. Yalnızca **GPU gücü** (nvidia-smi `power.draw`, 1 sn aralık); CPU/RAM/ekran dâhil toplam sistem gücü ÖLÇÜLEMEZ. Wh = örnekler üzerinde yamuk kuralıyla integral.

| Faz | Süre (sn) | Ort. W | Min / Maks W | Wh | Maks VRAM (MiB) | İstek sayısı |
|---|---|---|---|---|---|---|
| Boşta – model YÜKLÜ DEĞİL (gerçek ölçüm, `guc_bosta_5dk.csv`) | 297 | 6.16 | 6.10 / 18.33 | 0.505 | 0 | - (Wh/istek: -) |
| Boşta (model yüklü) | 299 | 7.16 | 6.10 / 13.22 | 0.593 | 2325 | 0 (Wh/istek: -) |
| Tek kullanıcı sürekli | 399 | 21.00 | 6.10 / 45.46 | 2.327 | 2325 | 3 (Wh/istek: 0.7757) |
| 5 kullanıcı sürekli | 535 | 21.73 | 9.52 / 48.77 | 3.232 | 2325 | 9 (Wh/istek: 0.3591) |

## Özet

- Minimum güç: 6.10 W · Maksimum güç: 48.77 W (tüm kayıt)
- Boşta (model yüklü) ortalama: 7.16 W
- Aktif (yük altı) fazların ortalaması: 21.36 W

## Notlar

- "İstek sayısı" ve Wh/istek **hatalı istekleri de sayar** (`enerji_fazlar.json`): tek kullanıcı fazında 3 isteğin 1'i, 5 kullanıcı fazında 9 isteğin 8'i 180 sn zaman aşımıyla yanıtsız kaldı. Ölçülen Wh'nin başarılı isteğe bölümü: tek kullanıcı 2,327 / 2 = 1,16 Wh; 5 kullanıcı 3,232 / 1 = 3,23 Wh.
- Yük fazları 300 sn'den uzundur, çünkü son isteklerin bitmesi beklenir.
- Diğer ölçüm kayıtlarında daha yüksek anlık güç görüldü (yük testi 79,2 W; güvenlik testi 101,1 W).
- "Model yüklü değil" satırı 2026-12-13 tarihli ayrı ölçümdür.
