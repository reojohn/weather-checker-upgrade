import React,{useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {api} from '../weather.js';
function LocationMap({place,theme}){
 const element=useRef(null),map=useRef(null),marker=useRef(null),layer=useRef(null),imagery=useRef(null),radarLayer=useRef(null),baseRef=useRef({});
 const [problem,setProblem]=useState(false),[mapMode,setMapMode]=useState(theme==='light'?'light':'dark'),[radarOn,setRadarOn]=useState(false),[radar,setRadar]=useState(null),[frame,setFrame]=useState(0),[radarError,setRadarError]=useState(''),[radarBusy,setRadarBusy]=useState(false),[radarRetry,setRadarRetry]=useState(0),[expanded,setExpanded]=useState(false);
 const initial=useRef([place.latitude,place.longitude]);
 const [touchMap,setTouchMap]=useState(false);
 const [compact,setCompact]=useState(()=>window.matchMedia('(max-width: 740px)').matches);
 useEffect(()=>{const media=window.matchMedia('(max-width: 740px)');const update=()=>setCompact(media.matches);media.addEventListener('change',update);return()=>media.removeEventListener('change',update);},[]);
 const gestureLocked=compact&&!expanded&&!touchMap;
 useEffect(()=>{if(mapMode==='satellite')return;setMapMode(theme==='light'?'light':'dark');},[theme]);
 useEffect(()=>{
  const m=L.map(element.current,{scrollWheelZoom:true,touchZoom:true,doubleClickZoom:true,boxZoom:true,keyboard:true,attributionControl:true}).setView(initial.current,12);map.current=m;
  const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'});
  const sat=L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Tiles &copy; Esri, Maxar, Earthstar Geographics, and the GIS User Community'});
  osm.on('tileerror',()=>setProblem(true)); sat.on('tileerror',()=>setProblem(true));
  osm.addTo(m); layer.current=osm; imagery.current=sat; baseRef.current={osm,sat};
  m.createPane('weatherRadar');m.getPane('weatherRadar').style.zIndex=350;m.getPane('weatherRadar').style.pointerEvents='none';
  marker.current=L.circleMarker(initial.current,{radius:9,color:'#fff',weight:3,fillColor:'#087fae',fillOpacity:1}).addTo(m);
  const ro=typeof ResizeObserver!=='undefined'?new ResizeObserver(()=>m.invalidateSize()):null;ro?.observe(element.current);
  return()=>{ro?.disconnect();m.remove();map.current=null;marker.current=null;layer.current=null;imagery.current=null;radarLayer.current=null;baseRef.current={};};
 },[]);
 useEffect(()=>{
   const m=map.current; if(!m)return;
   setProblem(false);
   const useSat=mapMode==='satellite';
   const activeBase=useSat?baseRef.current.sat:baseRef.current.osm;
   const inactive=useSat?baseRef.current.osm:baseRef.current.sat;
   if(inactive&&m.hasLayer(inactive))m.removeLayer(inactive);
   if(activeBase&&!m.hasLayer(activeBase))activeBase.addTo(m);
 },[mapMode]);
 useEffect(()=>{setProblem(false);const position=[place.latitude,place.longitude];map.current?.setView(position,radarOn?7:12);marker.current?.setLatLng(position);const label=document.createElement('span');label.textContent=[place.name,place.country].filter(Boolean).join(', ');marker.current?.unbindTooltip().bindTooltip(label);},[place.latitude,place.longitude,place.name,place.country,radarOn]);
 useEffect(()=>{if(!radarOn){setRadar(null);setRadarError('');setRadarBusy(false);return;}const c=new AbortController();setRadar(null);setRadarError('');setRadarBusy(true);api('/api/radar',c.signal).then(d=>{if(c.signal.aborted)return;if(d.host!=='https://tilecache.rainviewer.com'||!d.frames?.length)throw new Error('No radar frames available.');setRadar(d);setFrame(d.frames.length-1);}).catch(e=>{if(!c.signal.aborted)setRadarError(e.message);}).finally(()=>{if(!c.signal.aborted)setRadarBusy(false);});return()=>c.abort();},[radarOn,radarRetry]);
 const active=radar?.frames?.[frame];
 useEffect(()=>{const m=map.current;if(!m||!radarOn||!active)return;setRadarError('');const overlay=L.tileLayer(`${radar.host}${active.path}/256/{z}/{x}/{y}/2/1_1.png`,{pane:'weatherRadar',maxNativeZoom:7,maxZoom:19,opacity:.72,updateWhenIdle:true,keepBuffer:0,attribution:'Radar &copy; <a href="https://www.rainviewer.com/">RainViewer</a>'});overlay.on('tileerror',()=>setRadarError('Some radar tiles failed. Coverage or data may be unavailable.'));overlay.addTo(m);radarLayer.current=overlay;return()=>{overlay.off();if(map.current===m)m.removeLayer(overlay);radarLayer.current=null;};},[radarOn,radar,active]);
 useEffect(()=>{const m=map.current;if(!m)return;for(const handler of [m.dragging,m.touchZoom,m.scrollWheelZoom,m.doubleClickZoom]){if(gestureLocked)handler?.disable();else handler?.enable();}},[gestureLocked]);
 useEffect(()=>{if(!map.current)return;const t=setTimeout(()=>map.current?.invalidateSize(),80);return()=>clearTimeout(t);},[expanded]);
 useEffect(()=>{if(!expanded)return;const onKey=e=>{if(e.key==='Escape')setExpanded(false);};window.addEventListener('keydown',onKey);const old=document.body.style.overflow;document.body.style.overflow='hidden';return()=>{window.removeEventListener('keydown',onKey);document.body.style.overflow=old;};},[expanded]);
 const {latitude:lat,longitude:lon}=place;
 const modeLabel=mapMode==='satellite'?'satellite':mapMode==='light'?'light':'dark';
 return <section id="map" className={`panel map-panel ${expanded?'map-panel-expanded':''}`}>
 <div className="section-head"><div><p className="eyebrow">EXPLORE THE AREA</p><h2>{radarOn?'Precipitation radar':'Location map'}</h2></div><div className="map-actions"><button aria-pressed={radarOn} onClick={()=>setRadarOn(v=>!v)}>{radarOn?'Hide radar':'Show radar'}</button><button aria-pressed={mapMode==='light'} onClick={()=>setMapMode('light')}>Light map</button><button aria-pressed={mapMode==='dark'} onClick={()=>setMapMode('dark')}>Dark map</button><button aria-pressed={mapMode==='satellite'} onClick={()=>setMapMode('satellite')}>Satellite</button><button onClick={()=>map.current?.setView([lat,lon],radarOn?7:12)}>Recenter</button><button onClick={()=>setExpanded(v=>!v)}>{expanded?'Close map':'Expand map'}</button></div></div>
 {compact&&!expanded&&<div className="map-touch-toolbar"><span className="muted">{gestureLocked?'Scroll past the map, or enable gestures to explore.':'Drag or pinch to explore.'}</span><button type="button" aria-pressed={touchMap} onClick={()=>setTouchMap(v=>!v)}>{touchMap?'Scroll page':'Interact with map'}</button></div>}
 <div ref={element} className={`location-map map-${modeLabel} ${expanded?'expanded':''} ${gestureLocked?'map-gesture-locked':''}`} aria-label={`Interactive map of ${place.name}`}/>
 {problem&&<p role="status" className="error">Some base map tiles could not load. <button onClick={()=>{setProblem(false);if(mapMode==='satellite')imagery.current?.redraw();else layer.current?.redraw();}}>Retry map</button></p>}
 {radarOn&&<div className="radar-controls">{radarBusy&&<p role="status">Loading radar timeline…</p>}{active&&<><div className="radar-time"><b>Past radar · frame generated {new Date(active.time*1000).toLocaleString(undefined,{timeZone:'UTC',hour:'2-digit',minute:'2-digit',month:'short',day:'numeric'})} UTC</b><button onClick={()=>setRadarRetry(v=>v+1)}>Refresh radar</button></div><label className="radar-frame-select">Radar history <select value={frame} onChange={e=>setFrame(Number(e.target.value))}>{radar.frames.map((f,i)=><option key={f.time} value={i}>{new Date(f.time*1000).toLocaleString(undefined,{timeZone:'UTC',hour:'2-digit',minute:'2-digit',month:'short',day:'numeric'})} UTC{i===radar.frames.length-1?' · Latest':''}</option>)}</select></label><div className="radar-legend"><span>Lower reflectivity</span><i/><span>Higher</span></div></>}{radarError&&<p role="status" className="error">{radarError} <button onClick={()=>setRadarRetry(v=>v+1)}>Retry radar</button></p>}<p className="muted">Historical radar only · RainViewer · native zoom limited to 7. Blank areas may be dry or lack coverage; this is not a forecast or warning service.</p></div>}
 <p className="muted">Latitude {lat.toFixed(4)} · Longitude {lon.toFixed(4)} · {gestureLocked?'Use + / − to zoom, or enable map gestures.':'Pan or use + / −, mouse wheel, trackpad, or touch pinch to zoom.'} Mode: {modeLabel} map.</p><a href={`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=12/${lat}/${lon}`} target="_blank" rel="noreferrer">Open selected location in OpenStreetMap ↗</a>{radarOn&&<> · <a href="https://www.rainviewer.com/" target="_blank" rel="noreferrer">RainViewer ↗</a></>}</section>;
}

export default React.memo(LocationMap);
