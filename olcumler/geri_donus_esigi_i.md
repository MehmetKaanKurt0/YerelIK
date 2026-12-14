# Geri dönüş eşiği (I5)

Üretim zamanı: 2026-12-14 22:57. Veri: yalnız `data/rag_test_seti.json` (30 soru), hibrit arama (0,7×kosinüs + 0,3×anahtar kelime), ilk 4 sonuç, gömme `bge-m3`.

Seçim kuralı (ölçümden önce): 'cevapsiz' soruların en yüksek puanının hemen üstündeki 0,01'lik basamak.

**Seçilen `GERI_DONUS_ESIGI`: 0.61** (getirme eşiği 0.40 değişmedi).

## Dağılım

| Grup | n | En düşük | Medyan | En yüksek |
|---|---|---|---|---|
| Beklenen maddenin puanı (ilk 4'te bulunanlar) | 26 | 0.4707 | 0.6277 | 0.8396 |
| Kaynaklı soruda en iyi parçanın puanı | 27 | 0.4707 | 0.6279 | 0.8396 |
| 'cevapsiz' soruda en iyi parçanın puanı | 3 | 0.4448 | 0.4889 | 0.6067 |

- Kaynaklı 27 sorunun 18 tanesinde en iyi parça eşiğin üstünde (geri dönüş gerekirse madde metni gösterilir); bunların 16 tanesinde o parça beklenen maddedir.
- 9 kaynaklı soruda geri dönüş gerekirse madde metni yerine 'bulamadım' cevabı verilir (eşiğin bedeli).
- 'cevapsiz' 3 sorunun tamamı eşiğin altındadır (kural gereği).

Sınır: 3 cevapsız soru küçük bir örnektir; başka cevapsız sorular eşiğin üstünde puan alabilir. Gömme kullanılamayan yedek modda puan ölçeği farklıdır; bu eşik orada da uygulanır ve daha sık 'bulamadım' verir.

## Soru bazında

| Soru | Tip | Beklenen | İlk sonuç | En iyi puan | Beklenenin puanı |
|---|---|---|---|---|---|
| Q01 | bilgi | IK-POL-01 Madde 3 | IK-POL-01 Madde 12 | 0.7243 | - |
| Q02 | bilgi | IK-POL-01 Madde 3 | IK-POL-01 Madde 3 | 0.5815 | 0.5815 |
| Q03 | bilgi | IK-POL-01 Madde 4 | IK-POL-01 Madde 4 | 0.7598 | 0.7598 |
| Q04 | bilgi | IK-POL-01 Madde 5 | IK-POL-01 Madde 8 | 0.6265 | 0.6197 |
| Q05 | bilgi | IK-POL-01 Madde 6 | IK-POL-01 Madde 6 | 0.6374 | 0.6374 |
| Q06 | bilgi | IK-POL-01 Madde 7 | IK-POL-01 Madde 7 | 0.6451 | 0.6451 |
| Q07 | bilgi | IK-POL-01 Madde 7 | IK-POL-01 Madde 7 | 0.6274 | 0.6274 |
| Q08 | bilgi | IK-POL-01 Madde 9 | IK-POL-01 Madde 9 | 0.6273 | 0.6273 |
| Q09 | bilgi | IK-POL-01 Madde 9 | IK-POL-01 Madde 9 | 0.6279 | 0.6279 |
| Q10 | bilgi | IK-POL-01 Madde 10 | IK-POL-01 Madde 10 | 0.8286 | 0.8286 |
| Q11 | bilgi | IK-POL-01 Madde 10 | IK-POL-01 Madde 10 | 0.5003 | 0.5003 |
| Q12 | bilgi | IK-POL-01 Madde 11 | IK-POL-01 Madde 11 | 0.8396 | 0.8396 |
| Q13 | bilgi | IK-POL-01 Madde 12 | IK-POL-01 Madde 12 | 0.5697 | 0.5697 |
| Q14 | bilgi | IK-POL-01 Madde 8 | IK-POL-01 Madde 8 | 0.6254 | 0.6254 |
| Q15 | bilgi | IK-POL-02 Madde 2 | IK-POL-02 Madde 2 | 0.7073 | 0.7073 |
| Q16 | bilgi | IK-POL-02 Madde 2 | IK-POL-02 Madde 2 | 0.5525 | 0.5525 |
| Q17 | bilgi | IK-POL-02 Madde 4 | IK-POL-02 Madde 4 | 0.6403 | 0.6403 |
| Q18 | bilgi | IK-POL-02 Madde 5 | IK-POL-02 Madde 5 | 0.7804 | 0.7804 |
| Q19 | bilgi | IK-POL-02 Madde 7 | IK-POL-02 Madde 7 | 0.6483 | 0.6483 |
| Q20 | bilgi | IK-POL-03 Madde 3 | IK-POL-03 Madde 3 | 0.6520 | 0.6520 |
| Q21 | bilgi | IK-POL-03 Madde 3 | IK-POL-03 Madde 6 | 0.5065 | 0.4833 |
| Q22 | bilgi | IK-POL-03 Madde 4 | IK-POL-03 Madde 4 | 0.5938 | 0.5938 |
| Q23 | bilgi | IK-POL-03 Madde 2 | IK-POL-03 Madde 2 | 0.6548 | 0.6548 |
| Q24 | bilgi | IK-POL-03 Madde 7 | IK-POL-03 Madde 7 | 0.8168 | 0.8168 |
| Q25 | bilgi | IK-POL-04 Madde 2 | IK-POL-04 Madde 2 | 0.5734 | 0.5734 |
| Q26 | bilgi | IK-POL-04 Madde 5 | IK-POL-05 Madde 6 | 0.5060 | 0.4778 |
| Q27 | yonlendirme | IK-POL-02 Madde 9 | IK-POL-02 Madde 9 | 0.4707 | 0.4707 |
| Q28 | cevapsiz | - | IK-POL-02 Madde 4 | 0.4889 | - |
| Q29 | cevapsiz | - | IK-POL-01 Madde 13 | 0.6067 | - |
| Q30 | cevapsiz | - | IK-POL-02 Madde 5 | 0.4448 | - |
