import {localWallTime} from './solar.js';
import {confirmedWarnings,localRegional} from './advisoryView.js';
const fields=['time','temperature_c','feels_like_c','code','is_day','wind_kmh','wind_gust_kmh','rain_probability','precipitation_mm','uv_index','visibility_km'];
const dayFields=['date','code','sunrise','sunset','rain_probability','uv_max'];
const pick=(x,keys)=>Object.fromEntries(keys.filter(k=>x?.[k]!=null).map(k=>[k,x[k]]));
export function makeSnapshot(data,air,official,now=new Date()){
 if(!data?.current?.time||!data.timezone)return null;
 let local;try{local=localWallTime(now,data.timezone);}catch{return null;}
 const airTime=air?.time&&Date.parse(air.time+'Z'),localTime=Date.parse(local+'Z');
 const aq=Number.isFinite(air?.values?.us_aqi)&&air.values.us_aqi>=0&&Number.isFinite(airTime)&&Math.abs(localTime-airTime)<=7200000&&(!air.timezone||air.timezone===data.timezone)?air.values.us_aqi:null;
 return {current:pick(data.current,fields),hourly:(data.hourly||[]).slice(0,24).map(h=>pick(h,fields)),forecast:(data.forecast||[]).slice(0,7).map(d=>pick(d,dayFields)),now_local:local,aqi:aq,official_status:official?.status||'unavailable',confirmed_warning:confirmedWarnings(official).length>0,uncertain_warning:(official?.items||[]).some(a=>['matched','uncertain'].includes(a.match)&&!(a.match==='matched'&&a.validity==='current')),regional_watch:localRegional(official).some(a=>a.type==='watch')};
}
export function wallLabel(value){
 if(!value)return '—';const date=new Date(value+'Z');if(!Number.isFinite(date.getTime()))return '—';
 return new Intl.DateTimeFormat('en',{weekday:'short',month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZone:'UTC'}).format(date);
}
export async function requestRecommendations(snapshot,signal){
 const base=(import.meta.env?.VITE_API_BASE_URL||'').replace(/\/$/,'');
 const res=await fetch(base+'/api/recommendations',{method:'POST',signal,headers:{Accept:'application/json','Content-Type':'application/json'},body:JSON.stringify(snapshot)});
 if(!res.ok)throw new Error('Recommendation service unavailable. Please retry.');
 return res.json();
}
