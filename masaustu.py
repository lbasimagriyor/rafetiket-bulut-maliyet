"""RafEtiket masaüstü uygulaması. Tarife hesabı hesapla.py ile ortaktır."""
import csv
import sys
import re
from decimal import Decimal as D
from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QPointF, QUrl
from PySide6.QtGui import (QColor, QPainter, QPen, QPainterPath, QLinearGradient,
                           QFont, QIcon, QPixmap, QDesktopServices)
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QVBoxLayout,
    QLabel, QWidget, QLineEdit, QPushButton, QFileDialog, QMessageBox, QScrollArea,
    QHeaderView, QTableWidget, QTableWidgetItem, QAbstractItemView, QToolTip)

import hesapla as h

INK, MUTED = "#142542", "#5D6F89"
PURPLE, TEAL, RED = "#624CE3", "#007D68", "#C93C55"
ALIGN = Qt.AlignmentFlag
CENTER = ALIGN.AlignCenter
POINTER = Qt.CursorShape.PointingHandCursor


def tr(n, digits=0):
    return f"{n:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def money(n):
    return tr(n, 6 if 0 < abs(n) < D("0.005") else 2) + " $"


def read_number(value, integer=False):
    value = value.strip()
    if integer and re.fullmatch(r"[0-9]{1,3}(\.[0-9]{3})+", value):
        value = value.replace(".", "")
    pattern = r"[0-9]+" if integer else r"[0-9]+([,.][0-9]{1,6})?"
    if not re.fullmatch(pattern, value):
        raise ValueError("Pozitif tam sayı veya 0 girin." if integer else
                         "En fazla 6 ondalık basamak kullanın.")
    return int(value) if integer else D(value.replace(",", "."))


class Model:
    def __init__(self, days, quota, price, sale, fixed):
        self.days, self.quota, self.price = days, quota, price
        self.sale, self.fixed = sale, fixed

    def row(self, daily):
        n = daily * self.days
        api = h.aylik_maliyet(daily, self.price, self.quota, self.days)
        cost = api + self.fixed
        revenue = n * self.sale
        return daily, n, api, cost, revenue, revenue - cost

    def first_profit(self):
        # Her kademede kâr doğrusal. Tam başabaş değerinden sonraki ilk tam sayıyı bul.
        start, profit = 0, -self.fixed
        for end, rate in [(self.quota, 0), (h.SINIR, self.price), (None, h.INDIRIMLI)]:
            margin = self.sale - rate
            if margin > 0:
                count = int((-profit) // margin) + 1
                if end is None or start + count <= end:
                    return start + count
            if end is None:
                return None
            profit += (end - start) * margin
            start = end


def export_csv(path, model, days_list):
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file, delimiter=";")
        out.writerow(["Günlük istek", "Aylık istek", "API (USD)", "Toplam gider (USD)",
                      "Gelir (USD)", "Kâr (USD)", "Gün", "Ücretsiz kota", "Standart USD",
                      "İndirimli USD", "Satış USD", "Sabit gider USD"])
        for n in days_list:
            row = (*model.row(n), model.days, model.quota, model.price, h.INDIRIMLI,
                   model.sale, model.fixed)
            out.writerow([format(v, "f").replace(".", ",") if isinstance(v, D) else v for v in row])


def font(px, bold=False):
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return f


def label(s, size=14, color=INK, bold=False):
    w = QLabel(s)
    w.setFont(font(size, bold))
    w.setStyleSheet(f"color:{color};background:transparent;border:none")
    return w


def layout(parent=None, horizontal=False, pad=0, gap=0):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    box.setContentsMargins(*((pad,)*4 if isinstance(pad, int) else pad))
    box.setSpacing(gap)
    return box


def button(s, kind="soft"):
    b = QPushButton(s)
    b.setProperty("kind", kind)
    b.setCursor(POINTER)
    b.setMinimumHeight(36)
    return b


def panel():
    frame = QFrame()
    frame.setObjectName("panel")
    return frame


