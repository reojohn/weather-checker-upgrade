// Regional text matches are reading aids, never coordinate-confirmed warnings.
export const isRelevant=item=>['city','province','region'].includes(item?.relevance);
export const localRegional=payload=>(payload?.fallback?.items||[]).filter(isRelevant);
export const confirmedWarnings=payload=>(payload?.items||[]).filter(a=>a.match==='matched'&&a.validity==='current');
export const visibleRegional=(fallback,mode)=>mode==='nationwide'?(fallback?.items||[]):(fallback?.items||[]).filter(isRelevant);
export function officialSummary(payload){
 const count=confirmedWarnings(payload).length;
 if(count)return `${count} PAGASA warning ${count===1?'entry':'entries'} covering location`;
 if(payload.status==='loading')return 'Checking official warnings…';
 if(payload.status==='unsupported')return 'Official feed not configured for location';
 const regional=localRegional(payload).length;
 if(regional)return `${regional} relevant regional ${regional===1?'notice':'notices'} · coverage unconfirmed`;
 if(payload.status==='unavailable')return 'Official CAP feed unavailable';
 if(payload.status==='partial')return 'Official feed incomplete';
 return 'No matching current CAP entries';
}
export function officialHeroTitle(payload,indicatorCount){
 const count=confirmedWarnings(payload).length;
 if(count)return `${count} official ${count===1?'warning entry':'warning entries'}`;
 const regional=localRegional(payload).length;
 if(regional)return 'Regional weather outlook';
 return indicatorCount?`${indicatorCount} forecast indicator${indicatorCount===1?'':'s'}`:'Forecast guidance';
}
