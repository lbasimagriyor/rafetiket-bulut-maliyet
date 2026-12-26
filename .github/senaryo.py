"""27 Aralık ek senaryosunu yalnızca beklenen sürüme uygula."""
from pathlib import Path


def degistir(dosya, eski, yeni):
    yol = Path(dosya)
    metin = yol.read_text(encoding="utf-8")
    if metin.count(eski) != 1:
        raise ValueError(f"{dosya} değişmiş. Elle kontrol gerekiyor.")
    yol.write_text(metin.replace(eski, yeni), encoding="utf-8")


degistir("hesapla.py", "[1_000, 100_000, 1_000_000]",
         "[1_000, 50_000, 100_000, 1_000_000]")
degistir("hesapla.py", "xytext=(0, 10 if n == max(x) else 26)",
         "xytext=(0, 72 if n == 50_000 else (10 if n == max(x) else 26))")
degistir("test_hesapla.py", '(1000, "43.5"),', '(1000, "43.5"), (50000, "2248.5"),')
degistir("README.md", "| 100.000 | 3.000.000 |",
         "| 50.000 | 1.500.000 | 2.248,50 | 2.368,50 | 4.500 | 2.131,50 |\n"
         "| 100.000 | 3.000.000 |")
