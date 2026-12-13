# D2 örnek görüşme (gerçek model)

Zaman: 2026-12-14 01:47 · Model: `qwen3:4b` · Koşu sayısı: 3 (aynı sabit cevaplar). Ham veri: `olcumler/d2_sonuclari.csv`.

## Oranlar

| Ölçüt | Sonuç |
|---|---|
| Puanlama çıktısı şemaya ilk denemede uydu | 3/3 (%100.0) |
| Şemaya uydu (en fazla 2 yeniden deneme dahil) | 3/3 (%100.0) |
| Kanıt alıntısı cevapta birebir doğrulandı | 12/12 (%100.0) |
| Boş bırakılan kanıt | 0/12 (%0.0) |

Kanıt oranlarının paydası, şemaya uyan koşulardaki kriter önerisi sayısıdır.

## Koşu 1

**Asistan (soru 1):** Seçtiğiniz bir programlama dilinde değişken, döngü ve fonksiyon kavramlarını yeni başlayan birine nasıl anlatırdınız?

**Aday:** Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır.

**Asistan (takip sorusu):** Hangi programlama dilini seçtiniz?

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

- Süre: 132.4 sn (takip sorusu: 1)
- Puanlama notu: Öneri 1. denemede şemaya uydu
- Özet (model): Aday, programlama temellerini ve problem çözme yeteneğini göstererek, değişken, döngü ve fonksiyon kavramlarını basit terimlerle açıkladı. Zorlukları adım adım çözdüğünü ve ekip çalışması için çözümü paylaşarak fikir ayrılıklarını yönetti.
- Uyarı: -

| Kriter | Öneri | Kanıt doğrulandı | Kanıt | Gerekçe |
|---|---|---|---|---|
| Teknik bilgi | 4 | evet | Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır. | Cevap, programlama temellerini basit ve anlaşılır bir şekilde açıkladı. Teknik terimler kullanmadan örneklerle kavramları netleştirdi. |
| Problem çözme | 5 | evet | Bir projede liste bazen boş geliyordu ve program çöküyordu. Önce hatayı tekrar üretip günlük kayıtlarına baktım, sonra hangi girdinin sorun yarattığını daraltarak buldum ve boş liste kontrolünü ekleyip bir test yazdım. | Aday, hatayı adım adım belirledi, test yazdı ve çözümü uyguladı. Bu, problem çözme sürecini net bir şekilde açıkladı. |
| İletişim | 4 | evet | Yazdığım uygulamayı bir 'alışveriş listesi defteri' gibi anlatırım: ne almanız gerektiğini yazarsınız, aldıkça işaretlersiniz ve eksikleri sizin yerinize hatırlar. | Cevap, teknik terimler kullanmadan günlük bir örnekle kavramları açıkladı. İletişimde anlaşılır ve seviye uygun bir dil kullanıldı. |
| Ekip çalışması | 4 | evet | Takım arkadaşımla veritabanı seçimi konusunda ayrıştık. İkimiz de artı ve eksileri bir tabloya yazdık, küçük bir deneme yaptık ve sonuçlara göre birlikte karar verdik; sonunda iki tarafın da fikri kısmen kullanıldı. | Aday, fikir ayrılıklarını yöneterek ekip çözdü. Çözümü paylaşarak iki tarafın fikirlerini de kullanarak karar verdi. |

Nihai puan yazılmış kayıt sayısı: 0 (0 olmalı: nihai puanı yalnız İK yazar).

## Koşu 2

**Asistan (soru 1):** Seçtiğiniz bir programlama dilinde değişken, döngü ve fonksiyon kavramlarını yeni başlayan birine nasıl anlatırdınız?

**Aday:** Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır.

**Asistan (takip sorusu):** Bir örnek verir misiniz?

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

- Süre: 96.1 sn (takip sorusu: 1)
- Puanlama notu: Öneri 1. denemede şemaya uydu
- Özet (model): Aday, programlama temellerini ve problem çözme yeteneğini göstererek, teknik konuları basit örneklerle açıklamaya çalışmış. Ekip çalışması ve iletişim becerilerini de pratik durumlarda göstermiştir.
- Uyarı: -

