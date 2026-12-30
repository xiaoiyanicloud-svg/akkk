"""从本次通过测试的浏览器截图生成本地验收索引，不读取测试账号、工单或数据库。"""
import re,sys,json
from pathlib import Path
root=Path(__file__).resolve().parent
prefix=sys.argv[1]
assert re.fullmatch("[a-f0-9]{10}",prefix)
folder=root/("http-ui-"+prefix)
sets=[
 ("六个工作页", [
 ("follow","59 · 客服跟进两笔接待"),("ops","61 · 按入口核对交付进度"),
 ("quality","62 · 选择正式范围"),("quality-result","62 · 杯子逐题对照"),("quality-Q7-result","62 · 净水器抽查"),("quality-L2-result","62 · 台灯抽查"),("quality-M4-result","62 · 文件架抽查"),
 ("onboarding","63 · 核对企业与首位负责人"),("onboarding-denied","63 · 拒绝用新请求改变原企业渠道"),("onboarded","63 · 已开通空白工作区"),
 ("inspection-hold","64 · 样贴退回"),("inspection-owner","64 · 商家回到贴纸部署重验"),("inspection","64 · 等平台核对"),
 ("inspection-done","64 · 复核完成，发布事件不变"),("pilot","65 · 分开记录主动发现与客服带入"),("pilot-changed","65 · 读取时遇到新版，先拦截再核对"),("pilot-results","R06 · 自助完成和有效交接分开记录")]),
 ("商家 · 从第一份资料到买家回读",[
 ("initial","从商家端开始发布"),("upload","提交合成资料"),("coach-cup","T8 原件整理"),("coach-switch","切换到 L2，不沿用上一款资料"),
 ("conflict","差异核实"),("edit","编辑草稿"),("single","只处理一个目标"),("single-left","保留其余选择"),
 ("review","厂家核对原文与用途"),("trials","按买家流程私下试走"),("sign","负责人核对签发"),("signed","发布后回读"),("new-product","原入口查看新产品"),("sticker","批印条件与样贴")]),
 ("买家 · 选择实物，按任务操作",[
 ("Q7-home","Q7 净水器"),("L2-home","L2 台灯"),("T8-home","T8 杯子"),("M4-home","M4 文件架"),
 ("panel","核对面板"),("panel-zoom","放大实物特征"),("box","再核对包装"),("library","说明书图解"),("tap-return","查看图解后回到原位置"),
 ("tray","安装托盘"),("step-ai","在当前步骤问小灵"),("assembly-check","逐步核对结果"),("arrange","专业交付准备"),("accepted","已确认前提"),
 ("usage","日常使用"),("care","自行保养"),("care-expert","专业维护"),("care-absent","无保养资料时不补造"),
 ("trouble","故障排查"),("lights","询问是否已试"),("fault","仍无效时交接"),("revisit","再次访问不重复失败步骤"),("slow-recheck","R05 · 两次慢响应停在第一步"),("restored-step","R05 · 恢复后只进入第二步"),
 ("result","说出异常结果"),("safety-Q7","净水器停止操作"),("safety-L2","台灯停止操作"),("safety-M4","文件架无法固定"),("safety-T8","杯子异常时停止"),
 ("ai","从首页问小灵"),("clarify","只问缺少的关键特征"),("readback","确认所选款式"),("citation","查阅依据"),("lamp-gap","无资料时转交人工"),("stale-bookmark","换版后重新选择")]),
 ("客服、申请与经营",[
 ("desk","读取原入口"),("draft-reply","核对后起草"),("missing-scope","信息不全时人工核实"),("restricted","仅站内支持"),
 ("parts","核对随箱物品"),("service","回原店铺"),("claim-consent","申请前明确同意"),("claim-receipt","凭原回执查进度"),
 ("claim-uncertain","提交后响应丢失，禁止重复申请"),("published-claim","核对本次发布与政策"),("published-receipt","按原入口查询"),
 ("owner-confirm","负责人确认结果与成本"),("owner-detail","下钻到负值明细")]),
 ("默认门禁 · 旧版适配与核销",[
 ("@merchant","商家查看产品"),("@conflict","两人同时编辑，保留选择"),("@wrong-receipt","错误回执不能核准"),("@wrong-trial","试走时错选款式"),
 ("@trial","核对候选效果"),("@sign-fit","仅发布适配结果"),("@fit-only","买家端不推断售后"),("@sign-service","补充售后依据后再次授权"),("@with-service","按新版给出售后结果"),("@revoked-trial","试走中撤回图片授权"),("@no-permission","原授权不再允许继续"),
 ("@codes","多码选择"),("@not-found","查错回焦"),("@verify","双客服并发核销"),("@outcome","登记后续结果"),("@money","只有核销时保持结果待核"),("@report","负责人查看报表"),("@queue","从看板下钻工单")])]
