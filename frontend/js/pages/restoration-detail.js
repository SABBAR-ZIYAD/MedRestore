import '../layout.js';import{api,download,imageUrl}from'../api.js';import{requireSession}from'../auth.js';import{showError,date,action}from'../layout.js';
const id=location.pathname.split('/').pop(),message=document.querySelector('#page-message'),statusBox=document.querySelector('#job-status'),actions=document.querySelector('#job-actions'),imageActions=document.querySelector('#image-actions');let timer=null,active=true,loading=false,originalId=null,resultId=null;
const timeline=document.querySelector('#job-timeline'),update=document.querySelector('#job-update');let previousStatus=null;
function renderTimeline(status){const stages=['PENDING','PROCESSING',status==='FAILED'?'FAILED':'COMPLETED'];const current=stages.indexOf(status);timeline.replaceChildren();for(const [index,stage] of stages.entries()){const item=document.createElement('li');item.textContent={PENDING:'Queued',PROCESSING:'Processing',COMPLETED:'Completed',FAILED:'Failed'}[stage];item.className=index<current?'done':index===current?`current ${stage.toLowerCase()}`:'';if(index===current)item.setAttribute('aria-current','step');timeline.append(item)}}
window.addEventListener('pagehide',()=>{active=false;if(timer)clearTimeout(timer);for(const img of document.querySelectorAll('.compare img')){if(img.src.startsWith('blob:'))URL.revokeObjectURL(img.src)}});
async function showImage(elementId,assetId,stateId){
  const img=document.querySelector(elementId),state=document.querySelector(stateId);
  const dimensions=elementId==='#result-image'?document.querySelector('#result-dimensions'):null;
  if(!assetId){img.hidden=true;img.dataset.asset='';state.textContent='Image unavailable or expired.';if(dimensions)dimensions.textContent='';return}
  if(img.dataset.asset===assetId)return;
  let url;
  try{
    url=await imageUrl(assetId);
    if(img.src.startsWith('blob:'))URL.revokeObjectURL(img.src);
    img.src=url;
    await img.decode();
    img.dataset.asset=assetId;
    img.hidden=false;
    state.textContent='';
    if(dimensions)dimensions.textContent=` · ${img.naturalWidth} × ${img.naturalHeight} pixels`;
  }catch{
    if(url)URL.revokeObjectURL(url);
    img.dataset.asset='';
    img.hidden=true;
    state.textContent='Image unavailable or expired.';
    if(dimensions)dimensions.textContent='';
  }
}
function buttonDownload(label,assetId){const button=action(label,()=>download(assetId).catch(e=>showError(message,e)));imageActions.append(button)}
function schedule(ms=2000){if(active)timer=setTimeout(load,ms)}
async function load(){if(!active||loading)return;loading=true;try{const job=await api(`/restorations/${id}`);if(!active)return;message.textContent='';renderTimeline(job.status);if(job.status!==previousStatus){update.textContent={PENDING:'Job queued.',PROCESSING:'Restoration is processing.',COMPLETED:'Restoration completed.',FAILED:'Restoration failed.'}[job.status]||`Job status: ${job.status}`;previousStatus=job.status}statusBox.replaceChildren();const lines=[['Status',job.status],['Mode',job.mode],['Model',`${job.model?.name||'—'} ${job.model?.version||''}`],['Created',date(job.createdAt)],['Attempts',String(job.attemptCount)],['Completed',date(job.completedAt)]];for(const [name,value] of lines){const p=document.createElement('p');const strong=document.createElement('strong');strong.textContent=`${name}: `;p.append(strong,document.createTextNode(value));statusBox.append(p)}if(job.failureReason){const p=document.createElement('p');p.className='error';p.textContent=`Restoration failed: ${job.failureReason.replaceAll('_',' ').toLowerCase()}.`;statusBox.append(p)}if(job.sourceStorageMode==='TEMPORARY'){const p=document.createElement('p');p.className='muted';p.textContent='Temporary images expire under the 24-hour retention policy.';statusBox.append(p)}originalId=job.sourceAvailable?job.sourceAssetId:null;resultId=job.status==='COMPLETED'&&job.resultAvailable?job.resultAssetId:null;await Promise.all([showImage('#original-image',originalId,'#original-state'),showImage('#result-image',resultId,'#result-state')]);imageActions.replaceChildren();if(originalId)buttonDownload('Download original',originalId);if(resultId)buttonDownload('Download result',resultId);actions.querySelector('[data-retry]')?.remove();if(job.status==='FAILED'&&job.retryEligible){const retry=action('Retry restoration',async()=>{if(!confirm('Create a new restoration job using the same image and model?'))return;retry.disabled=true;retry.textContent='Creating job…';try{const next=await api(`/restorations/${id}/retry`,{method:'POST'});location.assign(`/restorations/${next.jobId}`)}catch(e){showError(message,e);retry.disabled=false;retry.textContent='Retry restoration'}});retry.dataset.retry='';retry.className='primary';actions.prepend(retry)}if(job.status==='PENDING'||job.status==='PROCESSING')schedule()}catch(e){showError(message,e);update.textContent='Could not check the job. Trying again shortly.';schedule(5000)}finally{loading=false}}
if(await requireSession())load();
