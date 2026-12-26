# Deneme ve düzeltme notları

İlk çalıştırmada üç senaryonun maliyetleri terminale yazıldı, ancak grafik oluşturulurken program durdu.
Kademelerin aylık sınırlarını 30’a bölünce günlük ortalamalar float türüne dönüştü.
Python bu değerleri Decimal türündeki fiyatla doğrudan çarpamadığı için TypeError verdi.
Grafik için maliyeti tam aylık adetlerle hesaplayıp yalnızca yatay ekseni günlük ortalamaya çevirdim.
Tekrar çalıştırınca PNG dosyası oluştu, fakat ilk iki tutar çizgiye çok yakındı.
Etiketleri yukarı taşıyıp ilgili noktaya ince çizgiyle bağladım.
Ardından 5.000.000 ve 5.000.001 istek arasındaki maliyet farkının 0,001 USD olduğunu test ettim.
79.000 istekte kârın sıfır ve sonraki istekte 0,0015 USD çıktığını ayrıca doğruladım.
Bu küçük fark iki basamakta kaybolduğu için eşik testinde yuvarlanmamış değeri kullandım.
