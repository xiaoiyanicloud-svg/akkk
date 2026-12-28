import { computed, onBeforeUnmount, ref } from 'vue'
import type { MaterialCategory, SourceVersionDTO } from '../../types'
import { apiListSources, apiUploadSource, apiBindSource, apiDownloadSource } from '../../utils/api'
import { lookupKey } from './lookupStudio'
import { readableError, type Packet } from './guideIntake'

export type UploadJob = {
  file?:File
  text?:string
  replace?:SourceVersionDTO
  receipt:string
  error?:string
}
export const isImage=(packet:Packet)=>packet.source.mime.startsWith('image/')
export const displayable=(packet:Packet)=>isImage(packet)&&packet.grant.rights.includes('display_copy')&&packet.grant.rights.includes('public_display')
export const fileLabel=(packet:Packet)=>packet.source.original_name+' · v'+packet.source.version_no
export function useGuidePacket(productId:()=>string|undefined, changed:()=>void){
  const inbox=ref<Packet[]>([])
  const selected=ref<string[]>([])
  const errors=ref<UploadJob[]>([])
  const uploading=ref(false)
  const info=ref('')
  const selection=computed(()=>selected.value.flatMap(id=>inbox.value.filter(p=>p.source.source_version_id===id)))
  const urls=ref<Record<string,string>>({})
  const images=computed(()=>inbox.value.filter(displayable))
  const pending=new Set<string>()
  let alive=true
  function wrap(source:SourceVersionDTO):Packet|undefined {
    if(source.ingest_state!=='ready'||source.blocked_at) return
    const now=Date.now()
    const grants=source.bindings.filter(g=>g.decision!=='revoke'&&g.redaction_state!=='pending'
      &&g.rights.includes('internal_read')&&(!g.product_id||g.product_id===productId())
      &&(!g.valid_from||Date.parse(g.valid_from)<=now)&&(!g.valid_until||Date.parse(g.valid_until)>now))
    grants.sort((a,b)=>Number(b.rights.includes('public_display'))-Number(a.rights.includes('public_display')))
    if(grants.length) return {source,grant:grants[0]!}
  }
  let loadVersion=0
  async function load(){
    const version=++loadVersion
    const result=await apiListSources()
    if(!alive||version!==loadVersion)return
    const next=result.items.flatMap(s=>wrap(s)||[])
    for(const [id,url] of Object.entries(urls.value)){
      const old=inbox.value.find(p=>p.grant.binding_id===id)
      if(old&&next.some(p=>p.grant.binding_id===id&&p.grant.grant_rev===old.grant.grant_rev
          &&p.source.source_version_id===old.source.source_version_id))continue
      URL.revokeObjectURL(url)
      delete urls.value[id]
    }
    inbox.value=next
  }
  function restore(ids:string[]){
    selected.value=ids.filter(id=>inbox.value.some(p=>p.source.source_version_id===id))
    if(ids.length!==selected.value.length) info.value='有原件已撤权、受限或不属于本款，请重新选择。'
  }
  function include(packet:Packet,replace?:SourceVersionDTO){
    const duplicate=selection.value.find(p=>p.source.digest===packet.source.digest)
    if(duplicate&&!replace){info.value=fileLabel(duplicate)+' 已在本次选择中，不重复整理。';return}
    selected.value=selected.value.filter(id=>!replace||id!==replace.source_version_id)
    if(!selected.value.includes(packet.source.source_version_id))selected.value.push(packet.source.source_version_id)
    changed()
  }
  function remove(packet:Packet){
    selected.value=selected.value.filter(id=>id!==packet.source.source_version_id)
    changed()
  }
  function clearImages(){
    Object.values(urls.value).forEach(u=>URL.revokeObjectURL(u))
    urls.value={}
  }
  async function preview(p:Packet){
    const id=p.grant.binding_id
    if(urls.value[id]||pending.has(id))return
    pending.add(id)
    try {
      const blob=await apiDownloadSource(p.source.source_version_id)
      if(alive&&inbox.value.some(q=>q.grant.binding_id===id&&q.grant.grant_rev===p.grant.grant_rev
        &&q.source.source_version_id===p.source.source_version_id))urls.value[id]=URL.createObjectURL(blob)
    } finally {pending.delete(id)}
  }
  async function send(jobs:UploadJob[]){
    if(uploading.value)return
    uploading.value=true
    info.value=''
    try{
      for (const job of jobs){
        if(!alive) break
        errors.value=errors.value.filter(s=>s.receipt!==job.receipt)
        try{
          const {receipt}=await apiUploadSource({
            receipt_key:job.receipt, product_id:productId(),file:job.file,pasted_text:job.text,
            pasted_name:job.text?'粘贴资料.txt':undefined,
            source_id:job.replace?.source_id,expected_version_no:job.replace?.version_no,
          })
          if(!alive)break
          const packet=wrap(receipt)
          if(!packet)throw new Error('收件已完成，需先在收件箱检查用途及权限。')
          inbox.value=[packet,...inbox.value.filter(q=>q.source.source_version_id!==receipt.source_version_id)]
          include(packet,job.replace)
        }catch(e){ errors.value.push({...job,error:readableError(e)}) }
      }
    }finally{uploading.value=false}
  }
  async function authorize(p:Packet){
    if(!isImage(p)||displayable(p))return
    await changeGrant(p,p.grant.purpose_tags,true)
  }
  async function changeGrant(p:Packet,tags:MaterialCategory[],display=false){
    const b=p.grant
    const {binding}=await apiBindSource(p.source.source_id,{
      version_no:p.source.version_no,request_key:lookupKey(),decision:'grant',
      binding_id:b.binding_id,expected_grant_rev:b.grant_rev,
      product_id:b.product_id,context_key:b.context_key,purpose_tags:tags,
      redaction_state:b.redaction_state,ai_allowed:b.ai_allowed,
      rights:display?[...new Set([...b.rights,'display_copy' as const,'public_display' as const])]:b.rights,
      allowed_channels:b.allowed_channels,allowed_locales:b.allowed_locales,
      valid_from:b.valid_from,valid_until:b.valid_until,permitted_ranges:b.permitted_ranges,allowed_run_id:b.allowed_run_id,
    })
    if(!alive)return
    p.grant=binding
    changed()
  }
  onBeforeUnmount(()=>{alive=false;clearImages()})
  return {selection,selected,images,info,errors,inbox,urls,uploading,include,remove,restore,load,preview,send,authorize,changeGrant}
}
