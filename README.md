# RafEtiket | Bulut maliyet hesaplayıcı

Bir çevrim içi mağaza, fotoğrafları için otomatik kategori önerisi alırsa aylık etiketleme gideri ne olur? RafEtiket bu ürün fikrinin maliyetini ve hangi hacimde kâra geçebileceğini hesaplar. Bir fotoğraf bir Label Detection işlemi ve bir satış sayılır. Simülasyon gerçek fotoğraf, bulut hesabı, API anahtarı veya ödeme gerektirmez.

## Masaüstü uygulaması

![RafEtiket masaüstü uygulamasında 50.000 istek senaryosu](arayuz.png)

Windows için hazırlanmış RafEtiket.exe dosyasını çift tıklayın. Python veya internet gerekmez. Uygulama paketleme sırasındaki fiyat tablosunu içerir. Kaynak koddan çalıştırmak için proje klasöründe aşağıdaki komutları kullanın.

```sh
python -m pip install -r requirements-gui.txt
python masaustu.py
python -m unittest -v arayuz_test
```

- Bir satırı seçin veya günlük hacmi girip **Hesapla** düğmesine basın. Enter da aynı işlemi yapar. Tam sayılarda binlik ayırıcı olarak nokta kullanabilirsiniz. Fiyatlarda virgül veya nokta ondalık ayırıcıdır.
- Gün sayısı, ücretsiz kota, standart fiyat, satış geliri ve sabit gider değiştirilebilir. İkinci ücretli kademenin sınırı ve fiyatı JSON dosyasından gelir. **Varsayılanlara dön** tüm alanları sıfırlar ve 50.000 istek örneğine döner.
- **Hesap detayı** ücretli istekleri kademelere ayırır. Turuncu işaret ilk pozitif aylık kârı gösterir. Fiyatları değiştirince ileride yeniden zarar oluşabilir. Grafik üzerinde gezerek farklı hacimlerin değerlerini okuyabilirsiniz.
- **CSV kaydet** dört örnekle birlikte özel senaryoyu, kullanılan fiyatları ve giderleri kaydeder. Excel için alan ayırıcı noktalı virgül, ondalık ayırıcı virgüldür. **PNG** seçilen grafiği kaydeder. Sunum denemeleri kendi seçtiğiniz dosyalara yazılır.
- **Resmî tarifeyi aç** dış tarayıcıda Google Cloud fiyat sayfasına gider. Hesaplar yerel olarak yapılır.

### Windows uygulamasını oluşturma

Python 3.12 ile temiz bir sanal ortamda proje kökünden çalıştırın. Kurulum gerektirmeyen uygulama dist klasörüne yazılır. JSON dosyasında kalıcı değişiklik yaparsanız uygulamayı yeniden paketleyin.

```powershell
python -m pip install -r requirements-gui.txt pyinstaller==6.22.3
python -m PyInstaller --onefile --windowed --name RafEtiket --icon rafetiket.ico --add-data "fiyatlar.json:." --exclude-module matplotlib masaustu.py
```

## Terminalden çalıştırma

Python 3.12 ile sınandı. Proje klasöründe terminal açıp aşağıdaki komutları çalıştırın. İlk kurulum için internet gerekir. Sonraki çalıştırmalar çevrim dışı yapılabilir.

```sh
python -m pip install -r requirements.txt
python hesapla.py
python -m unittest -v
```

[fiyatlar.json](fiyatlar.json) kodla aynı klasörde olmalıdır. Program her çalışmada [senaryo tablosunu](outputs/senaryolar.csv), [grafiği](outputs/maliyet.png) ve [beş cümlelik değerlendirmeyi](outputs/degerlendirme.md) yeniden yazar. CSV ayıracı virgül, ondalık işareti noktadır. PDF belgeleri teslim anındaki değerleri gösterir ve otomatik güncellenmez.

## Kaynak ve hesap

[Google Cloud Vision, Label Detection standart USD tarifesi](https://cloud.google.com/vision/pricing) 26 Aralık 2026 tarihinde kontrol edildi. Her kademenin kaynağı ve tarihi JSON dosyasında kayıtlıdır. Son eksik binlik blok, işlem sayısı oranında ücretlendirilir.

| Ay içindeki sıra | 1.000 işlem için USD | Tek işlem için USD |
|---|---:|---:|
| İlk 1.000 | 0 | 0 |
| 1.001 ile 5.000.000 arası | 1,50 | 0,0015 |
| 5.000.000 üzerindeki kısım | 1,00 | 0,001 |

Aylık adet N = günlük istek × 30. Standart adet = max(0, min(N, 5.000.000) − 1.000). İndirimli adet = max(0, N − 5.000.000). Her grubun adedi kendi birim fiyatıyla çarpılır ve sonuçlar toplanır.

Ücretsiz kota ayda bir kez düşülür. İlk ücret **aylık 1.001. istekte** başlar. Günde 33 istekle 990, 34 istekle 1.020 aylık işlem olur. İkinci durumda 20 işlem için 0,03 USD ödenir.

## Sonuçlar

İstek başına 0,003 USD gelir ve aylık 120 USD sabit gider eğitim amaçlı varsayımlardır. Kâr = satış geliri − API maliyeti − sabit gider. Tutarlar aylık USD cinsindendir.

| Günlük istek | Aylık istek | API | Toplam gider | Gelir | Kâr |
|---:|---:|---:|---:|---:|---:|
| 1.000 | 30.000 | 43,50 | 163,50 | 90 | −73,50 |
| 50.000 | 1.500.000 | 2.248,50 | 2.368,50 | 4.500 | 2.131,50 |
| 100.000 | 3.000.000 | 4.498,50 | 4.618,50 | 9.000 | 4.381,50 |
| 1.000.000 | 30.000.000 | 32.498,50 | 32.618,50 | 90.000 | 57.381,50 |

İlk ücretli kademede aylık kâr = 0,003 × N − 0,0015 × (N − 1.000) − 120. Bu ifade 79.000 işlemde sıfırdır. **İlk pozitif kâr 79.001 işlemde** görülür. Günde 2.633 istek ayda 78.990 ederken 2.634 istek 79.020 eder.

![Günlük istek hacmine göre aylık API maliyeti](outputs/maliyet.png)

## Sınırlılıklar

- Trafik her gün aynı, her ay 30 gün kabul edilir.
- Her çağrı satış sayılır. Yeniden denemeler ve ücretsiz kullanıcılar geliri değiştirebilir.
- Vergiler, ağ ve depolama giderleri kapsam dışındadır.
- Etiket doğruluğu, müşteri talebi ve satış fiyatı pilot çalışmayla doğrulanmamıştır.
- Terminaldeki kâr araması, birim gelir iki ücretli tarifeden de yüksekken çalışır. Farklı fiyat yapıları için algoritma gözden geçirilmelidir.

## Belgeler

[Akış şeması](akis_semasi.png) · [Proje raporu](rapor.pdf) · [İş modeli](is_modeli.pdf) · [Deneme notları](NOTLAR.md) · [Sunum provası](SUNUM.md) · [Çevrim dışı sonuç görseli](sunum_yedegi.png)
