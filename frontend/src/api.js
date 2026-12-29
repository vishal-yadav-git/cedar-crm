let refreshing;
const get=()=>JSON.parse(sessionStorage.getItem('cedar-auth')||'null');
export const setAuth=(tokens)=>tokens?sessionStorage.setItem('cedar-auth',JSON.stringify(tokens)):sessionStorage.removeItem('cedar-auth');
export const hasAuth=()=>!!get();
async function refresh(){
  if(!refreshing) refreshing=(async()=>{const token=get()?.refresh;if(!token) throw new Error('Session expired');
    const r=await fetch('/api/token/refresh/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh:token})});
    if(!r.ok)throw new Error('Session expired');
    const data=await r.json();setAuth({...get(),...data});})().finally(()=>refreshing=null);
  return refreshing;
}
export async function api(path,{method='GET',body,raw=false,auth=true}={}){
  const send=()=>fetch('/api/'+path,{method,headers:{...(body?{'Content-Type':'application/json'}:{}),...(auth&&get()?.access?{Authorization:'Bearer '+get().access}:{})},...(body?{body:JSON.stringify(body)}:{})});
  let r=await send();
  if(r.status===401&&auth){try{await refresh();r=await send();}catch{setAuth(null);window.dispatchEvent(new Event('cedar-session-expired'));throw new Error('Session expired. Sign in again.');}}
  if(!r.ok){let data;try{data=await r.json()}catch{data={detail:'Request failed ('+r.status+')'}};throw new Error(Object.entries(data).map(([k,v])=>(k==='detail'?'':k+': ')+(Array.isArray(v)?v.join(', '):typeof v==='object'?JSON.stringify(v):v)).join(' · '));}
  if(raw)return r.blob(); return r.status===204?null:r.json();
}
export async function all(path){let page=1,out=[];while(true){const r=await api(path+(path.includes('?')?'&':'?')+'page='+page);out.push(...r.results);if(!r.next)return out;page++;}}
export async function signOut(){try{if(get()?.refresh)await api('token/logout/',{method:'POST',body:{refresh:get().refresh},auth:false});}finally{setAuth(null)}}