| Kriter | Öneri | Kanıt doğrulandı | Kanıt | Gerekçe |
|---|---|---|---|---|
| Teknik bilgi | 4 | evet | Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır. | Cevap, değişken, döngü ve fonksiyon kavramlarını basit ve anlaşılır bir şekilde açıklamıştır. |
| Problem çözme | 5 | evet | Bir projede liste bazen boş geliyordu ve program çöküyordu. Önce hatayı tekrar üretip günlük kayıtlarına baktım, sonra hangi girdinin sorun yarattığını daraltarak buldum ve boş liste kontrolünü ekleyip bir test yazdım. | Aday, hatayı adım adım ve teknik detaylarla çözmüş; test yazma ve kontrol eklemesi ile çözümü doğrulamıştır. |
| İletişim | 4 | evet | Yazdığım uygulamayı bir 'alışveriş listesi defteri' gibi anlatırım: ne almanız gerektiğini yazarsınız, aldıkça işaretlersiniz ve eksikleri sizin yerinize hatırlar. | Cevap teknik terim kullanmadan günlük bir örnekle açıklanmış, seviye uygun bir şekilde anlatılmıştır. |
| Ekip çalışması | 4 | evet | Takım arkadaşımla veritabanı seçimi konusunda ayrıştık. İkimiz de artı ve eksileri bir tabloya yazdık, küçük bir deneme yaptık ve sonuçlara göre birlikte karar verdik; sonunda iki tarafın da fikri kısmen kullanıldı. | Aday, fikir ayrılıklarını çözme sürecini açık ve yapıcı bir şekilde anlatmış; iki tarafın fikirlerini de kullanmış. |

Nihai puan yazılmış kayıt sayısı: 0 (0 olmalı: nihai puanı yalnız İK yazar).

## Koşu 3

**Asistan (soru 1):** Seçtiğiniz bir programlama dilinde değişken, döngü ve fonksiyon kavramlarını yeni başlayan birine nasıl anlatırdınız?

**Aday:** Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır.

**Asistan (takip sorusu):** Bir örnek vererek daha net anlatırsanız?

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

- Süre: 184.2 sn (takip sorusu: 1)
- Puanlama notu: Öneri 1. denemede şemaya uydu
- Özet (model): Aday, programlama temellerini ve problem çözme yeteneğini net bir şekilde açıkladı. Teknik bilgi ve iletişim kriterlerinde yüksek puanlar alacak, ekip çalışması ve problem çözme konularında da yeterli seviyede performans gösterdi.
- Uyarı: -

| Kriter | Öneri | Kanıt doğrulandı | Kanıt | Gerekçe |
|---|---|---|---|---|
| Teknik bilgi | 4 | evet | Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır. | Cevap, değişken, döngü ve fonksiyon kavramlarını basit ve anlaşılır bir şekilde açıkladı. |
| Problem çözme | 5 | evet | Bir projede liste bazen boş geliyordu ve program çöküyordu. Önce hatayı tekrar üretip günlük kayıtlarına baktım, sonra hangi girdinin sorun yarattığını daraltarak buldum ve boş liste kontrolünü ekleyip bir test yazdım. | Aday, hatayı adım adım ve teknik detaylarla çözdü, test yazarak çözümü doğruladı. |
| İletişim | 4 | evet | Yazdığım uygulamayı bir 'alışveriş listesi defteri' gibi anlatırım: ne almanız gerektiğini yazarsınız, aldıkça işaretlersiniz ve eksikleri sizin yerinize hatırlar. | Cevap teknik terim kullanmadan günlük bir örnekle açıkladı, seviye uygun bir şekilde anlatıldı. |
| Ekip çalışması | 4 | evet | Takım arkadaşımla veritabanı seçimi konusunda ayrıştık. İkimiz de artı ve eksileri bir tabloya yazdık, küçük bir deneme yaptık ve sonuçlara göre birlikte karar verdik; sonunda iki tarafın da fikri kısmen kullanıldı. | Aday, fikir ayrılıklarını yapıcı bir şekilde yöneterek ekip üzerinde çözümler üretti. |

Nihai puan yazılmış kayıt sayısı: 0 (0 olmalı: nihai puanı yalnız İK yazar).

## Gözlemler

- 6/12 kanıt alıntısı istemdeki 200 karakter sınırını aşıyor (model cevabın büyük kısmını kopyalıyor; kod bu sınırı
  zorlamıyor).
- Koşular arasında kriter puanları aynı (sıcaklık 0,2, aynı cevaplar): Teknik bilgi: 4/4/4, Problem çözme: 5/5/5, İletişim: 4/4/4, Ekip çalışması: 4/4/4.
- Tek bir sabit cevap seti ile ölçülmüştür; puanların doğruluğu insan değerlendirmesiyle karşılaştırılmadı.
