from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
import csv
from pathlib import Path
for k,f in [('r','Regular'),('b','Bold')]:
    fm.registerFont(TTFont(k,str(next(Path('/usr/share/fonts').rglob('LiberationSans-'+f+'.ttf')))))
ink='#13314B'
teal='#006F65'
rust='#A43D13'
def doc(name,title):
    global c
    c=Canvas(name+'.pdf',pagesize=(595,842))
    c.setTitle(title)
    c.setAuthor('RafEtiket')
def box(x,y,w,h,col='#E7F5F1'):
    c.setFillColor(col)
    c.rect(x,842-y-h,w,h,fill=1,stroke=0)
def t(x,y,s,z=11,k='r',col=ink,right=False):
    c.setFillColor(col)
    c.setFont(k,z)
    (c.drawRightString if right else c.drawString)(x,842-y,s)
def para(y,s,x=40,w=515,z=11):
    for line in simpleSplit(s,'r',z,w):
        t(x,y,line,z)
        y+=z*1.45
    return y
def head(n,title,sub):
    box(40,32,20,7,teal)
    t(69,40,'RAFETİKET    /    '+sub,10,'b',teal)
    t(555,40,n,10,'b',teal,True)
    t(40,89,title,27,'b')
    box(40,791,515,1,'#BFD6D4')
    t(40,812,'Google Cloud Vision   /   Label Detection   •   Resmî fiyat sayfası',9,'b',teal)
    c.linkURL('https://cloud.google.com/vision/pricing',(40,24,335,44))
    t(555,812,'Erişim   26.12.2026',9,'r',ink,True)
def h(y,s): t(40,y,s,15,'b',teal)
def flow(y):
    for i,(a,b) in enumerate([
        ('Girdileri oku','Günlük istek, gün sayısı, kota, fiyatlar ve gelir varsayımları'),
        ('Aylık adedi bul','N = günlük istek × gün sayısı'),
        ('İstekleri ayır','İlk 1.000 ücretsiz  /  5 milyona kadar standart  /  kalanı indirimli'),
        ('Kârı hesapla','Satış geliri − API maliyeti − sabit gider'),
        ('Eşiği bul ve kaydet','İlk pozitif kârı ara, CSV tablosunu, grafiği ve yorumu yaz')]):
        top=y+i*48
        box(40,top,515,34,'#EDF4F6')
        box(40,top,32,34,teal)
        t(53,top+21,str(i+1),11,'b','white')
        t(81,top+21,a,10,'b')
        t(190,top+21,b,9.6)
        if i<4:
            t(51,top+45,'↓',13,'b',teal)
doc('rapor','Bulut Maliyet Hesaplayıcı | RafEtiket')
head('01 / 02','Bulut maliyet hesaplayıcı','PROJE RAPORU')
para(122,'RafEtiket, çevrim içi mağazalara ürün fotoğraflarından kategori etiketi önerir. Bir satıcı her gün aynı sayıda fotoğraf gönderirse aylık etiketleme gideri ne olur ve kaç satış bu gideri karşılar?')
box(40,177,515,37)
t(52,200,'İçindekiler',11,'b',teal)
t(133,200,'01   Yöntem ve akış şeması                 02   Bulgular, değerlendirme ve sınırlılıklar',10)
h(248,'01   Yöntem ve fiyatlandırma')
para(273,'Her istekte bir fotoğrafa yalnızca Label Detection uygulanır. Program, fiyatlar.json içindeki standart USD tarifesiyle 30 günlük kullanımı simüle eder. Gerçek API çağrısı yapmaz.')
for i,(a,b,d) in enumerate([('Aylık istek aralığı','1.000 birim (USD)','1 istek (USD)'),('1 – 1.000','0,00','0'),('1.001 – 5.000.000','1,50','0,0015'),('5.000.001 ve üzeri','1,00','0,0010')]):
    y=316+25*i
    box(40,y,515,25,ink if not i else ['#EDF4F6',' #F7FAFA'.strip()][i%2])
    for x,s in [(52,a),(363,b),(540,d)]:t(x,y+15,s,10,'r' if i else 'b',ink if i else 'white',x!=52)
para(439,'Binlik fiyatı 1.000’e bölerek tek isteğin maliyetini buluruz. Her kademe yalnızca kendi aralığına uygulanır. Örneğin günde 1.000 istekte aylık maliyet (30.000 − 1.000) × 0,0015 = 43,50 USD olur.')
h(493,'Akış şeması')
flow(511)
para(763,'Kâr her ek satışla arttığı için program önce üst sınırı ikiye katlar, sonra aralığı ikiye bölerek ilk kârlı adedi bulur.',z=9.6)
c.showPage()
head('02 / 02','Trafik arttıkça maliyet ve kâr','BULGULAR')
t(40,120,'Aylık tutarlar USD cinsindendir. Toplam gider, API ücretini ve 120 USD sabit gideri içerir.',10)
rows=list(csv.reader(open('outputs/senaryolar.csv',encoding='utf-8-sig')))[1:]
def tr(s,n):return f'{float(s):,.{n}f}'.translate(str.maketrans(',.','.,'))
for i,row in enumerate([['İstek/gün','İstek/ay','API','Gider','Gelir','Kâr']]+[[tr(r[j],0 if j<2 else 2) for j in [0,1,3,5,6,7]] for r in rows]):
    y=135+i*22
    box(40,y,515,22,ink if not i else '#F1F6F7' if i%2 else '#E4F2EF')
    for x,s in zip([116,209,294,378,462,544],row):t(x,y+15,s,10,'b' if not i or x==544 else 'r','white' if not i else rust if s.startswith('-') else ink,True)
c.drawImage('outputs/maliyet.png',40,370,515,226.6)
para(497,'Bir milyon günlük istekte 4.999.000 standart ve 25.000.000 indirimli işlem vardır. Böylece aylık ücret 7.498,50 + 25.000 = 32.498,50 USD olur. İndirim grafiğin eğimini azaltır.',z=10.5)
h(550,'02   Değerlendirme')
para(575,'İlk ücret ayın 1.001. isteğinde başlar. Günde 33 istek ayda 990, günde 34 istek ise 1.020 işlem eder. Mağazanın her işlem için 0,003 USD ödediğini varsayarsak ilk senaryodaki 90 USD gelir toplam 163,50 USD gideri karşılamaz.')
box(40,627,515,74)
t(52,649,'Başabaş noktası     79.000 istek/ay',13,'b',teal)
t(52,671,'237 USD gelir − 117 USD API ücreti − 120 USD sabit gider = 0 USD',10.5)
t(52,689,'İlk pozitif kâr 79.001 istekte 0,0015 USD olur. Sabit trafikte alt sınır 2.634 istek/gündür.',10.5)
h(730,'Sınırlılıklar')
para(752,'Ay 30 gün kabul edildi. Her isteğin satıldığı varsayıldı. Hatalı etiketler ve tekrar denemeleri ölçülmedi. Vergi, depolama ve ağ maliyetleri eklenirse kâr düşebilir.',z=10.5)
c.save()
