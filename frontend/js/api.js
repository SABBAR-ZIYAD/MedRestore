let accessToken=null;
export class ApiError extends Error{constructor(message,status=0,code='',details=[]){super(message);this.status=status;this.code=code;this.details=details}}
export function setToken(token){accessToken=token||null}
export function clearToken(){accessToken=null}
export function hasToken(){return !!accessToken}
function cookie(name){return document.cookie.split('; ').find(v=>v.startsWith(name+'='))?.slice(name.length+1)||''}
export async function request(path,{method='GET',body,auth=true,blob=false,csrf=false}={}){
  const headers={Accept:blob?'image/*':'application/json, application/problem+json'};
  if(body&&!(body instanceof FormData))headers['Content-Type']='application/json';
  if(auth&&accessToken)headers.Authorization=`Bearer ${accessToken}`;
  if(csrf)headers['X-CSRF-Token']=decodeURIComponent(cookie('medrestore_csrf'));
  let response;
  try{response=await fetch(path,{method,headers,body:body instanceof FormData?body:body?JSON.stringify(body):undefined,credentials:'same-origin',cache:'no-store'})}
  catch{throw new ApiError('Network connection failed. Please try again.')}
  if(!response.ok){let problem={};try{problem=await response.json()}catch{}const message=problem.detail||problem.title||({401:'Please sign in again.',403:'Access denied.',404:'This item is unavailable.',409:'This action conflicts with the current state.',413:'The file is too large.',415:'Unsupported image format.',429:'Too many attempts. Please wait.',503:'A service is temporarily unavailable.'}[response.status])||`Request failed (${response.status}).`;throw new ApiError(message,response.status,problem.code,problem.errors||[])}
  if(blob)return response.blob();if(response.status===204)return null;
  return response.json();
}
export function api(path,options){return request(`/api${path}`,options)}
export async function imageUrl(id){const file=await api(`/assets/${encodeURIComponent(id)}/preview`,{blob:true});return URL.createObjectURL(file)}
export async function download(id){const file=await api(`/assets/${encodeURIComponent(id)}/download`,{blob:true});const href=URL.createObjectURL(file);const a=document.createElement('a');a.href=href;a.download=`asset-${id}.${file.type==='image/png'?'png':'jpg'}`;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(href),60000)}
