# Beş dakikalık sunum provası

## 0–1 dakika | Canlı çalıştırma

Terminali proje klasöründe aç. Önceden bağımlılıkları kur. `python hesapla.py` çalıştır ve CSV’yi aç. Günde 1.000 fotoğrafın ayda 30.000 işlem ettiğini anlat. Kotayı bir kez çıkarıp 29.000 × 0,0015 = 43,50 USD hesabını göster. Toplam giderin neden 163,50 USD olduğunu açıkla.

## 1–2 dakika | Akış ve yorum

[Şemayı](akis_semasi.png) aç. Her fotoğrafa tek özellik uygulandığını söyle. [Grafikte](outputs/maliyet.png) eğimin değiştiği noktayı göster. 30 milyon işlemin son 25 milyonu indirimlidir. İndirim olmasaydı maliyet 44.998,50 USD olurdu. Aradaki fark 12.500 USD’dir.

## 2–5 dakika | Canlı değişiklik ve sorular

Önce tahmin et, sonra dene. Aşağıdaki komutlarda fiyat dosyası ve kayıtlı çıktılar korunur.

```sh
python -c "from hesapla import aylik_maliyet, FIYAT; print(aylik_maliyet(1000, FIYAT, 2000))"
python -c "from hesapla import kar; print(kar(2633*30), kar(2634*30))"
```

- Kota 2.000 olursa 1.000 işlem daha ücretsiz olur. Aylık API maliyeti 1,50 USD düşerek 42 USD’ye iner.
- Günde 2.633 ve 2.634 istek için aylık kâr sırasıyla −0,015 ve +0,030 USD olur.
- Kodda SENARYOLAR listesindeki ilk sayıyı 2_000 yaparsan aylık 59.000 ücretli istek ve 88,50 USD API gideri beklersin. Denemeden sonra ilk sayıyı geri alıp programı yeniden çalıştır.

## Kod okuma rehberi

| Bölüm | Ne işe yarıyor? |
|---|---|
| Path ve __file__ | Programın bulunduğu klasörü bulur. Terminalin konumu değişse de JSON okunur. |
| json.loads ve parse_float | Fiyatları ondalık olarak okur. Para hesabında ikili kayan nokta hatalarını önler. |
| ucretsiz, normal, indirimli | JSON listesindeki üç kademeyi sırayla değişkenlere atar. |
| min ve max | Standart adedi üst sınırda durdurur. Ücretsiz kotanın altında negatif ücret çıkmasını önler. |
| gun=1 | Zaten aylık olan sayıyı yeniden 30 ile çarpmayı önler. |
| ust *= 2 | Kâr pozitif olana kadar arama alanını büyütür. |
| // ve ikili arama | Orta sayıyı tam sayı olarak bulur. Kâr pozitifse üst, aksi durumda alt sınırı günceller. Aralarında tek adım kalınca üst sınır ilk kârlı adettir. |
| (esik + GUN - 1) // GUN | Kesirli günlük ihtiyacı bir üst tam sayıya yuvarlar. |
| sorted ve küme birleşimi | Kırılma noktalarını ve senaryoları tekilleştirip küçükten büyüğe dizer. |
| Agg, plot ve savefig | Pencere açmadan grafiği çizer ve diske kaydeder. Eksen biçimlendiricisi sayıyı bine böler. |
| with ve writerow | CSV dosyasına satır ekler ve işlem bittiğinde dosyayı kapatır. |
| if __name__ | Dosya doğrudan çalıştırılınca main çağrılır. Testlerin içe aktarması çıktıların üzerine yazmaz. |

Program açılmazsa [sonuç görselini](sunum_yedegi.png) ve raporu kullan. Sunumdan önce altı testi çalıştır ve formülleri koda bakmadan bir örnek üzerinde açıkla.
