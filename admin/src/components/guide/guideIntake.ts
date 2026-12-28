import { authFetch } from '../../utils/api'
import { useAuthStore } from '../../stores/useAuthStore'
import type { MaterialCategory, SourceBindingDTO, SourceVersionDTO, RequiredTrialDTO } from '../../types'
import { lookupKey } from './lookupStudio'
import type { GuideFacts, SharedTaskSnapshot } from '@shared/task-runner/taskRunnerModel'

export const guideSections = {
  install: '安装教程', use: '使用教程', manual: '产品说明书', fault: '故障排查',
}
export type Section = keyof typeof guideSections
export const sectionKeys = Object.keys(guideSections) as Section[]
export const materialSections:Record<MaterialCategory, Section> = {
  operation:'use', installation:'install', manual:'manual', troubleshooting:'fault',
}
export type WizardMode = 'new' | 'current' | 'edit' | 'probe'
export type Binding = Pick<SourceBindingDTO,'binding_id'|'grant_rev'>
export type Packet = {source:SourceVersionDTO, grant:SourceBindingDTO}
export interface SourceFile {
  binding_id:string
  name:string
  status:'read'|'image'|'unread'
  reason:string
  lines:{line:number, text:string, page?:number}[]
}
export type Step = {
  title:string, instruction:string, expected_result:string, photo_id?:string, wrong_id?:string, wrong_tip?:string,
  x?:number, y?:number, location?:string, help_question?:string, help_text?:string,
}
export interface DraftTarget {
  key:string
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
  scope:'product'|'accessory'
}
export interface GuideModel {code:string,name:string,brand:string,product_id?:string}
export interface Intake {
  digest:string
  models:GuideModel[]
  selected?:string
  targets:DraftTarget[]
  files:SourceFile[]
  conflicts:{title:string, options:string[]}[]
  notices:string[]
  source:'local_rule'|'manual'
}
export interface IntakeRequest { bindings:Binding[], consent:boolean, model_code?:string }
export interface Receipt {binding_id:string,line:number,text:string}
export interface RecordTarget extends DraftTarget {
  item_id:string,rev:number,approved:boolean,online:boolean,source:string,excerpt:string,
  required_duties:string[],receipts:Receipt[],valid:boolean
}
export interface Draft {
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
}
export type Review = {
  item_id:string, rev:number, confirmed:boolean, duties:string[], person:string, receipt_id?:string, receipt_line?:number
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
export function readPending(id?:string):PendingIntake|undefined {
  try {
    const raw = sessionStorage.getItem(pendingKey(id))
    const value = raw && JSON.parse(raw)
    return value && Array.isArray(value.sources) && ['files','work','trial','receipt'].includes(value.stage) ? value : undefined
  }catch { return undefined }
}
export function writePending(id:string|undefined,value?:PendingIntake){
  try {
    if(value) sessionStorage.setItem(pendingKey(id),JSON.stringify(value))
    else sessionStorage.removeItem(pendingKey(id))
    return true
  } catch { return false }
}
export function draftPayload(row:DraftTarget):DraftTarget {
  const {key,binding_id,line,category,kind,title,summary,prerequisite,aliases,steps,failure,related,photo_id,scope}=row
  return JSON.parse(JSON.stringify({key,binding_id,line,category,kind,title,summary,prerequisite,aliases,steps,failure,related,photo_id,scope}))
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
export const inspectIntake=(body:IntakeRequest,signal:AbortSignal)=>post<Intake>(root+'/guide-intake/inspect',body,signal)
export const adoptIntake=(body:IntakeRequest & {
  model_code:string,name:string,brand:string,digest:string,request_key:string,targets:DraftTarget[],
  product_id?:string,expected_revision?:number,device_id?:string,
})=>post<Draft>(root+'/guide-intake/adopt',body)
export const getDraft=(id:string)=>authFetch<Draft>(productPath(id)+'/guide-draft',{cache:'no-store'})
export const reviewDraft=(id:string,items:Review[],request_key:string)=>
  post<Draft>(productPath(id)+'/guide-review',{request_key,items})
export const editDraft=(id:string,target:DraftTarget,expected_revision:number,request_key:string)=>
  post<Draft>(productPath(id)+'/guide-edit',{request_key,target,expected_revision})
export const trialEvent=(id:string,snapshot:string,session:string,event_type:string,payload:object)=>
  post<TrialEvent>(productPath(id)+'/candidates/'+encodeURIComponent(snapshot)+'/trial-sessions/'+encodeURIComponent(session)+'/events',{event_type,payload})
export const askOfficial=(id:string,event_id:string,question:string,facts?:GuideFacts,confirmed=false)=>
  post<PublicAnswer>('/api/h5/ai-assist',{model_id:id,lang:'zh',event_id,question,mode:'local',facts,confirmed})
export const readOfficial=(id:string)=>authFetch<SharedTaskSnapshot>('/api/h5/models/'+encodeURIComponent(id)+'/published?target=lookup&lang=zh',{cache:'no-store'})