body=[]
n=0
for i,(title,items) in enumerate(sets):
 body.append(f'<section id="group{i}"><h2>{title}</h2><div class="grid">')
 for stem,caption in items:
  base=root/"actual" if stem.startswith("@") else folder
  stem=stem.removeprefix("@")
  files={w:f"{base.name}/{stem}-{w}.png" for w in (320,390,430,600,900,1440) if (base/f"{stem}-{w}.png").is_file()}
  if not files: print("No capture",stem);continue
  n+=len(files)
  ref=files.get(390,files.get(900,next(iter(files.values()))))
  buttons=''.join(f'<button data-src="{url}" aria-pressed="{str(url==ref).lower()}">{w}</button>' for w,url in files.items())
  prototype=root.parent.parent/"docs/prototypes/ling/screens"/(stem+"-900.png")
  if i==0 and prototype.exists():
   buttons+=f'<button data-src="../../docs/prototypes/ling/screens/{prototype.name}" aria-pressed="false">原型 900</button>'
  body.append(f'<article><h3>{caption}</h3><div class="widths">{buttons}</div><a href="{ref}" target="_blank" rel="noopener"><img alt="{caption}" src="{ref}" loading="lazy"></a></article>')
 body.append("</div></section>")
(root/'gallery.html').write_text("""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>一物一灵 · 商用前本地验收</title><style>
*{box-sizing:border-box}body{color:#111827;background:#f5f6f8;font:15px/1.55 system-ui,"Microsoft YaHei",sans-serif;margin:0 auto;padding:24px;max-width:1320px}
nav,.widths{display:flex;gap:10px;flex-wrap:wrap}nav{position:sticky;top:0;padding:10px 0;background:#f5f6f8}section{scroll-margin:64px}
h1{margin:0;font-size:26px}p{color:#475467}h2{font-size:20px;margin:28px 0 12px}h3{font-size:16px;margin:0 0 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,370px),1fr));gap:16px}
article,nav a,button{background:white;border:1px solid #eaecf0;border-radius:10px;padding:16px;min-width:0}
button,nav a{color:#2563eb;padding:6px 12px;border-radius:7px;text-decoration:none;cursor:pointer}
button[aria-pressed=true]{background:#111827;color:#fff}img{display:block;max-width:100%;max-height:580px;margin:14px auto 0;border:1px solid #eaecf0}
</style><main><h1>一物一灵 · 商用前本地验收</h1><p>本地 Chrome 与合成资料，正式签发门禁保持关闭。数字为视口宽度，点图打开原尺寸。标注「原型」的按钮可查看原稿。新版签发使用本地受控配置，样贴只验证浏览器访问与回执。</p>
<nav><a href="#group0">六个工作页</a><a href="#group1">商家</a><a href="#group2">买家</a><a href="#group3">客服与经营</a><a href="#group4">默认门禁</a></nav>"""
+''.join(body)+"""</main><script>
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{
 const card=b.closest('article')
 card.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(b===x)))
 card.querySelector('a').href=card.querySelector('img').src=b.dataset.src
})
</script></html>""",encoding='utf8')
print("Linked captures",n)