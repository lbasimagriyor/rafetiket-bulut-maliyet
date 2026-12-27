import unittest
from decimal import Decimal
from hesapla import aylik_maliyet, ilk_kar, kar, FIYAT, KOTA


class TarifeTesti(unittest.TestCase):
    # Beklentiler, teslim edilen fiyatlar.json sürümü için geçerli.
    def test_kota(self):
        for n in [0, 999, 1000]:
            self.assertEqual(aylik_maliyet(n, FIYAT, KOTA, 1), 0)
        self.assertEqual(aylik_maliyet(1001, FIYAT, KOTA, 1), Decimal("0.0015"))

    def test_indirim(self):
        self.assertEqual(aylik_maliyet(5000000, FIYAT, KOTA, 1), Decimal("7498.5"))
        self.assertEqual(aylik_maliyet(5000001, FIYAT, KOTA, 1), Decimal("7498.501"))

    def test_senaryolar(self):
        for n, tutar in [(1000, "43.5"), (50000, "2248.5"), (100000, "4498.5"), (1000000, "32498.5")]:
            self.assertEqual(aylik_maliyet(n, FIYAT, KOTA), Decimal(tutar))

    def test_kar(self):
        self.assertEqual(ilk_kar(), 79001)
        self.assertEqual(kar(79000), 0)
        self.assertEqual(kar(79001), Decimal("0.0015"))
        self.assertLess(kar(2633 * 30), 0)
        self.assertGreater(kar(2634 * 30), 0)

    def test_canli_degisiklik(self):
        self.assertEqual(aylik_maliyet(1000, FIYAT, 2000), 42)

    def test_negatif(self):
        with self.assertRaises(ValueError):
            aylik_maliyet(-1, FIYAT, KOTA)
