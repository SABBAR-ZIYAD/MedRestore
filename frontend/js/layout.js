import{initTheme}from'./theme.js';import{logout}from'./auth.js';import{ApiError,download,imageUrl}from'./api.js';
initTheme();
document.querySelector('[data-logout]')?.addEventListener('click',()=>logout().catch(e=>showError(document.querySelector('#page-message'),e)));
export function showError(el,error){if(!el)return;el.textContent=error instanceof ApiError?error.message:'Something went wrong. Please try again.';el.className='notice error'}
export function showNotice(el,message){if(!el)return;el.textContent=message;el.className='notice'}
export function date(value){return value?new Date(value).toLocaleString():'—'}
export function cell(row,value){const td=document.createElement('td');if(value instanceof Node)td.append(value);else td.textContent=value??'—';row.append(td);return td}
export function link(label,href){const a=document.createElement('a');a.textContent=label;a.href=href;return a}
export function action(label,handler){const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',handler);return b}
export function pager(el,result,onPage){el.replaceChildren();if(!result||result.totalPages<=1)return;const prev=action('Previous',()=>onPage(result.page-1));prev.disabled=result.page===0;const next=action('Next',()=>onPage(result.page+1));next.disabled=result.page+1>=result.totalPages;el.append(prev,document.createTextNode(` Page ${result.page+1} of ${result.totalPages} `),next)}
export function thumbnail(id,small=false){const img=document.createElement('img');img.className=`thumb${small?' small':''}`;img.alt='Private image thumbnail';imageUrl(id).then(url=>{img.src=url;img.addEventListener('load',()=>URL.revokeObjectURL(url),{once:true})}).catch(()=>{img.alt='Image unavailable'});return img}
export function bindDownload(button,id){button.addEventListener('click',()=>download(id).catch(e=>showError(document.querySelector('#page-message'),e)))}
