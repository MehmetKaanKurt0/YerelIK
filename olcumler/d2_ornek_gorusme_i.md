# D2 örnek görüşme (gerçek model)

Zaman: 2026-12-15 02:59 · Model: `qwen3:4b-instruct-2507-q4_K_M` · Koşu sayısı: 1 (aynı sabit cevaplar). Ham veri: `olcumler/d2_sonuclari_i.csv`.

## Oranlar

| Ölçüt | Sonuç |
|---|---|
| Puanlama çıktısı şemaya ilk denemede uydu | 1/1 (%100.0) |
| Şemaya uydu (en fazla 2 yeniden deneme dahil) | 1/1 (%100.0) |
| Kanıt alıntısı cevapta birebir doğrulandı | 4/4 (%100.0) |
| Boş bırakılan kanıt | 0/4 (%0.0) |

Kanıt oranlarının paydası, şemaya uyan koşulardaki kriter önerisi sayısıdır.

## Koşu 1

**Asistan (soru 1):** Seçtiğiniz bir programlama dilinde değişken, döngü ve fonksiyon kavramlarını yeni başlayan birine nasıl anlatırdınız?

**Aday:** Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır.

**Asistan (takip sorusu):** Bu kavramları yeni başlayan birine anlarken nasıl örnekler kullanırdınız?

**Aday:** Örneğin küçük bir veri kümesinde bunu denemiş ve sonucu karşılaştırmıştım.

**Asistan (soru 2):** Daha önce karşılaştığınız zor bir hatayı (bug) nasıl bulup çözdüğünüzü adım adım anlatır mısınız?

**Aday:** Bir projede liste bazen boş geliyordu ve program çöküyordu. Önce hatayı tekrar üretip günlük kayıtlarına baktım, sonra hangi girdinin sorun yarattığını daraltarak buldum ve boş liste kontrolünü ekleyip bir test yazdım.

**Asistan (soru 3):** Bir liste içindeki tekrar eden elemanları bulmak için nasıl bir yaklaşım izlerdiniz? Neden bu yaklaşımı seçerdiniz?

**Aday:** Elemanları bir sözlükte sayardım; böylece liste üzerinde tek geçişte, doğrusal sürede tekrar edenleri bulurum. İç içe iki döngü de çalışır ama büyük listelerde çok yavaş kalır, bu yüzden sözlüğü tercih ederim.

**Asistan (soru 4):** Yazdığınız bir yazılımın ne işe yaradığını teknik bilgisi olmayan birine nasıl anlatırdınız?

**Aday:** Yazdığım uygulamayı bir 'alışveriş listesi defteri' gibi anlatırım: ne almanız gerektiğini yazarsınız, aldıkça işaretlersiniz ve eksikleri sizin yerinize hatırlar. Teknik terim kullanmadan günlük bir örnekle açıklamaya çalışırım.

**Asistan (soru 5):** Ekipte bir arkadaşınızla fikir ayrılığı yaşadığınız bir durumu ve nasıl çözdüğünüzü anlatır mısınız?

**Aday:** Takım arkadaşımla veritabanı seçimi konusunda ayrıştık. İkimiz de artı ve eksileri bir tabloya yazdık, küçük bir deneme yaptık ve sonuçlara göre birlikte karar verdik; sonunda iki tarafın da fikri kısmen kullanıldı.

### Sonuç

- Süre: 35.5 sn (takip sorusu: 1)
- Puanlama notu: Öneri 1. denemede şemaya uydu
- Özet (model): Aday, programlama temellerini ve problem çözme süreçlerini anlaşılır örneklerle açıklar. İletişim ve ekip çalışması konularında pratik ve işbirliği odaklı örnekler sunar.
- Uyarı: -

| Kriter | Öneri | Kanıt doğrulandı | Kanıt | Gerekçe |
|---|---|---|---|---|
| Teknik bilgi | 4 | evet | Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır. | Cevap kavramları doğru ve anlaşılır bir şekilde tanımlar ama örneklerin detaylı olması eksik. |
| Problem çözme | 5 | evet | Bir projede liste bazen boş geliyordu ve program çöküyordu. Önce hatayı tekrar üretip günlük kayıtlarına baktım, sonra hangi girdinin sorun yarattığını daraltarak buldum ve boş liste kontrolünü ekleyip bir test yazdım. | Adım adım, mantıklı ve sistemli bir süreç izler; hatayı bulma ve çözüm süreci net ve teknik olarak doğru. |
| İletişim | 5 | evet | Yazdığım uygulamayı bir 'alışveriş listesi defteri' gibi anlatırım: ne almanız gerektiğini yazarsınız, aldıkça işaretlersiniz ve eksikleri sizin yerinize hatırlar. Teknik terim kullanmadan günlük bir örnekle açıklamaya çalışırım. | Teknik bilgisi olmayan birine günlük bir örnekle, anlaşılır ve seviyesine uygun bir şekilde anlatır. |
| Ekip çalışması | 4 | evet | Takım arkadaşımla veritabanı seçimi konusunda ayrıştık. İkimiz de artı ve eksileri bir tabloya yazdık, küçük bir deneme yaptık ve sonuçlara göre birlikte karar verdik; sonunda iki tarafın da fikri kısmen kullanıldı. | Fikir ayrılığını fark edip, deneme yaparak birlikte çözüm üretir; fakat süreçte daha yapıcı bir yönetme vurgusu eksik. |

Nihai puan yazılmış kayıt sayısı: 0 (0 olmalı: nihai puanı yalnız İK yazar).
