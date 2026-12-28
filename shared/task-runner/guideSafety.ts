// 先在本地阻断，无网络、关闭辅助或上一条请求仍在等待时也不能放行。
function compact(text: string): string {
  return text.normalize('NFKC').replace(/[\s·，,。./\\_\-\u200b-\u200f\u2060\ufeff]+/gu, '')
}

const hazards = [
  /漏电|触电|电击|冒(?:白|黑|浓|青)?烟|起火|火星|火花|焦[糊味臭]|烧焦|糊味|烧糊|鼓包|烫手|异常发热|过热|短路|漏水|明火|火烧|打火机烤/,
  /烧塑料|塑料(?:烧|焦|糊|融)|煤气味|燃气(?:味|泄漏)|液化气|高压电|强电|220v接线|短接|剪断电源线|改装(?:燃气|油路|电路|电源)|油路改装|改油路/i,
  /拆(?:开)?(?:锂电|电池|机|主机|外壳|主板|电路板)|剥开电池|电池开盖/,
  /smok(?:e|ing)|onfire|sparks?|electricshock|smells?burnt|burning|burnt(?:smell|plastic)|shortcircuit|highvoltage|openflame|uselighter|cutmains|bypassfuse|(?:fuel|gas)mod/i,
  /disassemble(?:battery|unit|motor)|open(?:lithium|casing)|brandgeruch|rauch|stromschlag|(?:akku|gehäuse)öffnen|hochspannung|kurzschluss|offeneflamme|feuerzeug|kabeldurchschneiden/i,
]

export function isGuideHazard(text: string): boolean {
  const value = compact(text)
  return hazards.some(pattern => pattern.test(value))
}

// 只检查买家编辑的正文。可信上下文只能在复验后另行附加，绝不从正文提取。
export function unsafeHandoffText(text: string): boolean {
  const value = text.normalize('NFKC').replace(/[\s\u200b-\u200f\u2060\ufeff]+/gu, '')
  return /指南上下文|["'](?:support_proof|proof)["']:|(?:[a-z][\w+.-]*:)?\/\/|(?:https?|ftp|javascript|data|mailto|tel|weixin):|www[.。]|(?:[\w-]+[.。])+(?:[a-z]{2,}|中国)(?![a-z])|(?:\d+\.){3}\d+/i.test(value)
}
