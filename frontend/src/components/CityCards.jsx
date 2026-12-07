import {useVisibleRefresh} from '../hooks/useVisibleRefresh.js';
import React,{useEffect,useState} from 'react';
import {cities} from '../cities.js';
import {api,condition,temperature} from '../weather.js';
import WeatherIcon from './WeatherIcon.jsx';
import {skyTheme} from '../appearance.js';
import Icon from './Icon.jsx';
function CityGroup({group,unit,onSelect,place}){
  const [rows,setRows]=useState({}),[busy,setBusy]=useState(true),[error,setError]=useState(''),[refresh,setRefresh]=useState(0);
  useEffect(()=>{const c=new AbortController();setBusy(true);setError('');api(`/api/cities?group=${group}`,c.signal).then(d=>{if(!c.signal.aborted)setRows(Object.fromEntries(d.cities.map(x=>[x.name,x])));}).catch(e=>{if(!c.signal.aborted)setError(e.message);}).finally(()=>{if(!c.signal.aborted)setBusy(false);});return()=>c.abort();},[group,refresh]);
  useVisibleRefresh(()=>setRefresh(x=>x+1),600000);
  return <div className="city-group"><div className="cities">{(group==='primary'?cities.slice(0,6):cities.slice(6)).map(p=>{const row=rows[p.name],ok=row?.status==='ok'&&!error;const [,desc]=condition(row?.code);return <button className={`city-card city-${skyTheme(ok?row.code:null,ok?row.is_day:null)}`} key={p.name} onClick={()=>onSelect(p)} aria-pressed={place.name===p.name&&place.country===p.country&&place.latitude===p.latitude&&place.longitude===p.longitude}><span>{p.name} <Icon name="arrow" size={15}/></span><div className="city-temp"><strong>{ok?temperature(row.temperature_c,unit):'—'}</strong><WeatherIcon code={ok?row.code:null} isDay={row?.is_day} size={42}/></div><span className="city-condition">{ok?desc:busy?'Loading…':'Weather unavailable'}</span>{ok&&<small>Model time {row.time?.slice(11,16)} PHT</small>}</button>;})}</div>{error&&<p className="error" role="status">{error}</p>}<button className="city-refresh" disabled={busy} onClick={()=>setRefresh(x=>x+1)}>{busy?'Updating…':'Refresh city weather'}</button></div>;
}
export default function CityCards({unit,onSelect,place}){
  const [expanded,setExpanded]=useState(false);
  return <section id="locations" className="panel"><div className="section-head"><div><p className="eyebrow">AROUND THE PHILIPPINES</p><h2>Other Philippine cities</h2></div><button aria-expanded={expanded} onClick={()=>setExpanded(x=>!x)}>{expanded?'Show less':'View all 21 cities'}</button></div><CityGroup group="primary" {...{unit,onSelect,place}}/>{expanded&&<CityGroup group="more" {...{unit,onSelect,place}}/>}<p className="muted">Select a city to load the full dashboard. Only visible groups are requested; weather previews refresh every 10 minutes while the tab is visible. Model estimates, not station observations.</p></section>;
}
