"""只调整本轮测试副本的批次选择和等待条件。保留原有可见文案、权限、印刷及真实验样断言。"""
from pathlib import Path
import sys

path = Path(sys.argv[1]).resolve()
assert path == Path(__file__).resolve().parent / 'lab/verified-scale/merchant.cjs'
text = path.read_text(encoding='utf-8-sig')
start = text.index("   await p.getByText(/60×40mm 外箱/).first().click()", text.index("const start = p.waitForRequest('**/stickers/sample-check')"))
end = text.index("   await tap(p,'记录失败，退回复核')", start)
assert "await pack.click()" in text[start:end]
path.write_text(text[:start] + r"""   const next=p.waitForRequest('**/stickers/status')
   let downloads=0;p.on('download',()=>downloads++)
   await p.getByText(/60×40mm 外箱/).first().click()
   assert(!await confirmation.isChecked())
   assert(await sc(p,'记录通过').isDisabled())
   assert(await pack.isDisabled())
   const current=await next
   const res=await current.response()
   assert.equal(res.status(),200)
   const body=current.postDataJSON()
   assert(body.batch_codes.includes(body.batch_code))
   assert(await pack.isDisabled())
   const blocked=await p.request.post(current.url().replace(/\/status$/,'/bulk'),{headers:{Authorization:await current.headerValue('Authorization')},data:body})
   assert([409,422].includes(blocked.status()))
   assert.equal(downloads,0)
   console.log('PASS changed label locks UI, direct bulk blocked',blocked.status())
""" + text[end:], encoding='utf-8')

# 旧脚本只等 350 ms 就检查正文，双请求并行时会先读到指南首页。
consumer = path.with_name('consumer.cjs')
source = consumer.read_text(encoding='utf-8-sig')
for marker, title in [('parts', '核对随箱物品'), ('service', '联系购买店铺')]:
    anchor = f"   await check('{marker}',"
    assert source.count(anchor) == 1
    source = source.replace(anchor, f"   await p.getByText('{title}').first().waitFor({{timeout:7500}})\n" + anchor)
# 继续保留原 350ms 等待和所有断言。正式切页需先等待授权重核和对应界面出现。
ready = """   const started=Date.now()
   await p.waitForFunction(terms=>terms.every(t=>document.body.innerText.includes(t)), words, {timeout:8000})
   console.log('PASS ready',words[0],Date.now()-started,'ms after initial wait')
"""
anchor = "   const content=await p.locator('body').innerText()"
assert source.count(anchor) == 1
source = source.replace(anchor, "   if(['arrange','library'].includes(name)){\n"+ready+"   }\n"+anchor)
consumer.write_text(source, encoding='utf-8')
prepare = path.with_name('l4.cjs')
l4 = prepare.read_text(encoding='utf-8-sig')
anchor = "   const body=await p.locator('body').innerText()"
assert l4.count(anchor)==1
l4 = l4.replace(anchor, "   if(words[0]==='先确认使用条件'){\n"+ready+"   }\n"+anchor)
prepare.write_text(l4,encoding='utf-8')
# 新版旧指南必须先选择批次，继续执行全部同意、真实上传、丢回执与重载断言。
commerce = path.with_name('commerce.cjs')
cases = commerce.read_text(encoding='utf-8-sig')
start = "  await p.goto(H+'/s/ro600/parts?lang=zh&sku=SP-CLIP-06')"
assert cases.count(start) == 1
cases = cases.replace(start, start + """
  await p.getByText('请核对产品批次',{exact:true}).waitFor()
  assert(await p.getByText('确认坏件/少件，生成客服核销口令',{exact:true}).count()===0)
  await p.getByRole('button',{name:/RO-2026-CLIP/}).click()
  await p.waitForURL(url=>url.searchParams.get('batch')==='RO-2026-CLIP')
  assert.equal(new URL(p.url()).searchParams.get('sku'),'SP-CLIP-06')
  console.log('PASS 两个批次先核对，保留选中的卡扣款和配件编号')""")
commerce.write_text(cases, encoding='utf-8')
