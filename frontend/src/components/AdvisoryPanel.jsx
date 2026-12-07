import {useVisibleRefresh} from '../hooks/useVisibleRefresh.js';
import React,{useEffect,useState} from 'react';
import {api} from '../weather.js';
import Icon from './Icon.jsx';
import './AdvisoryPanel.css';
import {officialSummary,visibleRegional,isRelevant} from '../advisoryView.js';
export {officialSummary};
const loadingPayload=Object.freeze({status:'loading',items:Object.freeze([])});

export function useOfficialAdvisories(place,timezone,retry){
 const [refresh,setRefresh]=useState(0),[result,setResult]=useState(null);
 useVisibleRefresh(()=>setRefresh(x=>x+1),300000);
 const country=place.country||'',zone=country?'':timezone||'',region=place.region||'',province=place.province||'';
 const key=JSON.stringify([place.latitude,place.longitude,place.name,country,zone,region,province,retry,refresh]);
 useEffect(()=>{
  const controller=new AbortController();
  const query=new URLSearchParams({lat:String(place.latitude),lon:String(place.longitude),country,timezone_name:zone,place_name:place.name||'',region,province});
  api('/api/advisories?'+query,controller.signal).then(payload=>{
   if(!controller.signal.aborted)setResult({key,payload});
  }).catch(()=>{if(!controller.signal.aborted)setResult({key,payload:{status:'unavailable',items:[]}});});
  return()=>controller.abort();
 },[key]);
 const payload=result?.key===key?result.payload:loadingPayload;
 return {payload,refresh:()=>setRefresh(x=>x+1)};
}
const dateText=(s,zone)=>{if(!s)return 'Not supplied';try{return new Intl.DateTimeFormat('en',{dateStyle:'medium',timeStyle:'short',timeZone:zone||'UTC'}).format(new Date(s));}catch{return 'Unavailable';}};
function RegionalFallback({fallback,place,mode,onMode}){
 if(!fallback)return null;
 const all=fallback.items||[], items=visibleRegional(fallback,mode), sources=fallback.sources||[], read=sources.filter(s=>s.status==='read').length;
 const local=all.filter(isRelevant).length;
 return <div className="regional-fallback">
  <div className="regional-heading"><div><p className="eyebrow">OFFICIAL REGIONAL BULLETINS</p><h3>{mode==='local'?`Regional outlook for ${place.name}`:'Regional PAGASA notices · Nationwide'}</h3></div><span className="regional-count">{read}/{sources.length} pages read · {mode==='local'?`${local} relevant`:`${all.length} notices`}</span></div>
  <p className="muted">Published thunderstorm outlooks from regional PAGASA pages. Name and administrative-area matches indicate possible relevance, not verified geographic coverage. These pages are not a complete warning feed.</p>
  {fallback.checked_at&&<p className="muted">Regional pages checked: {dateText(fallback.checked_at,'Asia/Manila')} · Philippine time</p>}
  {items.length?<div className="regional-grid">{items.map(item=><article className={`regional-notice ${isRelevant(item)?'regional-relevant':''}`} key={item.id}><div className="regional-notice-top"><span>{item.region}</span><span className={item.type==='watch'?'regional-watch':'regional-info'}>{item.type==='watch'?'Watch':'Information'}</span></div><h3>{item.headline}</h3><p className="regional-area">{isRelevant(item)?<><span className="regional-match-label">{item.relevance==='city'?'City / place name match':item.relevance==='province'?'Province / administrative-area match':'Regional area match'}</span> Potentially relevant to {place.name}; verify exact coverage.</>:'No identified local text match. Exact coverage unconfirmed.'}</p><p className="official-copy">{item.description}</p><div className="official-meta"><span>Issued: {dateText(item.issued_at,'Asia/Manila')}</span><span>Stated outlook window ends: {dateText(item.outlook_end,'Asia/Manila')}</span></div><a href={item.url} target="_blank" rel="noreferrer">Open original regional bulletin ↗</a></article>)}</div>:<div className="regional-empty"><h3>{!read?'Regional sources unavailable':mode==='local'?`No matching regional notices for ${place.name}`:'No in-window notices recognized'}</h3><p>{!read?'Regional pages could not be retrieved or recognized. Check the official sites directly.':'No supported, in-window notices matched this view. This does not establish that there are no warnings.'}</p>{mode==='local'&&all.length>0&&<button onClick={()=>onMode('nationwide')}>View all {all.length} nationwide notices</button>}</div>}
  <details className="official-other"><summary>Regional source status</summary><div className="regional-sources">{sources.map(s=><div key={s.url}><a href={s.url} target="_blank" rel="noreferrer">{s.region} ↗</a><span className="muted">{s.status==='read'?'Page read · limited coverage':'Unavailable / unrecognized'}</span></div>)}</div></details>
  <p className="muted">PANaHON: direct official portal; automated live feed not verified. <a href="https://panahon.gov.ph/" target="_blank" rel="noreferrer">Open warnings and alerts ↗</a></p>
 </div>;
}
function Warning({item,timezone}){
 const severity=['Extreme','Severe','Moderate','Minor'].includes(item.severity)?item.severity.toLowerCase():'unknown';
 return <article className={`official-warning severity-${severity}`}>
  <div className="official-warning-top"><span className="official-severity">{item.severity||'Severity not supplied'}</span><span className="muted">{item.validity==='current'?'Current validity window':item.validity==='upcoming'?'Future onset / effective time':'Validity unconfirmed'}</span></div>
  <h3>{item.headline}</h3>{item.event&&item.event!==item.headline&&<p className="muted">{item.event}</p>}
  <p className="official-match">{item.match==='matched'?'Selected coordinates within published warning area':item.match==='uncertain'?'Local coverage unconfirmed — check listed areas':'Published geometry does not include selected coordinates'}</p>
  {!!item.areas?.length&&<p><b>Published areas:</b> {item.areas.join('; ')}</p>}
  <div className="official-meta"><span>Issued: {dateText(item.sent,timezone)}</span><span>Expires: {dateText(item.expires,timezone)}</span>{item.onset&&<span>Onset: {dateText(item.onset,timezone)}</span>}<span>Urgency: {item.urgency||'Not supplied'}</span><span>Certainty: {item.certainty||'Not supplied'}</span></div>
  <details><summary>Read official bulletin and instructions</summary>{item.description&&<p className="official-copy">{item.description}</p>}{item.instruction&&<p className="official-copy"><b>Instructions:</b> {item.instruction}</p>}{!item.description&&!item.instruction&&<p>No additional text supplied. Check PAGASA directly.</p>}</details>
 </article>;
}
export default function AdvisoryPanel({payload,refresh,place,timezone,data,indicators}){
 const placeId=JSON.stringify([place.latitude,place.longitude,place.name,place.country]);
 const [view,setView]=useState({placeId,mode:'local'});
 const mode=view.placeId===placeId?view.mode:'local',setMode=mode=>setView({placeId,mode});
 const items=payload.items||[], matched=items.filter(a=>a.match==='matched'&&a.validity==='current'),others=items.filter(a=>!matched.includes(a)&&(mode==='nationwide'||a.match!=='other_area'));
 const supported=payload.status!=='unsupported';
 return <section id="advisories" className="panel official-panel"><div className="section-head"><div><p className="eyebrow">STAY INFORMED</p><h2>Weather advisories</h2></div><span className="section-icon"><Icon name="alert"/></span></div>
 {supported&&<div className="advisory-view-bar"><div><p className="eyebrow">SELECTED LOCATION</p><strong><Icon name="pin" size={16}/> {place.name}{place.country?`, ${place.country}`:''}</strong></div><div className="advisory-view-switch" role="group" aria-label="Advisory coverage"><button aria-pressed={mode==='local'} onClick={()=>setMode('local')}>Selected location</button><button aria-pressed={mode==='nationwide'} onClick={()=>setMode('nationwide')}>Nationwide</button></div></div>}
 <div className="advisory-official"><div className="official-status"><div><p className="eyebrow">OFFICIAL WARNINGS · {supported?'PAGASA CAP':'REGIONAL COVERAGE'}</p><h3>{officialSummary(payload)}</h3></div>{supported&&<button onClick={refresh} disabled={payload.status==='loading'}>{payload.status==='loading'?'Checking…':'Refresh warnings'}</button>}</div>
 <p>{payload.status==='unsupported'?'Automatic official warnings are currently configured only for Philippine locations. Check the relevant national meteorological service.':payload.status==='loading'?'Requesting the official feed. Forecast guidance remains available below.':payload.status==='unavailable'?'The PAGASA CAP feed could not be retrieved. Exact warning status is unknown. Regional fallback notices and official bulletin links are shown separately when available.':payload.status==='partial'?'Some bulletin information could not be retrieved or verified. Displayed entries may be incomplete.': 'Entries from the PAGASA feed are filtered by published coordinates and validity. Feed coverage may be incomplete.'}</p>
 {payload.checked_at&&<p className="muted">Feed last checked: {dateText(payload.checked_at,timezone)} · {timezone||'UTC'}</p>}
 <p className="muted">An empty list or missing location match does not mean it is safe or that there are no warnings. Always consult official sources for safety decisions.</p>
 <div className="official-links">{supported&&<><a href="https://www.pagasa.dost.gov.ph/" target="_blank" rel="noreferrer">PAGASA official website ↗</a><a href="https://panahon.gov.ph/" target="_blank" rel="noreferrer">PANaHON warnings ↗</a><a href="https://www.pagasa.dost.gov.ph/tropical-cyclone/severe-weather-bulletin" target="_blank" rel="noreferrer">Tropical cyclone bulletins ↗</a></>}<a href="https://severeweather.wmo.int/" target="_blank" rel="noreferrer">WMO severe weather information ↗</a></div></div>
 {!!matched.length&&<div className="official-list"><h3>Current entries covering {place.name}</h3>{matched.map(item=><Warning key={item.id} item={item} timezone={timezone}/>)}</div>}
 {!!others.length&&<details className="official-other"><summary>Other PAGASA entries / unconfirmed local coverage ({others.length})</summary><div className="official-list">{others.map(item=><Warning key={item.id} item={item} timezone={timezone}/>)}</div></details>}
 <RegionalFallback fallback={payload.fallback} place={place} mode={mode} onMode={setMode}/>
 <h3>Forecast-based indicators · {place.name}</h3><p className="muted">For the selected location, even in Nationwide mode. Informational guidance based on model values and app-defined thresholds. Not official alerts.</p>{!data?<p>Forecast indicators unavailable while weather data is missing.</p>:indicators.length?<ul className="indicator-list">{indicators.map(x=><li key={x}>{x}</li>)}</ul>:<p>No configured indicators triggered by the available model values. Other hazards may still be present.</p>}</section>;
}
