// Provider sunrise/sunset strings are local wall times, not browser-local dates.
export function localWallTime(now, timezone) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {timeZone:timezone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(now).map(p=>[p.type,p.value]));
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}:${parts.second}`;
}
function wallMillis(s){return typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$/.test(s)?Date.parse(s+'Z'):NaN;}
export function solarState(forecast, timezone, now=new Date()) {
  let local;try{if(!timezone)return null;local=localWallTime(now,timezone);}catch{return null;}
  const day=forecast?.find(d=>d.date===local.slice(0,10));
  if(!day)return null;
  const start=wallMillis(day.sunrise), end=wallMillis(day.sunset), t=wallMillis(local);
  if(![start,end,t].every(Number.isFinite)||end<=start)return null;
  return {sunrise:day.sunrise.slice(11,16),sunset:day.sunset.slice(11,16),noon:new Date((start+end)/2).toISOString().slice(11,16),minutes:Math.round((end-start)/60000),progress:Math.max(0,Math.min(1,(t-start)/(end-start))),state:t<start?'Before sunrise':t>end?'After sunset':'Daylight'};
}
export function uvInfo(value){
  if(value==null||!Number.isFinite(value)||value<0)return {label:'Unavailable',className:'unknown',tip:'UV forecast is unavailable.'};
  if(value<3)return {label:'Low',className:'low',tip:'Use sun protection if outdoors for long periods.'};
  if(value<6)return {label:'Moderate',className:'moderate',tip:'Use sunscreen, sunglasses and shade.'};
  if(value<8)return {label:'High',className:'high',tip:'Seek shade and limit midday sun exposure.'};
  if(value<11)return {label:'Very high',className:'very-high',tip:'Minimize midday sun exposure and use sun protection.'};
  return {label:'Extreme',className:'extreme',tip:'Avoid prolonged direct sunlight; use strong sun protection.'};
}
export function forecastIndicators(data){
  const c=data?.current, d=data?.forecast?.find(x=>x.date===c?.time?.slice(0,10));
  if(!c)return [];
  const out=[];
  if([95,96,99].includes(c.code)||[95,96,99].includes(d?.code))out.push('Thunderstorms are indicated in the weather model. Seek shelter if thunder is heard.');
  if(Number.isFinite(d?.rain_probability)&&d.rain_probability>=70)out.push(`Today has a forecast rain probability of ${d.rain_probability}%. Plan for wet conditions.`);
  if(Number.isFinite(c.feels_like_c)&&c.feels_like_c>=40)out.push('High apparent temperature in the model. Take breaks in shade and stay hydrated.');
  if(Number.isFinite(c.wind_kmh)&&c.wind_kmh>=40)out.push('Elevated modeled wind speed. Take care in exposed areas.');
  if(Number.isFinite(d?.uv_max)&&d.uv_max>=8)out.push('Very high or extreme peak UV is forecast today. Limit direct sun exposure.');
  return out;
}

// Haven Home-style arc geometry. Progress is illustrative, not solar elevation.
export function sunArcPoint(progress){
  const p=Math.max(0,Math.min(1,progress));
  return {x:12+196*p,y:108-88*Math.pow(Math.sin(Math.PI*p),1.6)};
}
export function sunArcPath(from,to){
  return Array.from({length:61},(_,i)=>{
    const p=sunArcPoint(from+(to-from)*i/60);
    return `${i?'L':'M'}${p.x.toFixed(2)} ${p.y.toFixed(2)}`;
  }).join(' ');
}
export function sunMarkerProgress(state){
  if(state.state==='Before sunrise')return .28;
  if(state.state==='After sunset')return .72;
  return state.progress;
}
export function formatSolarClock(value){
  if(typeof value!=='string'||!/^\d{2}:\d{2}$/.test(value))return '—';
  const [h,m]=value.split(':').map(Number);
  if(h>23||m>59)return '—';
  return `${h%12||12}:${String(m).padStart(2,'0')} ${h<12?'AM':'PM'}`;
}