def logo():
    pic = QPixmap(128, 128)
    pic.fill(Qt.GlobalColor.transparent)
    p = QPainter(pic)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#53E6C3"))
    p.drawRoundedRect(QRectF(0, 0, 128, 128), 34, 34)
    for y in (80, 60, 40):
        path = QPainterPath(QPointF(20, y))
        for x, yy in [(64, y-21), (108, y), (64, y+21)]:
            path.lineTo(x, yy)
        path.closeSubpath()
        p.setPen(QPen(QColor("#53E6C3"), 5))
        p.setBrush(QColor("#122641"))
        p.drawPath(path)
    p.end()
    return pic


class Chart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(174)
        self.setMouseTracking(True)
        self.hover = None
        self.api_only = False
        self.model = None

    def leaveEvent(self, event):
        self.hover = None
        QToolTip.hideText()
        self.update()

    def mouseMoveEvent(self, event):
        if not self.model or not hasattr(self, "right"):
            return
        ratio = (event.position().x() - self.left) / (self.right - self.left)
        self.hover = round(max(0, min(1, ratio))*self.limit)
        day, _, api, cost, rev, profit = self.model.row(self.hover)
        text = (f"{tr(day)} istek/gün\nAPI  {money(api)}\nGider  {money(cost)}"
                f"\nGelir  {money(rev)}\nKâr  {money(profit)}")
        QToolTip.showText(event.globalPosition().toPoint(), text, self)
        self.update()

    def paintEvent(self, event):
        if not self.model:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(font(12))
        m = self.model
        self.limit = max(100, int(self.daily * 1.5))
        series = [(2, PURPLE)] if self.api_only else [(4, TEAL), (3, PURPLE)]
        top, base = 15, self.height()-32
        max_y = max(1, max(float(m.row(self.limit)[i]) for i, _ in series))
        step = 10 ** (len(str(int(max_y))) - 2)
        ceiling = max(step*4, ((max_y / (step*4)) // 1 + 1)*step*4)
        def number(n):
            if n >= 1e6:
                return tr(n/1e6, 2).rstrip("0").rstrip(",")+" mn"
            return tr(n, 1 if n % 1 else 0)
        self.left = p.fontMetrics().horizontalAdvance(number(ceiling))+24
        self.right = self.width()-40
        def x(n):
            return self.left+(self.right-self.left)*n/self.limit
        def y(v):
            return base-(base-top)*float(v)/ceiling
        for i in range(5):
            val = ceiling*i/4
            yy = y(val)
            p.setPen(QPen(QColor("#DFE5EF"), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(self.left, yy), QPointF(self.right, yy))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(0, yy-11, self.left-12, 22), ALIGN.AlignRight|ALIGN.AlignVCenter, number(val))
        for i in range(6):
            n = round(i*self.limit/5)
            p.drawText(QRectF(x(n)-50, base+8, 100, 22), CENTER, number(n))
        marker = self.daily if self.hover is None else min(self.limit, self.hover)
        p.setPen(QPen(QColor("#9AABC5"), 1.2, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(x(marker), top), QPointF(x(marker), base))
        knots = {0, self.limit, marker}
        for cut in [m.quota, h.SINIR]:
            k = cut // m.days
            if k < self.limit:
                knots.update([k, k+1])
        for index, color in series:
            curve = QPainterPath()
            for n in sorted(knots):
                point = QPointF(x(n), y(m.row(n)[index]))
                if n == 0:
                    curve.moveTo(point)
                else:
                    curve.lineTo(point)
            area = QPainterPath(curve)
            area.lineTo(self.right, base)
            area.lineTo(self.left, base)
            gradient = QLinearGradient(0, top, 0, base)
            gradient.setColorAt(0, QColor("#35"+color[1:]))
            gradient.setColorAt(1, QColor("#05"+color[1:]))
            p.fillPath(area, gradient)
            p.setPen(QPen(QColor(color), 2.8))
            p.drawPath(curve)
            p.setBrush(QColor("white"))
            p.drawEllipse(QPointF(x(marker), y(m.row(marker)[index])), 5, 5)
        # Başabaş işaretini o anki ölçeğe göre grafiğin içinde tut.
        first = m.first_profit()
        if not self.api_only and first and first <= self.limit*m.days:
            xx = x(first/m.days)
            yy = y(m.sale*first)
            orange = QColor("#B96116")
            p.setPen(QPen(orange, 1.4, Qt.PenStyle.DotLine))
            upward = yy > top+57
            ry = yy-56 if upward else yy+26
            p.drawLine(QPointF(xx, yy), QPointF(xx, ry+13))
            p.setPen(QPen(QColor("white"), 1.5))
            p.setBrush(orange)
            p.drawEllipse(QPointF(xx, yy), 4.5, 4.5)
            text = "İlk kâr  ·  "+tr(first)+" / ay"
            width = p.fontMetrics().horizontalAdvance(text)+27
            rect = QRectF(min(xx-10,self.width()-width-2), ry, width, 26)
            p.setBrush(QColor("#FFF1DC"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(rect, 7, 7)
            p.setPen(QColor("#91460A"))
            p.drawText(rect, CENTER, text)
        p.end()

STYLE = """
QWidget {font-family:"Segoe UI";}
QMessageBox {background:#F1F4F9;}
QMessageBox QLabel {color:#142542;font-size:14px;}
QWidget#root {background:#F1F4F9;}
QFrame#panel {background:white;border:1px solid #DFE5EF;border-radius:16px;}
QFrame#side {background:#122440;border-radius:0;}
QFrame#profit {background:#143B43;border-radius:16px;}
QPushButton {font-size:14px;font-weight:600;color:#293B57;background:white;border:1px solid #D9E1EC;border-radius:9px;padding:0 14px;}
QPushButton:hover {background:#EDF0FF;color:#523CCA;}
QPushButton[kind="tab"] {font-size:13px;background:#F1F3F9;border:0;color:#596985;}
QPushButton[kind="tab"]:checked {background:#EAE6FF;color:#5238C4;}
QPushButton[kind="tab"]:hover {background:#E4E9F4;}
QPushButton[kind="primary"] {background:#56E6C4;color:#112940;border:0;font-size:16px;}
QPushButton[kind="primary"]:hover {background:#90F7D8;}
QPushButton[kind="primary"]:pressed {background:#22C8A6;}
QPushButton[kind="link"] {border:none;background:transparent;color:#A9C3E0;font-size:13px;padding:0px;text-align:left;}
QPushButton[kind="link"]:hover {color:#56E6C4;}
QLineEdit {background:#1D3453;color:white;border:1px solid #38516F;border-radius:8px;padding:0 12px;font-weight:600;font-size:16px;selection-background-color:#6351CA;}
QLineEdit:focus {border:1px solid #56E6C4;}
QTableWidget {border:0;background:white;outline:none;color:#243B55;font-size:14px;}
QHeaderView::section {background:#F3F6FA;color:#5F718B;font-size:12px;font-weight:600;border:0;padding:6px;}
QToolTip {background:#112541;color:white;border:0;padding:7px;font-size:13px;}
QScrollArea {border:0;}
"""


class Window(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RafEtiket   •   Bulut Maliyet Hesaplayıcı")
        self.setWindowIcon(QIcon(logo()))
        self.setWidgetResizable(True)
        root = QWidget()
        root.setObjectName("root")
        root.setMinimumWidth(1100)
        self.setWidget(root)
        outer = layout(root, True)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(294)
        outer.addWidget(side)
        left = layout(side, pad=(24, 24, 24, 18), gap=7)
        brand = layout(horizontal=True, gap=12)
        mark = QLabel()
        mark.setPixmap(logo().scaled(42, 42, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        brand.addWidget(mark)
        brand.addWidget(label("RafEtiket", 25, "white", True), 1)
        left.addLayout(brand)
        left.addWidget(label("Google Cloud Vision   /   Label Detection", 12, "#ACBED7"))
        left.addSpacing(14)
        left.addWidget(label("SENARYO AYARLARI", 12, "#66E5C9", True))
        self.inputs = []
        self.defaults = [50000, h.GUN, h.KOTA, h.FIYAT, h.GELIR, h.SABIT]
        for title in ["Günlük istek", "Ay uzunluğu (gün)", "Aylık ücretsiz kota",
                      "Standart fiyat (USD / istek)", "Satış geliri (USD / istek)", "Aylık sabit gider (USD)"]:
            left.addSpacing(3)
            left.addWidget(label(title, 13, "#D9E4F2", True))
            edit = QLineEdit()
            edit.setAccessibleName(title)
            edit.setFixedHeight(39)
            edit.setMaxLength(20)
            edit.returnPressed.connect(self.calculate)
            edit.textEdited.connect(self.dirty)
            left.addWidget(edit)
            self.inputs.append(edit)
            edit.setToolTip(title)
        self.note = label("", 12, "#AFC4DB")
        self.note.setWordWrap(True)
        self.note.setMinimumHeight(37)
        left.addWidget(self.note)
        run = button("Hesapla    →", "primary")
        run.setMinimumHeight(46)
        run.clicked.connect(self.calculate)
        left.addWidget(run)
        reset = button("Varsayılanlara dön", "link")
        reset.clicked.connect(self.reset)
        left.addWidget(reset)
        left.addStretch()
        left.addWidget(label("●   Çevrim dışı hesaplama", 12, "#66E5C9", True))
        self.source = button("Resmî tarifeyi aç   ↗", "link")
        self.source.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(h.normal["kaynak"])))
        left.addWidget(self.source)
        left.addWidget(label("Fiyat kontrolü   •   "+h.normal["erisim_tarihi"], 12, "#A7B9D1"))
        main = layout(pad=(26, 20, 26, 20), gap=15)
        outer.addLayout(main, 1)
        top = layout(horizontal=True, gap=10)
        headline = layout(gap=3)
        headline.addWidget(label("Bulut maliyet analizi", 27, INK, True))
        self.subtitle = label("", 14, MUTED)
        headline.addWidget(self.subtitle)
        top.addLayout(headline, 1)
        for title, action in [("Hesap detayı", self.details), ("↓   CSV kaydet", self.save_csv)]:
            b = button(title)
            b.clicked.connect(action)
            top.addWidget(b)
        main.addLayout(top)
        metrics = layout(horizontal=True, gap=12)
        self.values, self.captions = [], []
        for i, title in enumerate(["API maliyeti", "Toplam gider", "Satış geliri", "Aylık kâr"]):
            frame = panel()
            if i == 3:
                frame.setObjectName("profit")
                self.profit = frame
            box = layout(frame, pad=(16, 13, 12, 14), gap=4)
            box.addWidget(label(title, 14, "#BBEDE4" if i == 3 else MUTED, True))
            value = label("", 25, "white" if i == 3 else INK, True)
            caption = label("", 12, "#AAEEDC" if i == 3 else MUTED)
            for widget in [value, caption]:
                widget.setMinimumWidth(1)
                widget.setFixedHeight(34 if widget is value else 19)
                box.addWidget(widget)
            self.values.append(value)
            self.captions.append(caption)
            metrics.addWidget(frame, 1)
        main.addLayout(metrics)
        graph = panel()
        graph_box = layout(graph, pad=(18, 12, 18, 12), gap=5)
        row = layout(horizontal=True, gap=6)
        row.addWidget(label("Trafiğe göre aylık tutar", 18, INK, True), 1)
        self.tabs = []
        for i, title in enumerate(["Gelir ve gider", "API maliyeti"]):
            b = button(title, "tab")
            b.setCheckable(True)
            b.clicked.connect(lambda checked, j=i: self.switch(j))
            row.addWidget(b)
            self.tabs.append(b)
        png = button("PNG ↓")
        png.clicked.connect(self.save_png)
        row.addWidget(png)
        graph_box.addLayout(row)
        self.legend = label("", 13, MUTED)
        graph_box.addWidget(self.legend)
        self.chart = Chart()
        graph_box.addWidget(self.chart, 1)
        self.axis = label("", 12, MUTED)
        self.axis.setAlignment(CENTER)
        graph_box.addWidget(self.axis)
        self.graph = graph
        main.addWidget(graph, 3)
        self.threshold = label("", 14, "#4833AF", True)
        self.threshold.setStyleSheet("background:#E8E5FC;color:#4536A0;border-radius:10px;padding:10px 14px;")
        self.threshold.setWordWrap(True)
        main.addWidget(self.threshold)
        comparison = panel()
        box = layout(comparison, pad=(16, 12, 16, 9), gap=8)
        head = layout(horizontal=True)
        head.addWidget(label("Senaryo karşılaştırması", 18, INK, True), 1)
        head.addWidget(label("Hesaplamak için bir satır seçin", 13, MUTED))
        box.addLayout(head)
        self.table = QTableWidget(0, 6)
        table = self.table
        table.setHorizontalHeaderLabels(["İstek / gün", "İstek / ay", "API maliyeti", "Toplam gider", "Satış geliri", "Aylık kâr"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(32)
        table.setShowGrid(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setMinimumHeight(160)
        table.viewport().setCursor(POINTER)
        table.cellClicked.connect(self.select_row)
        box.addWidget(table)
        main.addWidget(comparison, 2)
        self.switch(0)
        self.reset()
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(screen.width()-35, 1370), min(screen.height()-52, 890))

    def switch(self, index):
        self.chart.api_only = bool(index)
        for i, b in enumerate(self.tabs):
            b.setChecked(i == index)
        self.legend.setText('<span style="color:#624CE3">●  API maliyeti</span> &nbsp; · &nbsp; USD / ay'
                            if index else '<span style="color:#007D68">●  Satış geliri</span>'
                            ' &nbsp;&nbsp; <span style="color:#624CE3">●  Toplam gider</span> &nbsp; · &nbsp; USD / ay')
        self.chart.update()

    def dirty(self):
        self.note.setText("Değişiklikleri uygulamak için Enter tuşuna basın.")
        self.note.setStyleSheet("color:#FFD28B")

    def reset(self):
        for field, v in zip(self.inputs, self.defaults):
            field.setText(str(v).replace(".", ","))
        self.calculate()

    def select_row(self, row, col):
        self.inputs[0].setText(str(self.scenarios[row]))
        self.calculate()

    def calculate(self):
        data = []
        limits = [100000000, 31, h.SINIR, 100, 100, 100000000]
        for i, (edit, limit) in enumerate(zip(self.inputs, limits)):
            try:
                n = read_number(edit.text(), i < 3)
                low = 1 if i == 1 else 0
                if not low <= n <= limit:
                    raise ValueError(f"{low} ile {tr(limit)} arası değer girin.")
                data.append(n)
            except ValueError as error:
                self.note.setText(str(error))
                self.note.setStyleSheet("color:#FFB8A2")
                edit.setFocus()
                edit.selectAll()
                return False
        day = data[0]
        m = self.model = Model(*data[1:])
        self.note.setText(f"Ayda {tr(h.SINIR)} üzerindeki her istek için {str(h.INDIRIMLI).replace('.', ',')} USD uygulanır.")
        self.note.setStyleSheet("color:#B9CBE1")
        _, count, api, cost, revenue, profit = m.row(day)
        self.subtitle.setText(f"{tr(day)} istek/gün    •    {tr(count)} istek/ay    •    {m.days} gün    •    USD")
        shade = ("#642946", "#963954") if profit < 0 else ("#113646", "#0E655B")
        self.profit.setStyleSheet("QFrame#profit{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 "+shade[0]+",stop:1 "+shade[1]+");}")
        margin = "Marj hesaplanamadı" if not revenue else "Kâr marjı  %" + tr(100*profit/revenue, 2)
        descriptions = [tr(max(0, count-m.quota))+" ücretli işlem",
                        money(m.fixed)+" sabit gider dahil", "Tüm istekler satılırsa", margin]
        for w, c, v, desc in zip(self.values, self.captions, [api, cost, revenue, profit], descriptions):
            w.setText(money(v))
            w.setFont(font(25 if len(w.text()) < 12 else 18 if len(w.text()) < 16 else 14, True))
            c.setText(desc)
            c.setToolTip(desc)
            w.setToolTip(tr(v, 6)+" USD")
        self.chart.model = m
        self.chart.daily = day
        self.chart.hover = None
        self.chart.update()
        self.axis.setText(f"Günlük istek sayısı     /     Seçili hacim  {tr(day)}")
        self.first = m.first_profit()
        paid = m.quota if m.price else h.SINIR
        first = ("Kâr oluşmuyor" if self.first is None else
                 f"İlk kâr   {tr(self.first)} istek/ay   ·   {tr((self.first + m.days-1)//m.days)} istek/gün")
        if m.sale <= max(m.price, h.INDIRIMLI):
            first = "Aylık kâr ilk kez " + tr(self.first) + " istekte pozitif" if self.first else "Kâr oluşmuyor"
        self.threshold.setText(f"İlk ücret   {tr(paid+1)}. istekte     •     {tr(paid//m.days+1)} istek/gün       |       {first}")
        self.scenarios = sorted({*h.SENARYOLAR, day})
        self.table.setRowCount(len(self.scenarios))
        self.table.setMinimumHeight(34+32*len(self.scenarios))
        for i, daily in enumerate(self.scenarios):
            for j, val in enumerate(m.row(daily)):
                item = QTableWidgetItem(tr(val) if j < 2 else money(val))
                item.setTextAlignment(CENTER)
                if daily == day:
                    item.setBackground(QColor("#ECE9FF"))
                color = PURPLE if daily == day else INK
                if j == 5:
                    color = RED if val < 0 else TEAL
                item.setForeground(QColor(color))
                item.setFont(font(13, daily == day or j == 5))
                item.setToolTip(item.text())
                self.table.setItem(i, j, item)
        return True


    def details(self):
        if not self.calculate():
            return
        m = self.model
        _, n, api, cost, rev, profit = m.row(self.chart.daily)
        normal = max(0, min(n, h.SINIR) - m.quota)
        high = max(0, n - h.SINIR)
        QMessageBox.information(self, "RafEtiket  •  Hesap detayı",
            f"{tr(self.chart.daily)} istek × {m.days} gün = {tr(n)} fotoğraf\n"
            f"Ücretsiz işlem sayısı   {tr(min(n,m.quota))}\n\n"
            f"Standart   {tr(normal)} × {tr(m.price,6)} $ = {money(normal*m.price)}\n"
            f"İndirimli   {tr(high)} × {tr(h.INDIRIMLI,6)} $ = {money(high*h.INDIRIMLI)}\n"
            f"API maliyeti   {money(api)}\n"
            f"Sabit gider   {money(m.fixed)}\n\n"
            f"Gelir − toplam gider = aylık kâr\n{money(rev)} − {money(cost)} = {money(profit)}\n\n"
            "Her fotoğrafa tek etiketleme işlemi uygulanır.\n"
            "Satış fiyatı ve sabit gider varsayımdır. Vergi, ağ ve depolama hariçtir.\n"
            "Kâr eşiği aylık toplam üzerinden hesaplanır.")

    def save_csv(self):
        if self.calculate():
            name, _ = QFileDialog.getSaveFileName(self, "Tabloyu kaydet",
                str(Path.home()/"RafEtiket-senaryolar.csv"), "CSV (*.csv)")
            if name:
                try:
                    export_csv(name, self.model, self.scenarios)
                except OSError as error:
                    QMessageBox.warning(self, "Kaydedilemedi", str(error))

    def save_png(self):
        if self.calculate():
            name, _ = QFileDialog.getSaveFileName(self, "Grafiği kaydet",
                str(Path.home()/"RafEtiket-grafik.png"), "PNG (*.png)")
            if name and not self.graph.grab().save(name, "PNG"):
                QMessageBox.warning(self, "Kaydedilemedi", "Yazılabilir bir klasör seçin.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    sys.exit(app.exec())
