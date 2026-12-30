"""Çalıştırma komutu: python -m unittest arayuz_test"""
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from masaustu import QApplication, Window, QFileDialog, STYLE, h


class ArayuzTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.w = Window()
        self.addCleanup(self.w.close)

    def test_satirlar(self):
        for i, n in enumerate(h.SENARYOLAR):
            self.w.table.cellClicked.emit(i, 0)
            self.assertEqual(self.w.chart.daily, n)
            self.assertEqual(self.w.model.row(n)[-1], h.kar(n * h.GUN))
            self.assertEqual(self.w.first, h.ilk_kar())

    def test_kota(self):
        self.w.inputs[0].setText("1.000")
        self.w.inputs[2].setText("2000")
        self.w.inputs[0].returnPressed.emit()
        self.assertEqual(self.w.model.row(1000)[2], Decimal("42"))

    def test_gelirsiz(self):
        self.w.inputs[4].setText("0")
        self.assertTrue(self.w.calculate())
        self.assertIsNone(self.w.first)

    def test_hata(self):
        for i, val in [(0, "-10"), (1, "32"), (2, "5000001"), (3, "abc")]:
            self.w.reset()
            self.w.inputs[i].setText(val)
            self.assertFalse(self.w.calculate())

    def test_kaydet(self):
        with TemporaryDirectory() as directory:
            for ext, action in [("csv", self.w.save_csv), ("png", self.w.save_png)]:
                dest = Path(directory) / ("deneme." + ext)
                with patch.object(QFileDialog, "getSaveFileName", return_value=(str(dest), "")):
                    action()
                if ext == "csv":
                    self.assertIn("2131,5000", dest.read_text(encoding="utf-8-sig"))
                else:
                    self.assertTrue(dest.read_bytes().startswith(b"\x89PNG"))
