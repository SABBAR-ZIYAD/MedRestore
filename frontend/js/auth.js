import{api,request,setToken,clearToken,hasToken,ApiError}from'./api.js';
export async function login(email,password){const result=await api('/auth/login',{method:'POST',body:{email,password},auth:false});setToken(result.accessToken);return result}
export async function restoreSession(){if(hasToken())return true;try{const result=await request('/api/auth/refresh',{method:'POST',auth:false,csrf:true});setToken(result.accessToken);return true}catch(e){if(e instanceof ApiError&&(e.status===401||e.status===403))return false;throw e}}
export async function requireSession(){const active=await restoreSession();if(!active){location.replace('/login');return false}return true}
export async function logout(){try{await api('/auth/logout',{method:'POST',csrf:true})}finally{clearToken();location.replace('/login')}}
