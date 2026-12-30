"""仅供离线测试，所有内容均为合成样本。"""
from pathlib import Path
from shutil import copyfile
from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
home=Path(__file__).resolve().parent
dest=home/'lab'/'files'
dest.mkdir(exist_ok=True,parents=True)
text="""品牌：合成澄泉
产品名称：演练用净水机
型号：CQ-07A
产品说明书｜查看滤芯型号｜核对未拆封包装上的标识，适用代号为 AU-7。
开箱清单：主机、说明卡、定位片
使用教程｜查看换芯提示｜①找到标有滤芯字样的区域。②观察该处的提示图标。｜确认能看清提示图标。
故障排查｜换过了灯还亮｜核对外包装滤芯代号是否与机身标识相同。｜两处代号一致且提示消失。"""
normal="""合成澄泉 演练用净水机 CQ-07A 使用说明
一、包装与适配
本机适配滤芯 AU-7，包装内含主机、说明卡和定位片各一。
二、怎么看是否提示换芯
请看面板上标有滤芯字样的区域，观察这里的提示图标。
三、换过了灯还亮
先核对外包装与机身的代号。看不清时，请联系原店铺客服核实。"""
for k,s in [('标注资料',text),('随箱使用说明',normal),('机型补充','型号：CQ-07B\n说明书｜查看滤芯型号｜本款外包装代号是 BU-8。'),('补充依据','型号：CQ-07A\n说明书｜查看滤芯型号｜本款外包装代号是 CU-9。')]:
    (dest/(k+'.txt')).write_text(s,encoding='utf-8')
pdfmetrics.registerFont(TTFont('SimHei',r'C:\Windows\Fonts\simhei.ttf'))
def pdf(name,words,pages=1):
    doc=canvas.Canvas(str(dest/name),invariant=True)
    doc.setFont('SimHei',10)
    for i,t in enumerate(words.splitlines()):doc.drawString(20,800-i*30,t)
    doc.showPage()
    for i in range(1,pages):
        doc.drawImage(str(dest/'面板.png'),30,300,320,200)
        doc.showPage()
    doc.save()
prev=home.parent/'platform-q-20261228-0149'/'lab'
for x,y in [('device','整机'),('panel0','面板'),('panel1','面板二')]:
    copyfile(prev/(x+'.png'),dest/(y+'.png'))
pdf('原生说明书.pdf',text)
pdf('图文混排.pdf',text,2)
pdf('多页手册.pdf',text,201)
pdf('无文字层.pdf','',2)
pdf('随箱说明.pdf',normal)
(doc:=Document()).add_paragraph(text)
doc.save(dest/'可编辑说明书.docx')
plain=Document()
for line in normal.splitlines():
    plain.add_paragraph(line)
plain.save(dest/'自然随箱说明.docx')
(dest/'四项原文.txt').write_text(text.replace('查看滤芯型号｜核对未拆封包装上的标识，适用代号为 AU-7。','查看滤芯位置｜包装上的滤芯标识在正面右上角。'),encoding='utf-8')
(dest/'新版包装.txt').write_text('型号：CQ-07A\n产品说明书｜查看滤芯位置｜包装上的滤芯标识在正面左下角。',encoding='utf-8')
w=Workbook()
w.active.append(['机型','配件'])
w.active.append(['CQ-07A','AU-7'])
w.save(dest/'适配表.xlsx')
(dest/'损坏.png').write_bytes(b'invalid picture test')
copyfile(dest/'原生说明书.pdf',dest/'说明书副本.pdf')
