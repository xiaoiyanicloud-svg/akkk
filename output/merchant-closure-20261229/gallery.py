"""生成可断网打开的验收图册。只取最终同名实拍，并检查每张图片与视口。"""
import collections
import json
from pathlib import Path
import re
import struct
import shutil

root=Path(__file__).resolve().parent
old=root.parent/'merchant-audit-20261229'
def rows(n):
    return [json.loads(x) for x in (root/n).read_text(encoding='utf8').splitlines() if x]
found={}
seen=rows('viewports.jsonl')
for r in seen:
    assert r['width']==r['inner']==r['outer'] and not r['clipped'],r
    found[r['id'],r['width']]=r
paths={f"{k}-{w}.png" for k,w in found}
assert {p.name for p in (root/'screens').glob('*.png')}==paths
names={'owner':'首店 · 混传','manual':'手动模式','intake':'续办与边界','natural':'普通说明书','revise':'四栏与改版',
       'boxing':'装箱与尺寸','amazon':'站内支持','stopped':'停发导出','labcase':'异常与旧版'}
sections={
    '开店与交资料':'bootstrap draft',
    '异常与续办':'intake cancel more paging resume',
    '原文与差异':'layout measure older',
    '核准与签发':'publish manual amazon first boxing',
    '四栏与换版':'sections rerelease',
    '买家与客服':'buyer staff compare contact',
    '批印与备份':'delivery package offline',
    '停发与重签':'pause stale reactivate reclosed'}
category={t:c for c,s in sections.items() for t in s.split()}
prompts=['湿巾擦拭','无关问题','换后仍亮','免费补发','查看换芯提示','已试未解','查看滤芯位置','缺说明卡','危险信号']
stages=dict(review='核准清单',trials='试走进度',walk1='第一条试走',walk2='继续试走',q='试走问答',checklist='清单实操',
            sign='签发前确认',receipt='签发回执',buyer='原码回读',probe='公开试问')
