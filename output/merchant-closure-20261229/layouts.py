"""两个 37 页的合成对照件。图中文字与箭头顺序必须由人核对。"""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

dest = Path(__file__).resolve().parent/'lab'/'files'
pdfmetrics.registerFont(TTFont('SimHei', r'C:\Windows\Fonts\simhei.ttf'))
for reverse in (True, False):
    out=canvas.Canvas(str(dest/('图文反序.pdf' if reverse else '图文已核.pdf')),invariant=True)
    for i in range(1,37):
        out.setFont('SimHei',12)
        out.drawString(30,800,'第 '+str(i)+' 页')
        out.showPage()
    out.setFont('SimHei',12)
    for i, t in enumerate(['品牌：合成测试','产品名称：演练机','型号：PT-37',
                            '使用教程｜核对外观｜①看圆形。②看方形。｜两处均能看清。']):
        out.drawString(30,800-30*i,t)
    out.circle(150,500,35)
    out.rect(400,465,70,70)
    out.line(210,500,370,500)
    x=210 if reverse else 370
    for dy in (-10,10):
        out.line(x,500,x+(15 if reverse else -15),500+dy)
    out.showPage()
    out.save()
print('合成图文样本已生成')
