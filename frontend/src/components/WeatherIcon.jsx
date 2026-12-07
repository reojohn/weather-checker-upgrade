import React,{useId} from 'react';
export default function WeatherIcon({code,isDay=1,size=48,className=''}){
 const id=useId().replace(/[^a-zA-Z0-9_-]/g,'');
 const sun=code===0||code===1||code===2, night=isDay===0,clear=code===0,rain=[51,53,55,56,57,61,63,65,66,67,80,81,82].includes(code),storm=[95,96,99].includes(code),snow=[71,73,75,77,85,86].includes(code),fog=[45,48].includes(code),missing=code==null;
 return <svg className={`weather-glyph ${className}`} width={size} height={size} viewBox="0 0 64 64" fill="none" aria-hidden="true">
 <defs><radialGradient id={`${id}-sun`} cx=".33" cy=".25" r=".9"><stop stopColor="#fff5c6"/><stop offset=".55" stopColor="#ffd174"/><stop offset="1" stopColor="#f5a442"/></radialGradient><linearGradient id={`${id}-cloud`} x2=".3" y2="1"><stop stopColor="#fff"/><stop offset=".48" stopColor="#d8eaf5"/><stop offset="1" stopColor={storm?"#597488":"#8ba9be"}/></linearGradient><linearGradient id={`${id}-moon`} x2="1" y2="1"><stop stopColor="#f0f7ff"/><stop offset="1" stopColor="#829ab8"/></linearGradient></defs>
 {missing?<path d="M22 32h20" stroke="currentColor" strokeWidth="3" strokeLinecap="round"/>:<>
 {sun&&(night?<path d="M39 10a17 17 0 1 0 15 25A18 18 0 0 1 39 10Z" fill={`url(#${id}-moon)`}/>:<g transform={clear?'translate(3 4)':'translate(-5 -3)'} stroke="#ffdb92" strokeWidth="2.4" strokeLinecap="round"><circle cx="29" cy="27" r="12" fill={`url(#${id}-sun)`} stroke="none"/><path d="M29 7v5m0 30v5M9 27h5m30 0h5M15 13l3.5 3.5m21 21L43 41M43 13l-3.5 3.5m-21 21L15 41"/></g>)}
 {!clear&&<path d="M18 45a11 11 0 0 1-1-22 15 15 0 0 1 28 4 9 9 0 1 1 4 18Z" className="weather-cloud-shape" fill={`url(#${id}-cloud)`} fillOpacity="1" stroke="currentColor" strokeOpacity=".25"/>}
 {rain&&<g className="weather-rain-shape" stroke="#83d7ff" strokeWidth="2.8" strokeLinecap="round"><path d="m22 49-3 6m15-6-3 6m15-6-3 6"/></g>}
 {storm&&<><path d="m34 42-10 12h9l-3 9 14-16h-10l4-5Z" fill="#ffcf72"/><path d="m19 49-3 6m33-6-3 6" stroke="#83d7ff" strokeWidth="2.5" strokeLinecap="round"/></>}
 {snow&&<g stroke="#c8e7ff" strokeWidth="2" strokeLinecap="round"><path d="M19 50v10m-5-5h10m13-5v10m-5-5h10m9-5v10m-5-5h10"/></g>}
 {fog&&<path d="M11 49h42M17 55h30" stroke="currentColor" strokeWidth="2" strokeLinecap="round" opacity=".8"/>}
 </>}
 </svg>;
}