labels=dict(line.split(' ',1) for line in """01-login 工作台登录
02-landing 新账号落点
03-empty 空店工作台
04-start 从已有资料起步
05-mixed 六件混传与去重
06-inspect 查看首份初稿
07-preview 原件预览
07-purpose 确认用途
07-new-tab 新标签续办
10-gate 建稿与签发能力
11-review-disabled 核准与禁写提示
12-desk 机型工作台
12-lookup 适配核实入口
20-retry 丢回执后重试
21-normal 普通资料整理
22-read 逐件阅读范围
23-pages 201 页及不完整资料
24-17-files 17 件分批选择
25-multi 多款选一
26-conflict 同款原文冲突
27-broken 损坏图片
27-inline 步骤内附图
28-inline-save 正文、配图与别名
29-attachment-draft 附件写入私稿
30-cancel-queue 在队列中取消
30-cancel-continue 其余文件继续传
30-edit-manual 手工录入原文
31-manual 手动保存私稿
31-recovered 找回未决回执
31-confirmed 核对原件入库
32-offline 成品预览断网
33-edit-one 只编辑一个目标
34-amazon-ai 站内助手
34-amazon-service 站内服务
34-compare 新旧依据逐项对照
35-conflict 并发改稿冲突
35-paragraphs 七行说明与部件代号
35-source 按原文核实
35-pending 签发回执待核
36-source 四栏初稿及原文
36-kept 保留输入并重新选择
40-manual 说明书定位
40-more 更多原件
40-older 跨页取回旧图
41-list 随箱清单
41-unbox 找到后回到清单
41-pinned 引用指定图片版本
42-offline 断网停止下一步
42-use 确认操作结果
42-return 新浏览器重新进入
42-resumed 从已完成进度接续
43-failed 已试未解
43-handoff 可编辑交接摘要
43-rejected 联系提示写入被拒
44-check 核对随箱物品
44-parts 无政策时交接
44-concurrent 联系信息冲突保留输入
45-live 最新服务联系
45-service 联系原店铺
47-team 开通客服
48-cs 客服接待
49-cs-follow 待跟进
50-follow-queue 多会话队列
51-code 口令核对
61-sticker 样贴预检
62-returned 退回复核
63-passed 验样通过
64-settings 版式与批次
65-inventory 确认批印
65-offline 下载本机副本
66-report 周报
66-savings 省钱看板
67-amazon 站内支持离线包
67-offline1 第一版离线包
67-offline2 第二版离线包
67-stopped 停发包无正文
68-amazon 导出站内版
68-changed-sample 样贴改版
68-outdated 旧验样失效
68-offline2 导出第二版
68-stopped 停发后再导出
69-version 版本历史
70-existing 停发前打开的页面
70-locked 停发后重新扫码
70-suspended 暂停分发
71-restore 复制到私稿
71-restored 新私稿未签发
72-post-copy 回读停发状态
72-recheck 重新核准
75-suspend 商家暂停
75-category 栏目重验
75-open 旧页首次展开
75-next 推进前重验
75-service 服务页重验
75-parts 补件页重验
75-ask 助手重验
75-merchant 商家成品失效
75-new 新扫码受阻
76-reuse 复核原有效稿
77-large 约 19 MiB 单件
77-isolated 单件失败隔离
77-only 仅采用本款
77-six 从六个型号选一款
78-group 任务组图
78-order-blocked 图文次序未核
78-order-locate 定位第 37 页
78-order-reviewed 已人工核对页码
78-packs 区分包装与替换包
78-read-limits 文件读取上限
79-measure-match 多语同量
79-measure-different 仅暂缓冲突数值
80-empty 旧版空稿
80-printer 打印机与模板
80-saved 仅保存选中内容
80-select 按原文选择导入
81-quantity-source 随箱量与步骤用量
82-kit 开箱与用量
82-installed 预装组件
82-contact 预装组核对与交接
83-default 关闭本机签发
83-read 默认模式原码仍可读""".splitlines())
def label(k):
    if k in labels:return labels[k]
    if k.startswith('00-'):return '运营开通 · '+names[k.split('-')[1]]
    if k.startswith('67-') and k.endswith('-end'):return labels[k[:-4]]+' · 页尾'
    if k.startswith('32-') and k[3] in '12':
        _,v,key,num=k.split('-')
        title={'manual':'产品说明书','installation':'安装指南','operation':'操作保养','troubleshooting':'故障排查'}[key]
        return f'第 {v} 版 · {title} · {num}'
    if k.startswith('46-ai'):
        return '助手 · '+['换芯提示','已试未解','湿巾擦拭','缺说明卡','免费补发','联系方式','开箱清单','高危刷新'][int(k[-1])]
    if k.startswith('52-'):return ('买家' if 'fresh' in k else '商家试问')+' · '+prompts[int(k[-1])]
    return stages[k[3:]]

data=[]
for (k,w),r in found.items():
    assert re.fullmatch('[a-z0-9-]+',k)
    file=f'screens/{k}-{w}.png'
    with (root/file).open('rb') as f:
        width,h=struct.unpack('>II',f.read(24)[16:24])
    assert width==w and h==(820 if w<600 else 900)
    who=k.split('-')[1] if k.startswith('00-') else r['who']
    group=category[r['mode']] if not k.startswith('00-') else category['bootstrap']
    data.append([k,w,label(k),group,names[who],r['mode'],file])
pairs=[
 ('05-mixed','05-mixed',600,'混传六件','逐件给出处理方法，区分已收、已选和重复。'),
 ('07-new-tab','07-new-tab',600,'换标签续办','已收的原件按店铺、账号和机型定位。'),
 ('24-17-files','24-17-files',600,'一次选择 17 件','明确本轮上限，剩余原件可以分批整理。'),
 ('28-inline-save','28-inline-save',600,'步骤中附图','保存后保留步骤、原文和别名。'),
 ('21-normal','21-normal',900,'普通文字建稿','按可定位的段落提取，未证实的内容保留待核。'),
 ('55-same-title','34-compare',900,'更新同名目标','明确选择原位修订，对照新旧原件与用途。'),
 ('46-ai2','46-ai2',390,'机身能用湿巾擦拭吗','缺少依据时转人工，避免误导商家或买家。'),
 ('75-open','75-open',390,'停发后展开旧目录','披露前重验，旧窗口收起失效的步骤。'),
 ('61-sticker','61-sticker',900,'样贴与批印','批次或版式变化时先锁定，验样后再开放。'),
 ('78-offline-local','67-offline2',900,'断网打开本机副本','四个目标的标题、步骤与结果可查。受控图片仍需联网。')]
