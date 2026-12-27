"""RafEtiket: Bir fotoğraf, bir Label Detection isteği."""
import csv
import json
from decimal import Decimal
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
CIKTI = KLASOR / "outputs"
SENARYOLAR = [1_000, 50_000, 100_000, 1_000_000]

# JSON'daki ondalıkları doğrudan ondalık sayı olarak oku.
veri = json.loads((KLASOR / "fiyatlar.json").read_text(encoding="utf-8"), parse_float=Decimal)
GUN = veri["gun"]
ucretsiz, normal, indirimli = veri["kademeler"]
KOTA = ucretsiz["aylik_ust_sinir"]
SINIR = normal["aylik_ust_sinir"]
FIYAT = normal["birim_usd"]
INDIRIMLI = indirimli["birim_usd"]
GELIR = veri["varsayimlar"]["istek_geliri_usd"]
SABIT = veri["varsayimlar"]["aylik_sabit_usd"]


def aylik_maliyet(gunluk, birim_fiyat, ucretsiz_limit, gun=GUN):
    """İlk ücretli kademenin fiyatı ve ücretsiz kota parametredir."""
    if min(gunluk, birim_fiyat, ucretsiz_limit) < 0 or gun <= 0 or ucretsiz_limit > SINIR:
        raise ValueError("İstek, fiyat, kota veya gün sayısı geçersiz.")
    aylik = gunluk * gun
    standart_adet = max(0, min(aylik, SINIR) - ucretsiz_limit)
    indirimli_adet = max(0, aylik - SINIR)
    return standart_adet * Decimal(str(birim_fiyat)) + indirimli_adet * INDIRIMLI


def kar(aylik):
    # Toplam zaten aylık olduğu için tekrar 30 ile çarpmıyoruz.
    bulut = aylik_maliyet(aylik, FIYAT, KOTA, gun=1)
    return aylik * GELIR - bulut - SABIT


def ilk_kar():
    # Her ek satış kârı artırıyorsa ilk pozitif değeri ikili aramayla bul.
    if GELIR <= max(FIYAT, INDIRIMLI) or SABIT < 0:
        raise ValueError("Bu arama için gelir iki tarifeyi de aşmalı ve gider negatif olmamalı.")
    alt, ust = 0, 1
    while kar(ust) <= 0:
        ust *= 2
    while ust - alt > 1:
        orta = (alt + ust) // 2
        if kar(orta) > 0:
            ust = orta
        else:
            alt = orta
    return ust


def grafik():
    import matplotlib
    matplotlib.use("Agg")  # Ekran açmadan PNG üret.
    import matplotlib.pyplot as plt

    # Kırılma noktalarını eklemek doğrusal parçaları çizmek için yeterli.
    aylar = sorted({0, KOTA, SINIR} | {n * GUN for n in SENARYOLAR})
    x = [adet / GUN for adet in aylar]
    y = [float(aylik_maliyet(n, FIYAT, KOTA, gun=1)) for n in aylar]
    fig, ax = plt.subplots(figsize=(10, 4.4), layout="constrained")
    ax.plot(x, y, color="#00786e", linewidth=3)
    ax.fill_between(x, y, color="#e0f4ef")
    ax.axvline(SINIR / GUN, color="#b54c21", linestyle="--")
    ax.text(SINIR / GUN, max(y) * 0.87, "  İndirim başlar", color="#a2431a")
    for n in SENARYOLAR:
        tutar = aylik_maliyet(n, FIYAT, KOTA)
        ax.scatter(n, float(tutar), color="#143352", zorder=3)
        etiket = f"{tutar:.2f}".replace(".", ",") + " USD"
        ax.annotate(etiket, (n, float(tutar)), xytext=(0, 72 if n == 50_000 else (10 if n == max(x) else 26)),
                    textcoords="offset points", ha="right" if n == max(x) else "center",
                    arrowprops={"arrowstyle": "-", "color": "#567080"})
    ax.set_xlim(-90000, max(x)*1.05)
    ax.set(xlabel="Günlük istek (bin)", ylabel="Aylık API maliyeti (USD)", ylim=(0, max(y)*1.16))
    ax.xaxis.set_major_formatter(lambda deger, konum: f"{deger / 1000:g}")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
    fig.savefig(CIKTI / "maliyet.png", dpi=180)
    plt.close(fig)


def main():
    CIKTI.mkdir(exist_ok=True)
    with (CIKTI / "senaryolar.csv").open("w", newline="", encoding="utf-8-sig") as dosya:
        yaz = csv.writer(dosya)
        yaz.writerow(["gunluk_istek", "aylik_istek", "ucretli_istek", "api_usd",
                      "sabit_usd", "toplam_gider_usd", "gelir_usd", "kar_usd"])
        print("İstek/gün | API (USD/ay) | Kâr (USD/ay)")
        for n in SENARYOLAR:
            adet = n * GUN
            api = aylik_maliyet(n, FIYAT, KOTA)
            yaz.writerow([n, adet, max(0, adet - KOTA), api, SABIT, api + SABIT,
                          adet * GELIR, kar(adet)])
            print(f"{n:9} | {api:12.2f} | {kar(adet):12.2f}")

    esik = ilk_kar()
    gunluk_kar = (esik + GUN - 1) // GUN  # Yukarı yuvarla.
    metin = (
        f"Her fotoğrafa tek etiketleme işlemi uygulandığında aylık ilk {KOTA} istek ücretsizdir.\n"
        f"İlk ücret ayın {KOTA + 1} numaralı isteğinde oluşur ve sabit trafikte bunun için günde en az {KOTA // GUN + 1} istek gerekir.\n"
        f"Ayda {SINIR} isteği aşan bölümde birim maliyet düştüğü için grafiğin eğimi azalır.\n"
        f"İstek başına {GELIR} USD gelir ve ayda {SABIT} USD sabit gider varsayımıyla ilk pozitif kâr {esik} aylık istekte oluşur.\n"
        f"Bu nedenle {GUN} günlük ayda sabit trafikle günde en az {gunluk_kar} satış gerekir ve ek giderler bu eşiği yükseltebilir.\n"
    )
    print(metin)
    (CIKTI / "degerlendirme.md").write_text(metin, encoding="utf-8")
    grafik()


if __name__ == "__main__":
    main()
