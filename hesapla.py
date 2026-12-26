"""RafEtiket: Bir fotoğraf, bir Label Detection isteği."""
import csv
import json
from decimal import Decimal
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
CIKTI = KLASOR / "outputs"
SENARYOLAR = [1_000, 100_000, 1_000_000]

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
