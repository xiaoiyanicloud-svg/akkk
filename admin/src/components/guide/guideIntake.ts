import { authFetch } from '../../utils/api'
import { useAuthStore } from '../../stores/useAuthStore'
import type { MaterialCategory, SourceBindingDTO, SourceVersionDTO, RequiredTrialDTO } from '../../types'
import { lookupKey } from './lookupStudio'
import type { GuideFacts, GuideGuidance, SharedTaskSnapshot } from '@shared/task-runner/taskRunnerModel'

export const guideSections = {
  install: '安装教程', use: '使用教程', manual: '产品说明书', fault: '故障排查',
}
export type Section = keyof typeof guideSections
export const sectionKeys = Object.keys(guideSections) as Section[]
export const materialSections:Record<MaterialCategory, Section> = {
  operation:'use', installation:'install', manual:'manual', troubleshooting:'fault',
}
export type WizardMode = 'new' | 'current' | 'edit' | 'probe' | 'trial'
export type Binding = Pick<SourceBindingDTO,'binding_id'|'grant_rev'>
export type Packet = {source:SourceVersionDTO, grant:SourceBindingDTO}
export interface SourceFile {
  binding_id:string
  name:string
  status:'read'|'image'|'unread'
  reason:string
  unit?:'page'|'paragraph'|'char'
  page_count?:number
  read_pages?:number[]
  unread_pages?:number[]
  visual_pages?:number[]
  lines:{line:number, text:string, page?:number,position?:string}[]
}
export type Step = {
  title:string, instruction:string, expected_result:string,
  x?:number, y?:number, location?:string, help_question?:string, help_text?:string,
}
// 旧稿未声明用途时仅内部核对。未知顺序、重复项及单独的 assistant 都不能扩大权限。
export type Visibility = [] | ['public'] | ['public','assistant']
export function visibilityOf(v:unknown):Visibility {
  if(!Array.isArray(v)||v[0]!=='public')return []
  if(v.length===1)return ['public']
  return v.length===2&&v[1]==='assistant'?['public','assistant']:[]
}
export function visibilityLabel(v:unknown){
  return ['仅内部核对','仅买家查看','买家查看及小灵引用'][visibilityOf(v).length]!
}
export function visibilityChange(v:unknown,permission:'public'|'assistant',event:Event):Visibility {
  const checked=(event.target as HTMLInputElement).checked
  if(permission==='public')return checked?['public']:[]
  if(!visibilityOf(v).length)return []
  return checked?['public','assistant']:['public']
}
export interface DraftTarget {
  guidance?:GuideGuidance
  key:string
  visibility:Visibility
  binding_id:string
  line:number
  category:Section
  kind:'action'|'checklist'|'professional'|'diagram'|'reference'|'diagnose'
  title:string
  summary:string
  prerequisite:string
  aliases:string[]
  steps:Step[]
  failure:string
  related?:string
  photo_id?:string
  wrong_id?:string
  wrong_step?:number
  scope:'product'|'accessory'
}
export interface GuideModel {code:string,name:string,brand:string,product_id?:string,origin?:{binding_id:string,line:number}}
type PendingCode={binding_id:string,line:number,source:string,codes:string[],reason:'accessory'|'unknown'}
// 单次工作台跳转，仅留在本页内存，不跨账号、企业或机型。
let goToSource=''
export function requestLookup(id:string){goToSource=pendingKey(id)}
export function takeLookup(id:string){
  if(!goToSource||goToSource!==pendingKey(id))return false
  goToSource=''
  return true
}
type Annotation = {binding_id:string, category:Section, status:'适用'|'不适用', source:string, line:number}
export function sectionStatus(category:Section, notes:Annotation[]=[], hasContent=false){
  const matches=notes.filter(a=>a.category===category)
  const ref=matches.map(a=>a.source+' 第 '+a.line+' 行').join('、')
  const excluded=matches.some(a=>a.status==='不适用')
  if(excluded&&(hasContent||matches.some(a=>a.status==='适用')))
    return {status:'待核对',text:'适用性与已有内容不一致，请核对'+ref}
  if(hasContent)return
  if(excluded)return {status:'不适用',text:'原件标注 · '+ref}
  if(ref)return {status:'待补资料',text:'原件标注适用 · '+ref}
  return {status:'未提供',text:'暂无本栏内容，可补充资料'}
}
export interface Intake {
  comparisons?:{title:string,total:number,conflict:boolean,origins:{source:string,binding_id:string,line:number,label:string,value:string}[]}[]
  pending_codes?:PendingCode[]
  guidance?:Record<string,GuideGuidance>
  applicability?:Annotation[]
  digest:string
  models:GuideModel[]
  selected?:string
  targets:DraftTarget[]
  files:SourceFile[]
  conflicts:{title:string, options:string[], keys:string[]}[]
  notices:string[]
  source:'local_rule'|'manual'
}
export interface IntakeRequest { bindings:Binding[], consent:boolean, model_code?:string }
export interface Receipt {binding_id:string,line:number,text:string}
export interface RecordTarget extends DraftTarget {
  origin?:string
  context?:{line:number,label:string,text:string}[]
  checked_pages?:number[]
  related_stale?:boolean
  related_rev?:number
  titles?:string[]
  item_id:string,rev:number,approved:boolean,online:boolean,source:string,excerpt:string,
  required_duties:string[],receipts:Receipt[],valid:boolean
}
export interface Draft {
  pending_codes?:PendingCode[]
  pending_codes_total?:number
  pending_trial?:{snapshot_id:string,passed:number,total:number,created_at:string,expires_at:string}|null
  image_sources?:Record<string,string>
  live_contact?:Record<string,string>
  contact_version?:string
  applicability?:Annotation[]
  can_trial:boolean
  has_published_guide:boolean
  product_id:string
  model_code:string
  name:string
  brand:string
  state_event_id:string|null
  revision:number
  channel:string
  audience_keys:string[]
  targets:RecordTarget[]
  device_id?:string
  device_source_id?:string
}
export type Review = {
  item_id:string, rev:number, confirmed:boolean, visibility:Visibility, duties:string[], person:string, receipt_id?:string, receipt_line?:number
}
export type GuideTrial = Omit<RequiredTrialDTO,'path_kind'|'expected_terminal'> & {
  path_kind:string,expected_terminal:string,question?:string
}
export type PublicAnswer = {
  result:string, answer:string, source:string, citation?:{title:string,text:string},
  task_ref?:string, reason?:string, missing?:string, options?:string[], event_id?:string
  facts?:GuideFacts, expected_marking?:string
}
export type TrialEvent = {answer?:PublicAnswer|string,progress:{can_pass:boolean}}
export interface PendingIntake {
  sources:string[]
  unconfirmed?:string[]
  product_id?:string
  target_id?:string
  stage:'files'|'work'|'trial'|'receipt'
  snapshot_id?:string
  receipt_key?:string
}
export function pendingKey(id?:string){
  const auth=useAuthStore()
  return ['guide-intake',auth.merchant?.id,auth.user?.id,id||''].join(':')
}
const safeId=(v:unknown):v is string=>typeof v==='string'&&/^[a-z0-9_.:-]{1,128}$/i.test(v)
const ids=(value:unknown)=>Array.isArray(value)?value.filter(safeId).slice(0,16):[]
// 早期版本曾将首发续办写在新建入口。只允许对应机型接续，新产品不能串入已有机型。
export function readPending(id?:string):PendingIntake|undefined {
  const saved=pendingAt(id)
  if(!id)return saved?.product_id ? undefined : saved
  if(saved)return saved
  const old=pendingAt()
  return old?.product_id===id ? old : undefined
}
export function pendingAt(id?:string):PendingIntake|undefined {
  try {
    const name=pendingKey(id)
    let raw=sessionStorage.getItem(name)
    try{raw=localStorage.getItem(name)||raw}catch{ /* 禁止持久存储时仅本页续办 */ }
    if(!raw)return
    const value=JSON.parse(raw)
    if(!value||!Array.isArray(value.sources)||!['files','work','trial','receipt'].includes(value.stage)
      ||(value.expires&&Number(value.expires)<Date.now())
      ||(id&&value.product_id&&id!==value.product_id))return
    return {sources:ids(value.sources),unconfirmed:ids(value.unconfirmed),stage:value.stage,
      product_id:safeId(value.product_id)?value.product_id:undefined,target_id:safeId(value.target_id)?value.target_id:undefined,
      snapshot_id:safeId(value.snapshot_id)?value.snapshot_id:undefined,receipt_key:safeId(value.receipt_key)?value.receipt_key:undefined}
  }catch { return undefined }
}
export function writePending(id:string|undefined,value?:PendingIntake){
  const name=pendingKey(id)
  // 只写白名单中的位置和请求键。原件、正文、草稿输入与核准人不写入浏览器。
  const raw=value?JSON.stringify({sources:ids(value.sources),unconfirmed:ids(value.unconfirmed),
    stage:value.stage,product_id:value.product_id,target_id:value.target_id,snapshot_id:value.snapshot_id,
    receipt_key:value.receipt_key,expires:Date.now()+7*86400000}):undefined
  try{
    if(raw)localStorage.setItem(name,raw)
    else localStorage.removeItem(name)
    sessionStorage.removeItem(name)
    return true
  }catch{
    try{
      if(raw)sessionStorage.setItem(name,raw)
      else sessionStorage.removeItem(name)
      return true
    }catch{return false}
  }
}
export function draftPayload(row:DraftTarget):DraftTarget {
  const {key,binding_id,line,category,kind,title,summary,prerequisite,aliases,failure,related,photo_id,scope}=row
  const visibility=visibilityOf(row.visibility)
  const steps=row.steps.map(({title,instruction,expected_result,x,y,location,help_question,help_text})=>
    ({title,instruction,expected_result,x,y,location,help_question,help_text}))
  return JSON.parse(JSON.stringify({key,binding_id,line,category,kind,title,summary,prerequisite,aliases,steps,failure,related,photo_id,
    wrong_id:row.wrong_id,wrong_step:row.wrong_step,scope,visibility}))
}
export function readableError(e:unknown){
  return e instanceof Error ? e.message : '连接未完成，请重试。'
}
export function replayKey(){
  let last='',key=''
  return (payload:object)=>{
    const body=JSON.stringify(payload)
    if(last!==body){key=lookupKey();last=body}
    return key
  }
}
const root='/api/v1/merchant'
const productPath=(id:string)=>root+'/products/'+encodeURIComponent(id)
const post=<T>(url:string,data:object,signal?:AbortSignal)=>authFetch<T>(url,{
  method:'POST',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal,
})
// 每次新整理都从内部开始。只有当前私稿的回执可以恢复已选用途。
export const inspectIntake=(body:IntakeRequest,signal:AbortSignal)=>post<Intake>(root+'/guide-intake/inspect',body,signal)
  .then(d=>({...d,targets:d.targets.map((t):DraftTarget=>({...t,guidance:d.guidance?.[t.key],visibility:[]}))}))
