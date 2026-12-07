import React,{useEffect,useLayoutEffect,useState,useId,useRef} from 'react';
import {condition,dateLabel,temperature} from '../weather.js';
import {forecastPoints,forecastPath,measureForecastLayout} from '../appearance.js';
import WeatherIcon from './WeatherIcon.jsx';
import ScrollControls from './ScrollControls.jsx';
export default function Forecast({days,unit,busy}){
 const [active,setActive]=useState(0),id=useId().replace(/[^a-zA-Z0-9_-]/g,'');
 const plotRef=useRef(null),cardsRef=useRef(null),scrollRef=useRef(null);
 const [layout,setLayout]=useState(null);
 const dateKey=days?.map(d=>d.date).join('|');
 useEffect(()=>{setActive(0);if(scrollRef.current)scrollRef.current.scrollLeft=0;},[dateKey]);
 useLayoutEffect(()=>{
  const plot=plotRef.current,row=cardsRef.current;
  if(!plot||!row){setLayout(null);return;}
  let disposed=false;
  const measure=()=>{
   if(disposed)return;
   const next=measureForecastLayout(plot,row);
   setLayout(prev=>{
    if(!next)return prev===null?prev:null;
    if(prev&&prev.width===next.width&&prev.height===next.height&&prev.centers.length===next.centers.length&&prev.centers.every((x,i)=>x===next.centers[i]))return prev;
    return next;
   });
  };
  measure();
  const observer=typeof ResizeObserver==='undefined'?null:new ResizeObserver(measure);
  observer?.observe(plot);observer?.observe(row);
  window.addEventListener('resize',measure);
  return()=>{disposed=true;observer?.disconnect();window.removeEventListener('resize',measure);};
 },[dateKey]);
 const points=layout?forecastPoints(days||[],layout):[],path=forecastPath(points),selected=Math.min(active,Math.max(0,(days?.length||1)-1));
 const d=days?.[selected];
 return <section id="forecast" className="hero-forecast"><div className="forecast-heading"><div><p className="eyebrow">THE DAYS AHEAD</p><h2>{days?.length||7}-day forecast</h2></div><span className="forecast-key"><i/> Daily high</span></div>
 {!days?.length?<p role="status">{busy?'Loading forecast…':'Forecast unavailable. Retry the current weather request.'}</p>:<>
 <div className="forecast-focus" aria-live="polite"><span>{selected===0?'Today':dateLabel(d.date)}</span><strong>{temperature(d.high_c,unit)} <small>high</small></strong><span>{temperature(d.low_c,unit)} low</span><span>{d.rain_probability==null?'Rain unavailable':`${d.rain_probability}% rain`}</span>{Number.isFinite(d.precipitation_mm)&&<span>{d.precipitation_mm} mm total</span>}{Number.isFinite(d.wind_max_kmh)&&<span>{d.wind_max_kmh} km/h max wind</span>}</div>
 <ScrollControls target={scrollRef} label="forecast days" contentKey={dateKey} className="forecast-scroll-controls"/>
 <div ref={scrollRef} className="forecast-scroll"><div className="forecast-visual" style={{'--days':days.length}}>
 <div className="forecast-plot" ref={plotRef} aria-hidden="true">{layout&&<svg viewBox={`0 0 ${layout.width} ${layout.height}`} preserveAspectRatio="xMidYMid meet"><defs><linearGradient id={`${id}-line`}><stop stopColor="#d9f4ff" stopOpacity=".55"/><stop offset=".5" stopColor="#fff"/><stop offset="1" stopColor="#d9f4ff" stopOpacity=".55"/></linearGradient></defs><path d={path} className="forecast-glow" fill="none" stroke="#c5ebff" strokeWidth="4" vectorEffect="non-scaling-stroke"/><path d={path} fill="none" stroke={`url(#${id}-line)`} strokeWidth="1.8" vectorEffect="non-scaling-stroke"/>{points.map((p,i)=>p&&<g key={i}><path d={`M${p.x} ${p.y} V${layout.height}`} stroke="white" strokeOpacity={selected===i?'.55':'.14'} strokeDasharray="4 5" vectorEffect="non-scaling-stroke"/><circle cx={p.x} cy={p.y} r={selected===i?11:5.5} fill="#b7e9ff" opacity={selected===i?'.22':'.14'}/><circle className={selected===i?'forecast-point-selected':''} cx={p.x} cy={p.y} r={selected===i?4.5:3} fill="white"/></g>)}</svg>}</div>
 <div ref={cardsRef} className="forecast-days" style={{'--days':days.length}}>{days.map((d,i)=><button type="button" key={d.date} aria-pressed={selected===i} className={`forecast-day ${selected===i?'today':''}`} onClick={()=>setActive(i)} onPointerEnter={e=>{if(e.pointerType==='mouse')setActive(i);}} onFocus={()=>setActive(i)}><small>{i===0?'Today':dateLabel(d.date)}</small><WeatherIcon code={d.code} size={36}/><div className="forecast-temp"><strong>{temperature(d.high_c,unit)}</strong><span>{temperature(d.low_c,unit)}</span></div><span className="forecast-condition">{condition(d.code)[1]}</span><small className="rain-label">{d.rain_probability==null?'Rain —':`Rain ${d.rain_probability}%`}</small></button>)}</div>
 </div></div></>}
 </section>;
}
