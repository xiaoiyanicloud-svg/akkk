import { computed, onBeforeUnmount, ref } from 'vue'
import type { MaterialCategory, SourceVersionDTO } from '../../types'
import { apiListSources, apiUploadSource, apiBindSource, apiDownloadSource, apiGetSourceReceipt, ApiError } from '../../utils/api'
import { lookupKey } from './lookupStudio'
import { readableError, type Packet } from './guideIntake'

export type UploadJob = {
  file?:File
  text?:string
  replace?:SourceVersionDTO
  receipt:string
  error?:string
  reselect?:boolean
}
export const BATCH_LIMIT=16
export function sizeLabel(bytes:number){
  return bytes<1024?bytes+' B':bytes<1024**2?Math.ceil(bytes/1024)+' KiB':(bytes/1024**2).toFixed(1)+' MiB'
}
export function checkFile(file?:File){
  if(!file)return ''
  const ext=file.name.substr(file.name.lastIndexOf('.')+1).toLowerCase()
  const cap=['png','jpg','jpeg','webp'].includes(ext)?10:['mov','webm','mp4'].includes(ext)?15:['txt','pdf','docx'].includes(ext)?30:0
  if(!cap)return ['xls','xlsx','csv'].includes(ext)?'请将表头和对应的行一起复制到下方原文框，或另存为 PDF。':'请改为 PDF、DOCX、UTF-8 文本、JPG、PNG、WebP、MP4、MOV 或 WebM。'
  if(!file.size)return '文件为空，请重新选择。'
  if(file.size>cap*1024**2)return '本件 '+sizeLabel(file.size)+'，上限 '+cap+' MiB。请按章节拆分或压缩。'
  return ''
}
export const isImage=(packet:Packet)=>packet.source.mime.startsWith('image/')
export const displayable=(packet:Packet)=>isImage(packet)&&packet.grant.rights.includes('display_copy')&&packet.grant.rights.includes('public_display')
export const fileLabel=(packet:Packet)=>packet.source.original_name+' · v'+packet.source.version_no
export function useGuidePacket(productId:()=>string|undefined, changed:()=>void,
  references:()=>Record<string,string>=()=>({})){
  const inbox=ref<Packet[]>([])
  const selected=ref<string[]>([])
  const errors=ref<UploadJob[]>([])
  const uploading=ref(false)
  const queue=ref<{receipt:string,name:string,bytes:number,percent:number}[]>([])
  const outcomes=ref<{id:string,name:string,reason:string}[]>([])
  const next=ref<string>()
  const loading=ref(false)
  let current:AbortController|undefined
  const cancel=()=>current?.abort()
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
    const preferred=grants.find(g=>references()[g.binding_id]===source.source_version_id)
    if(grants.length) return {source,grant:preferred||grants[0]!}
  }
  let loadVersion=0
  async function load(more=false, keep=selected.value){
    const version=++loadVersion
    loading.value=true
    try{
      const filter={product_id:productId(),unfiled:!productId(),include_unfiled:!!productId()}
      const result=await apiListSources({...filter,limit:40,before:more?next.value:undefined})
      if(!alive||version!==loadVersion)return
      // 旧稿图片可能在当前收件箱分页之外。仅按服务端核实过的标识补取，不自动勾选。
      const pinnedIds=new Set([...keep,...Object.values(references())])
      const missing=more?[]:[...pinnedIds].filter(id=>!result.items.some(p=>p.source_version_id===id))
      if(missing.length){
        for(let offset=0;offset<missing.length;offset+=BATCH_LIMIT){
          const pinned=await apiListSources({...filter,version_ids:missing.slice(offset,offset+BATCH_LIMIT)})
          if(!alive||version!==loadVersion)return
          result.items.push(...pinned.items)
        }
      }
      const incoming=result.items.flatMap(s=>wrap(s)||[])
      const list=more?[...inbox.value,...incoming]:incoming
      const fresh=[...new Map(list.map(p=>[p.source.source_version_id,p])).values()]
      for(const [id,url] of Object.entries(urls.value)){
        const old=inbox.value.find(p=>p.grant.binding_id===id)
        if(old&&fresh.some(p=>p.grant.binding_id===id&&p.grant.grant_rev===old.grant.grant_rev
            &&p.source.source_version_id===old.source.source_version_id))continue
        URL.revokeObjectURL(url)
        delete urls.value[id]
      }
      next.value=result.next||undefined
      inbox.value=fresh
    }finally{if(version===loadVersion)loading.value=false}
  }
  function restore(ids:string[]){
    const seen=new Set<string>()
    selected.value=ids.filter(id=>{
      const p=inbox.value.find(p=>p.source.source_version_id===id)
      if(!p||seen.has(p.source.digest))return false
      seen.add(p.source.digest)
      return true
    }).slice(0,BATCH_LIMIT)
    if(ids.length!==selected.value.length) info.value='部分原件已受限、重复或不在本款，请从收件箱核对。'
  }
  function include(packet:Packet,replace?:SourceVersionDTO){
    const id=packet.source.source_version_id
    const other=selection.value.filter(p=>p.source.source_version_id!==replace?.source_version_id)
    const duplicate=other.find(p=>p.source.digest===packet.source.digest)
    const reason=duplicate?'与 '+fileLabel(duplicate)+' 内容相同，未重复加入。':
      other.length>=BATCH_LIMIT?'单轮最多 16 件，本件已收，移除一件后可从收件箱加入。':''
    outcomes.value=outcomes.value.filter(row=>row.id!==id)
    if(reason){
      info.value=reason
      outcomes.value.push({id,name:packet.source.original_name,reason})
      return
    }
    selected.value=[...other.map(p=>p.source.source_version_id),id]
    info.value=''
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
  async function preview(p:Packet,refresh=false){
    const id=p.grant.binding_id
    if(pending.has(id)||(!refresh&&urls.value[id]))return
    const old=urls.value[id]
    if(old){URL.revokeObjectURL(old);delete urls.value[id]}
    pending.add(id)
    try {
      const blob=await apiDownloadSource(p.source.source_version_id)
      if(alive&&inbox.value.some(q=>q.grant.binding_id===id&&q.grant.grant_rev===p.grant.grant_rev
        &&q.source.source_version_id===p.source.source_version_id))urls.value[id]=URL.createObjectURL(blob)
    } finally {pending.delete(id)}
  }
  const unconfirmed=ref<string[]>([])
  async function reconcile(keys:string[]){
    let recovered=0,missing=0
    for(const key of keys){
      try{
        const receipt=await apiGetSourceReceipt(key)
        if(!alive)return
        const packet=wrap(receipt)
        if(!packet||receipt.receipt_key!==key){missing++;continue}
        inbox.value=[packet,...inbox.value.filter(p=>p.source.source_version_id!==receipt.source_version_id)]
        recovered++
      }catch(e){
        if(e instanceof ApiError&&e.status===404)missing++
        else throw e
      }
    }
    if(keys.length)info.value='已按回执找回 '+recovered+' 件，请从收件箱选择。'+(missing?'另有 '+missing+' 件未确认收件或已受限，请核对后重选。':'')
  }
  function dismiss(job:UploadJob){
    unconfirmed.value=unconfirmed.value.filter(key=>key!==job.receipt)
    errors.value=errors.value.filter(s=>s.receipt!==job.receipt)
  }
  async function send(jobs:UploadJob[],attachment=false):Promise<Packet[]>{
    const received:Packet[]=[]
    if(uploading.value||!alive)return received
    uploading.value=true
    info.value=''
    queue.value=jobs.map(job=>({receipt:job.receipt,name:job.file?.name||'粘贴原文',bytes:job.file?.size??new Blob([job.text||'']).size,percent:0}))
    try{
      for (const job of jobs){
        if(!alive) break
        dismiss(job)
        const issue=checkFile(job.file)
        current=new AbortController()
        try{
          if(issue)throw new Error(issue)
          if(!attachment)unconfirmed.value=[...unconfirmed.value,job.receipt].slice(-BATCH_LIMIT)
          const {receipt}=await apiUploadSource({
            receipt_key:job.receipt, product_id:productId(),file:job.file,pasted_text:job.text,
            pasted_name:job.text?'粘贴资料.txt':undefined,
            source_id:job.replace?.source_id,expected_version_no:job.replace?.version_no,
            signal:current.signal,
            onProgress:percent=>{const row=queue.value[0];if(row?.receipt===job.receipt)row.percent=percent},
          })
          if(!alive)break
          const packet=wrap(receipt)
          if(!packet||receipt.receipt_key!==job.receipt)throw new Error('收件已完成，需先在收件箱检查用途及权限。')
          dismiss(job)
          ++loadVersion
          loading.value=false
          inbox.value=[packet,...inbox.value.filter(q=>q.source.source_version_id!==receipt.source_version_id)]
          received.push(inbox.value[0]!)
          if(!attachment)include(packet,job.replace)
        }catch(e){
          if(e instanceof ApiError&&e.status<500)dismiss(job)
          if(alive)errors.value.push({...job,error:readableError(e),
            reselect:!!issue||e instanceof ApiError&&[400,413,415,422].includes(e.status)})
          if(e instanceof ApiError&&[401,403].includes(e.status))break
        }finally{queue.value.shift();current=undefined}
      }
      return received
    }finally{queue.value=[];uploading.value=false}
  }
  async function authorize(p:Packet,attachment=false){
    if(!isImage(p)||displayable(p))return
    await changeGrant(p,p.grant.purpose_tags,true,attachment)
  }
  async function changeGrant(p:Packet,tags:MaterialCategory[],display=false,attachment=false){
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
    if(!attachment)changed()
  }
  onBeforeUnmount(()=>{alive=false;cancel();clearImages()})
  return {selection,selected,images,info,errors,inbox,urls,uploading,include,remove,restore,load,preview,send,authorize,changeGrant,
    queue,outcomes,next,loading,cancel,dismiss,unconfirmed,reconcile}
}