function currentDraft(d:Draft):Draft{
  const targets=d.targets.map((t):RecordTarget=>t.valid===true?{...t,visibility:visibilityOf(t.visibility)}:{
    item_id:t.item_id,key:t.item_id,rev:t.rev,category:t.category,valid:false,approved:false,online:false,
    title:'依据受限',visibility:[],summary:'',binding_id:'',source:'',excerpt:'',line:0,scope:'product',
    kind:'reference',failure:'',prerequisite:'',steps:[],aliases:[],required_duties:[],receipts:[],
  })
  return {...d,targets,device_id:targets.some(t=>t.valid)?d.device_id:undefined}
}
export type Replacement={item_id:string,expected_rev:number,replace_restricted?:boolean}
export const adoptIntake=(body:IntakeRequest & {
  model_code:string,name:string,brand:string,digest:string,request_key:string,targets:DraftTarget[],
  product_id?:string,expected_revision?:number,device_id?:string,manual_keys?:string[],replacements?:Record<string,Replacement>,layout_checks?:Record<string,number[]>,
})=>post<Draft>(root+'/guide-intake/adopt',body).then(currentDraft)
export const getDraft=(id:string)=>authFetch<Draft>(productPath(id)+'/guide-draft',{cache:'no-store'}).then(currentDraft)
export const reviewDraft=(id:string,items:Review[],request_key:string)=>
  post<Draft>(productPath(id)+'/guide-review',{request_key,items}).then(currentDraft)
export const editDraft=(id:string,target:DraftTarget,expected_revision:number,request_key:string,replacement?:Binding)=>
  post<Draft>(productPath(id)+'/guide-edit',{request_key,target,expected_revision,replacement}).then(currentDraft)
export const trialEvent=(id:string,snapshot:string,session:string,event_type:string,payload:object)=>
  post<TrialEvent>(productPath(id)+'/candidates/'+encodeURIComponent(snapshot)+'/trial-sessions/'+encodeURIComponent(session)+'/events',{event_type,payload})
export const askOfficial=(id:string,event_id:string,entry_code:string,lang:'zh'|'en'|'de',question:string,facts?:GuideFacts,confirmed=false)=>
  post<PublicAnswer>('/api/h5/ai-assist',{model_id:id,entry_code,lang,event_id,question,mode:'local',facts,confirmed})
export const readOfficial=(id:string,entry:string,lang:'zh'|'en'|'de')=>authFetch<SharedTaskSnapshot>(
  '/api/h5/models/'+encodeURIComponent(id)+'/published?'+new URLSearchParams({target:'lookup',entry,lang}),{cache:'no-store'})