comparisons=[]
for oldid,k,w,title,desc in pairs:
    name=f'screens/{oldid}-{w}.png'
    assert (old/name).is_file() and (k,w) in found
    comparisons.append([title,desc,'../'+old.name+'/'+name,f'screens/{k}-{w}.png',w])
main=len(data)
extra=root/'results'
extra.mkdir(exist_ok=True)
def frame(origin,key,width,title,area,who,mode):
    assert origin.is_file(),origin.name
    size=struct.unpack('>II',origin.read_bytes()[16:24])
    assert size==(width,820 if width<600 else 900),origin.name
    dest=extra/f'{key}-{width}.png'
    shutil.copyfile(origin,dest)
    data.append([key,width,title,area,who,mode,dest.relative_to(root).as_posix()])
# 末轮构建包只收录关键帧，逐屏宽度和整轮状态见 replay 文件。
if (root/'replay-summary.json').is_file():
    sections['构建包复验']='release'
    final=root/'lab/release-replay-scale/screens'
    for key in ('03-empty','05-mixed','07-new-tab','20-retry','27-inline','28-inline-save','35-paragraphs','35-receipt',
                '36-buyer','34-compare','37-receipt','42-resumed','63-passed','67-offline2','75-open','76-receipt',
                '78-order-locate','79-measure-different','80-saved','82-kit','83-read'):
        widths=[w for w in (600,390,900,320,1440) if (final/f'{key}-{w}.png').is_file()]
        assert widths,key
        w=widths[0]
        who=found[key,w]['who']
        frame(final/f'{key}-{w}.png','final-'+key,w,'成包复测 · '+label(key),'构建包复验',names[who],'release')
final_count=len(data)-main
if (root/'compat-routes.jsonl').is_file():
    sections['旧版买家实测']='compat'
    for key,title in {'landing':'无时长只展示步数','unboxing':'未提供清单','steps_unboxing_install':'底座标记核对',
        'result':'丢回执后重试成功','steps_daily_operation':'未配置保养','faults':'未配置排障','ai':'本款真实标题',
        'parts':'无政策联系原店','service':'按稿展示服务说明','voucher':'没有原申请回执','choose':'无法匹配的批次',
        'revision':'换版重新核对规格'}.items():
        for w in ([390] if key=='result' else [320,390,430]):
            frame(root/'lab'/f'compat-{key}-{w}.png','compat-'+key.replace('_','-'),w,title,'旧版买家实测',
                  '多批次' if key in ('choose','revision') else '单项说明','compat')
total=dict(main=main,release=final_count,legacy=len(data)-main-final_count,screens=len(data),scenes=len({r[0] for r in data}),samples=len(seen),viewport=dict(sorted(collections.Counter(r[1] for r in data).items())),overflows=0,
           comparisons=len(pairs),browser_errors=sum(r['step']=='pageerror' for r in rows('observations.jsonl')))
assert total['browser_errors']==0
template=(root/'gallery-template.html').read_text(encoding='utf8')
def encode(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
for k,value in [('DATA',data),('PAIRS',comparisons),('COUNT',total),('AREAS',list(sections))]:
    template=template.replace('__'+k+'__',encode(value))
(root/'gallery.html').write_text(template,encoding='utf8')
(root/'screen-counts.json').write_text(json.dumps(total,ensure_ascii=False,indent=2),encoding='utf8')
print(total)
