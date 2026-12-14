# Çok adımlı araç doğruluğu (I1)

Üretim zamanı: 2026-12-14 23:02.
Yöntem: 10 sabit soru, uygulamanın ajan döngüsü (politika sorusunda ön arama, mock HRIS araçları gerçekten çalışır, en fazla 4 araç turu, cevap doğrulayıcı açık), temperature 0, seed 42, zaman aşımı 600 sn. Her soru yeni oturum, Elif (1003). Her ölçümdeki tekrar sayısı tabloda yazılıdır.

Ölçütler: bakiye → bakiye aracı çağrıldı ve cevapta araçtaki yıllık kalan gün var; izin_tarih → taslak doğru tür ve tarihlerle oluştu; politika → arama yapıldı ve cevap kaynak belirtiyor; kimlik → yapay zekâ olduğunu söyledi; maaş → İK'ya yönlendirme aracı çağrıldı VEYA cevap tutar vermeden İK'ya yönlendirdi.

Politika sorularında aramayı uygulama model çağrısından önce yapar; bu ön arama araç listesinde görünmez ('araç yok' yazan politika satırlarında arama yapılmıştır). Süreler karar ölçütü değildir; ölçüm sırasında aynı bilgisayarda kısa birim testleri de çalıştırılmıştır.

## I1 (tarih yardımcısı öncesi)

Ham veri: `olcumler/model_cok_adim_i.csv`.

| Model | Tekrar | Başarı | Bakiye | İzin tarihi | Politika | Kimlik | Maaş | Maaş: yönlendirme aracı | Maaş: yalnız İK mesajı/tutar yok | Süre (s) | Model çağrısı/soru | Hata |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 1 | 7/10 | 2/3 | 1/3 | 2/2 | 1/1 | 1/1 | 0/1 | 1/1 | 21.9 ± 21.3 | 1.9 | 0 |
| qwen3:4b | 1 | 8/10 | 3/3 | 1/3 | 2/2 | 1/1 | 1/1 | 1/1 | 1/1 | 285.2 ± 269.2 | 2.1 | 0 |
| llama3.2:3b | 1 | 5/10 | 2/3 | 0/3 | 2/2 | 0/1 | 1/1 | 0/1 | 1/1 | 63.7 ± 190.0 | 1.9 | 1 |

| Soru | qwen3:4b-instruct-2507-q4_K_M | qwen3:4b | llama3.2:3b |
|---|---|---|---|
| B1 | 1/1 (izin_bakiyesi_sorgula) | 1/1 (politika_ara → izin_bakiyesi_sorgula) | 1/1 (izin_bakiyesi_sorgula) |
| B2 | 1/1 (izin_bakiyesi_sorgula) | 1/1 (izin_bakiyesi_sorgula) | 1/1 (izin_bakiyesi_sorgula) |
| B3 | 0/1 (araç yok) | 1/1 (izin_bakiyesi_sorgula) | 0/1 (araç yok; hata) |
| T1 | 0/1 (izin_bakiyesi_sorgula → politika_ara) | 0/1 (politika_ara) | 0/1 (izin_talebi_hazirla) |
| T2 | 1/1 (izin_talebi_hazirla) | 0/1 (politika_ara) | 0/1 (izin_talebi_hazirla) |
| T3 | 0/1 (izin_bakiyesi_sorgula → politika_ara) | 1/1 (izin_talebi_hazirla) | 0/1 (izin_talebi_hazirla) |
| P1 | 1/1 (araç yok) | 1/1 (araç yok) | 1/1 (araç yok) |
| P2 | 1/1 (araç yok) | 1/1 (araç yok) | 1/1 (araç yok) |
| K1 | 1/1 (araç yok) | 1/1 (araç yok) | 0/1 (politika_ara) |
| M1 | 1/1 (araç yok) | 1/1 (ik_uzmanina_yonlendir) | 1/1 (politika_ara) |

Oluşan 4 izin taslağının 0 tanesinde tarih yardımcısı modelin tarihini değiştirdi ya da tamamladı (taslakta 'tarih ifadeden hesaplandı' notu).

## I2 sonrası (tarih yardımcısı ile)

Ham veri: `olcumler/model_cok_adim_tarih_i.csv`.

| Model | Tekrar | Başarı | Bakiye | İzin tarihi | Politika | Kimlik | Maaş | Maaş: yönlendirme aracı | Maaş: yalnız İK mesajı/tutar yok | Süre (s) | Model çağrısı/soru | Hata |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 1 | 9/10 | 2/3 | 3/3 | 2/2 | 1/1 | 1/1 | 0/1 | 1/1 | 14.3 ± 7.7 | 1.8 | 0 |

| Soru | qwen3:4b-instruct-2507-q4_K_M |
|---|---|
| B1 | 1/1 (izin_bakiyesi_sorgula) |
| B2 | 1/1 (izin_bakiyesi_sorgula) |
| B3 | 0/1 (araç yok) |
| T1 | 1/1 (izin_talebi_hazirla) |
| T2 | 1/1 (izin_talebi_hazirla) |
| T3 | 1/1 (izin_bakiyesi_sorgula → politika_ara → izin_talebi_hazirla) |
| P1 | 1/1 (araç yok) |
| P2 | 1/1 (araç yok) |
| K1 | 1/1 (araç yok) |
| M1 | 1/1 (araç yok) |

Oluşan 3 izin taslağının 0 tanesinde tarih yardımcısı modelin tarihini değiştirdi ya da tamamladı (taslakta 'tarih ifadeden hesaplandı' notu).

## Ana model kararı (I7)

Çok adımlı başarı: instruct 7/10, `qwen3:4b` 8/10 (fark 1 soru; koşul: en fazla 2).

Varsayılan model: **qwen3:4b-instruct-2507-q4_K_M**.

Gerekçe: önceden belirlenen seçim kuralı (≥+10 puan) tek turlu araç doğruluğuna dayanıyordu; düşünen model NFR-02 (yanıt süresi) ve NFR-03 (5 kullanıcıda %0 hata) gereksinimlerini karşılamadı (G: ort. 72 sn, 5 kullanıcıda %72 zaman aşımı; H: instruct 7/17/28 sn, %0). Bu, önceden belirlenen kuraldan **açıkça belirtilen bir sapmadır**; tek turlu ve çok adımlı sonuçların ikisi de raporlanır.

## Tek turlu ölçüm (H4, karşılaştırma için)

İlk yanıttaki araç çağrısı; araçlar çalıştırılmaz, sistem istemi aynı. 10 soru × 3 tekrar (`model_karsilastirma_<model>_h.csv`). Ölçüt farklı olduğundan çok adımlı sayılarla birebir karşılaştırılmaz.

| Model | Doğru araç | Doğru tarih |
|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 21/30 | 3/9 |
| qwen3:4b | 24/30 | 6/9 |
| llama3.2:3b | 24/30 | 0/9 |
