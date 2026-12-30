"""按固定清单装订扩展场景。只读取已核对过的合成页面，不扫描或复制其他调试帧。"""
from pathlib import Path
import collections, json, shutil, struct
root=Path(__file__).resolve().parent
dest=root/'details'
dest.mkdir(exist_ok=True)
groups={
'资料整理':{
'coachfile':'Word 进入辅导，逐段核查原文',
'coachwork':'采用后查看私稿',
'sixmodels':'六款分开选择',
'chunk':'长文分段与重叠范围',
'impact':'来源与受影响内容',
'taskpreview':'预览本次任务',
},
'混合发布':{
'table':'按适配原文逐行核对',
'bill':'核实售后和交接范围',
'pickscope':'选择适用范围',
'mixblocked':'默认关闭时保留回执',
'mixedlist':'选择保留的指南和新增适配',
'mixscope':'逐项确认适用款式',
'mixedreceipt':'完成试走后签发第二版',
'mixedbuyer':'原码读取原指南和新增查询',
'mixedanswer':'按横条标记查 AU-7'},
'旧版维护':{
'newmodel':'空白建款',
'batchmgmt':'维护批次',
'suggestions':'无依据时不添加猜测',
'translations':'保留人工译文',
'partscheck':'核对实际配件',
'nolight':'无相关依据时的买家页'},
'媒体与渠道':{
'mediaprivate':'未发布素材只供负责人预览',
'mediacancel':'取消上传后重新选择',
'badtag':'拒绝不合规贴纸',
'config':'贴纸设置',
'crossborder':'跨境渠道预览'},
'工单与核验':{
'claimnote':'五单汇总与备注重新读取',
'defaultcost':'负责人刷新核实单台退损',
'inspect':'实拍需要人工核对，未给出合格结论'},
'旧件与通知':{
'oldfiles':'旧批次两份原件',
'newfiles':'迁入后内部读取，刷新无重复',
'hookfail':'本机模拟未送达',
'hookok':'本机模拟重试成功'},
'正式入口':{
'entryform':'确认客服入口短码',
'entryfound':'丢失响应后只读核对',
'entryconflict':'另一窗口暂停分发',
'entryrecheck':'重查版本后旧登记入口关闭',
'entryinternal':'站内渠道保留限制'},
'整改前记录':{
'mediaearly':'整改前 · 提前可访问的媒体',
'old-invention':'整改前 · 缺少依据的示例建议'}
}
items=[]
for group,entries in groups.items():
    for name,label in entries.items():
        widths=[900] if name=='mediaearly' else ([320,390] if name in ('mixedbuyer','mixedanswer','nolight','inspect') else [600,900])
        for w in widths:
            src=root/'lab'/f'compat-{name}-{w}.png'
            size=struct.unpack('>II',src.read_bytes()[16:24])
            assert size==(w,820 if w<600 else 900),src.name
            target=dest/f'{name}-{w}.png'
            shutil.copyfile(src,target)
            items.append([name,w,label,group,'早期复现' if group=='整改前记录' else '本机演练','more',target.relative_to(root).as_posix()])
counts=dict(screens=len(items),scenes=len({i[0] for i in items}),viewport=dict(collections.Counter(i[1] for i in items)))
template=(root/'gallery-template.html').read_text(encoding='utf8')
template=template.replace('商家发布验收图册','扩展场景图册').replace('商家从空店到签发','资料、发布与存量维护')
template=template.replace('8 家合成店铺','合成数据　·　整改前场景单独标明').replace('href="extension.html">扩展图册','href="gallery.html">主图册')
template=template.replace('<button id="pairTab"','<button hidden id="pairTab"').replace('}else toggle(false)','}else toggle(true)')
for k,v in [('DATA',items),('PAIRS',[]),('COUNT',counts),('AREAS',list(groups))]:
    template=template.replace('__'+k+'__',json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
(root/'extension.html').write_text(template,encoding='utf8')
(root/'extension-counts.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf8')
print(counts)
