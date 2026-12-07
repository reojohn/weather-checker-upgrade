import React,{useEffect,useId,useState} from 'react';
import {solarState,sunArcPoint,sunArcPath,sunMarkerProgress,formatSolarClock} from '../solar.js';
import './SolarPanel.css';

// Adapt the Haven Home Sun Hours visual treatment, not its PH-only astronomy.
function SolarMarker({day,id}){
  return day?<g>
    <circle r="18" fill="#ffc65d" opacity=".12"/>
    {Array.from({length:8},(_,i)=><path key={i} d="M0 -13V-17" transform={`rotate(${i*45})`} stroke="#ffe2a1" strokeWidth="2.2" strokeLinecap="round"/>)}
    <circle r="10.5" fill={`url(#${id}-sun)`} stroke="#fff2ba" strokeWidth=".6"/>
    <ellipse cx="-3" cy="-4" rx="4.8" ry="2.5" fill="#fff" opacity=".28" transform="rotate(-25)"/>
  </g>:<g>
    <circle r="19" fill="#80b7ff" opacity=".09"/>
    <path d="M5 -13A14 14 0 1 0 12 8A11.5 11.5 0 0 1 5 -13Z" fill={`url(#${id}-moon)`} stroke="#e8f1ff" strokeWidth=".55"/>
    <path d="M9 -11v6m-3 -3h6M16 -2v4m-2 -2h4" stroke="#b8dcff" strokeWidth="1.1" strokeLinecap="round"/>
  </g>;
}
function TimeValue({value,label}){
 const [clock,period]=formatSolarClock(value).split(' ');
 return <div className="wc-sun-time"><strong>{clock}{period&&<small>{period}</small>}</strong><span>{label}</span></div>;
}
export default function SolarPanel({forecast,timezone,place}){
 const [now,setNow]=useState(()=>new Date());
 const id=useId().replace(/[^a-zA-Z0-9_-]/g,'');
 useEffect(()=>{const timer=setInterval(()=>setNow(new Date()),15000);return()=>clearInterval(timer);},[]);
 const s=solarState(forecast,timezone,now);
 const isDay=s?.state==='Daylight';
 const marker=s?sunArcPoint(sunMarkerProgress(s)):null;
 const a=sunArcPoint(.28),b=sunArcPoint(.72);
 const duration=s?`${Math.floor(s.minutes/60)}hrs ${s.minutes%60}mins`:'';
 let localDate='';
 if(s){localDate=new Intl.DateTimeFormat('en',{timeZone:timezone,month:'short',day:'numeric'}).format(now);}
 return <section id="sun-path" className="panel wc-sun-panel">
  <div className="section-head"><div><p className="eyebrow">DAYLIGHT CYCLE</p><h2>Sun path</h2></div>{s&&<span className="wc-sun-status"><i className={isDay?'is-day':'is-night'}/>{s.state}</span>}</div>
  {!s?<p>Solar times are unavailable for the current local date. Refresh the weather to update the forecast.</p>:<>
   <div className="wc-sun-layout">
    <div className={`wc-sun-card ${isDay?'wc-sun-day':'wc-sun-night'}`}>
     <div className="wc-sun-card-title"><strong>Sun hours</strong><span>{isDay?'Daytime':'Nighttime'}</span></div>
     <svg className="wc-sun-graph" viewBox="0 0 220 139" role="img" aria-label={`${duration} of daylight. Sunrise ${formatSolarClock(s.sunrise)}, sunset ${formatSolarClock(s.sunset)}. ${s.state}.`}>
      <defs>
       <linearGradient id={`${id}-arc`}><stop offset="0%" stopColor="#e66a64"/><stop offset="43%" stopColor="#cf404d"/><stop offset="72%" stopColor="#b3345d"/><stop offset="100%" stopColor="#793c77"/></linearGradient>
       <radialGradient id={`${id}-sun`} cx=".3" cy=".25"><stop stopColor="#fff3bc"/><stop offset=".45" stopColor="#ffd575"/><stop offset="1" stopColor="#eb9c38"/></radialGradient>
       <linearGradient id={`${id}-moon`} x2=".8" y2="1"><stop stopColor="#f5f8ff"/><stop offset="1" stopColor="#7ca9ee"/></linearGradient>
      </defs>
      <line className="wc-sun-horizon" x1="12" y1="89" x2="208" y2="89"/>
      <path className="wc-sun-track" d={sunArcPath(0,1)}/>
      <path className="wc-sun-color" d={sunArcPath(.28,.72)} stroke={`url(#${id}-arc)`}/>
      <circle className="wc-sun-endpoint" cx={a.x} cy={a.y} r="8.5"/><circle className="wc-sun-endpoint" cx={b.x} cy={b.y} r="8.5"/>
      <g className={`wc-sun-marker ${isDay?'day':'night'}`} transform={`translate(${marker.x} ${marker.y})`}><SolarMarker day={isDay} id={id}/></g>
      <text className="wc-sun-duration" x="110" y="122" textAnchor="middle">{duration}</text>
     </svg>
     <div className="wc-sun-times"><TimeValue value={s.sunrise} label="Sunrise"/><TimeValue value={s.sunset} label="Sunset"/></div>
     <p className="wc-sun-location">{place?.name||'Selected location'} · {localDate}</p>
    </div>
    <div className="wc-sun-details">
     <div className="wc-sun-summary"><p className="eyebrow">LOCAL DAYLIGHT</p><strong>{duration}</strong><p>{isDay?'The sun marker follows the progress between sunrise and sunset.':s.state==='Before sunrise'?'The sun has not risen yet.':'The sun has set for today.'}</p></div>
     <div className="metrics"><div className="metric"><span>Sunrise</span><strong>{formatSolarClock(s.sunrise)}</strong></div><div className="metric"><span>Sunset</span><strong>{formatSolarClock(s.sunset)}</strong></div><div className="metric"><span>Estimated solar noon</span><strong>{formatSolarClock(s.noon)}</strong></div><div className="metric"><span>Daylight elapsed</span><strong>{Math.round(s.progress*100)}%</strong></div></div>
    </div>
   </div>
   <p className="muted">Local time ({timezone}) · Sunrise and sunset from Open-Meteo. Illustrative daylight progress; the colored arc is decorative and the moon marker denotes nighttime, not its astronomical position.</p>
  </>}
 </section>;
}
